from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from config.settings import Settings
from domain.models.call_event import CallEvent
from domain.models.notice_request import NoticeRequest
from domain.services.call_event_classifier import CallEventClassifier
from domain.services.call_notifier_service import CallNotifierService
from infrastructure.state.sqlite_state_store import SQLiteStateStore


def build_settings(tmp_path: Path) -> Settings:
    return Settings(
        SYNAPSE_DB_DSN="postgresql://synapse:test@localhost/synapse",
        SYNAPSE_BASE_URL="https://chat.hudnet.xyz",
        LOCAL_SERVER_NAME="chat.hudnet.xyz",
        SYNAPSE_ADMIN_ACCESS_TOKEN="token",
        APP_STATE_DB_PATH=str(tmp_path / "state.db"),
    )


def build_event(event_id: str, sender: str, event_type: str, content: dict[str, object], state_key: str | None) -> CallEvent:
    return CallEvent(
        event_id=event_id,
        room_id="!room:chat.hudnet.xyz",
        sender=sender,
        event_type=event_type,
        state_key=state_key,
        stream_ordering=1,
        origin_server_ts=1,
        raw_event={"content": content},
    )


class FakeRepository:
    def __init__(self, members: list[str]) -> None:
        self.members = members

    def get_max_stream_ordering(self) -> int:
        return 0

    def fetch_call_events_after(self, stream_ordering: int, limit: int) -> list[CallEvent]:
        return []

    def fetch_local_joined_members(self, room_id: str) -> list[str]:
        return list(self.members)


@dataclass
class FakeNoticeSender:
    requests: list[NoticeRequest]
    fail_once_for_user_id: str | None = None
    failed: bool = False

    def send_server_notice(self, request: NoticeRequest) -> None:
        if self.fail_once_for_user_id == request.user_id and not self.failed:
            self.failed = True
            raise RuntimeError("temporary send failure")
        self.requests.append(request)

    def healthcheck(self) -> None:
        return None

    def close(self) -> None:
        return None


def test_matrixrtc_start_sends_notice_only_once_per_room_activation(tmp_path: Path) -> None:
    settings = build_settings(tmp_path)
    repository = FakeRepository(["@caller:chat.hudnet.xyz", "@callee:chat.hudnet.xyz"])
    sender = FakeNoticeSender(requests=[])
    state_store = SQLiteStateStore(str(tmp_path / "state.db"))
    service = CallNotifierService(settings, repository, sender, state_store, CallEventClassifier())

    first_event = build_event(
        "$start-1",
        "@caller:chat.hudnet.xyz",
        "org.matrix.msc3401.call.member",
        {"application": "m.call"},
        "_caller_DEVICE_m.call",
    )
    second_event = build_event(
        "$start-2",
        "@callee:chat.hudnet.xyz",
        "org.matrix.msc3401.call.member",
        {"application": "m.call"},
        "_callee_DEVICE_m.call",
    )

    first_sent = service.handle_event(first_event)
    second_sent = service.handle_event(second_event)

    assert first_sent == 1
    assert second_sent == 0
    assert [request.user_id for request in sender.requests] == ["@callee:chat.hudnet.xyz"]


def test_service_retries_unsent_recipients_after_partial_failure(tmp_path: Path) -> None:
    settings = build_settings(tmp_path)
    repository = FakeRepository(
        ["@caller:chat.hudnet.xyz", "@callee-1:chat.hudnet.xyz", "@callee-2:chat.hudnet.xyz"]
    )
    sender = FakeNoticeSender(requests=[], fail_once_for_user_id="@callee-2:chat.hudnet.xyz")
    state_store = SQLiteStateStore(str(tmp_path / "state.db"))
    service = CallNotifierService(settings, repository, sender, state_store, CallEventClassifier())

    start_event = build_event(
        "$start-1",
        "@caller:chat.hudnet.xyz",
        "org.matrix.msc3401.call.member",
        {"application": "m.call"},
        "_caller_DEVICE_m.call",
    )

    try:
        service.handle_event(start_event)
    except RuntimeError:
        pass

    retried_sent = service.handle_event(start_event)

    assert retried_sent == 1
    assert [request.user_id for request in sender.requests] == [
        "@callee-1:chat.hudnet.xyz",
        "@callee-2:chat.hudnet.xyz",
    ]


def test_legacy_invite_sends_again_only_after_hangup(tmp_path: Path) -> None:
    settings = build_settings(tmp_path)
    repository = FakeRepository(["@caller:chat.hudnet.xyz", "@callee:chat.hudnet.xyz"])
    sender = FakeNoticeSender(requests=[])
    state_store = SQLiteStateStore(str(tmp_path / "state.db"))
    service = CallNotifierService(settings, repository, sender, state_store, CallEventClassifier())

    invite_event = build_event("$invite", "@caller:chat.hudnet.xyz", "m.call.invite", {"call_id": "call-1"}, None)
    hangup_event = build_event("$hangup", "@caller:chat.hudnet.xyz", "m.call.hangup", {"call_id": "call-1"}, None)

    first_sent = service.handle_event(invite_event)
    second_sent = service.handle_event(invite_event)
    service.handle_event(hangup_event)
    third_sent = service.handle_event(build_event("$invite-2", "@caller:chat.hudnet.xyz", "m.call.invite", {"call_id": "call-2"}, None))

    assert first_sent == 1
    assert second_sent == 0
    assert third_sent == 1
    assert len(sender.requests) == 2
