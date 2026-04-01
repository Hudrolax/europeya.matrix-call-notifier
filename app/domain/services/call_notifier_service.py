from __future__ import annotations

import logging
import time
from dataclasses import dataclass

from config.settings import Settings
from domain.interfaces.call_event_repository import CallEventRepository
from domain.interfaces.notice_sender import NoticeSender
from domain.interfaces.state_store import StateStore
from domain.models.call_event import CallEvent
from domain.models.notice_request import NoticeRequest
from domain.services.call_event_classifier import CallEventClassifier


@dataclass(slots=True)
class RunStats:
    processed_events: int = 0
    sent_notices: int = 0


class CallNotifierService:
    def __init__(
        self,
        settings: Settings,
        repository: CallEventRepository,
        notice_sender: NoticeSender,
        state_store: StateStore,
        classifier: CallEventClassifier,
    ) -> None:
        self._settings = settings
        self._repository = repository
        self._notice_sender = notice_sender
        self._state_store = state_store
        self._classifier = classifier
        self._logger = logging.getLogger(self.__class__.__name__)

    def run_forever(self) -> None:
        while True:
            try:
                stats = self.run_once()
                if stats.processed_events:
                    self._logger.info(
                        "poll iteration finished processed_events=%s sent_notices=%s",
                        stats.processed_events,
                        stats.sent_notices,
                    )
            except Exception:
                self._logger.exception("poll iteration failed")

            time.sleep(self._settings.poll_interval_seconds)

    def run_once(self, bootstrap_from_stream_ordering: int | None = None) -> RunStats:
        stats = RunStats()
        cursor = self._state_store.get_cursor()

        if cursor is None:
            cursor = self._bootstrap_cursor(bootstrap_from_stream_ordering)
            if bootstrap_from_stream_ordering is None and self._settings.bootstrap_from_stream_ordering is None:
                return stats

        events = self._repository.fetch_call_events_after(cursor, self._settings.batch_size)
        for event in events:
            stats.sent_notices += self.handle_event(event)
            self._state_store.set_cursor(event.stream_ordering)
            stats.processed_events += 1

        return stats

    def handle_event(self, event: CallEvent) -> int:
        classification = self._classifier.classify(event)

        if classification.kind == "ignore":
            self._logger.debug("ignored event event_id=%s reason=%s", event.event_id, classification.reason)
            return 0

        if classification.kind == "matrixrtc_start":
            return self._handle_matrixrtc_start(event)

        if classification.kind == "matrixrtc_end":
            if event.state_key:
                self._state_store.deactivate_member(event.room_id, event.state_key)
            return 0

        if classification.kind == "legacy_start" and classification.call_id:
            return self._handle_legacy_start(event, classification.call_id)

        if classification.kind == "legacy_end":
            self._state_store.clear_legacy_call(event.room_id)
            return 0

        return 0

    def send_test_notice(self, user_id: str, body: str | None = None) -> None:
        rendered_body = body or self._render_notice_body(caller="test", room_id="test-room")
        self._notice_sender.send_server_notice(
            NoticeRequest(
                user_id=user_id,
                body=rendered_body,
                msgtype=self._settings.notice_msgtype,
            )
        )

    def healthcheck(self) -> None:
        self._repository.get_max_stream_ordering()
        self._state_store.healthcheck()
        self._notice_sender.healthcheck()

    def _bootstrap_cursor(self, bootstrap_from_stream_ordering: int | None) -> int:
        chosen_bootstrap = bootstrap_from_stream_ordering
        if chosen_bootstrap is None:
            chosen_bootstrap = self._settings.bootstrap_from_stream_ordering

        if chosen_bootstrap is None:
            chosen_bootstrap = self._repository.get_max_stream_ordering()
            self._logger.info("cursor initialized from current stream_ordering=%s", chosen_bootstrap)
        else:
            self._logger.info("cursor initialized from explicit stream_ordering=%s", chosen_bootstrap)

        self._state_store.set_cursor(chosen_bootstrap)
        return chosen_bootstrap

    def _handle_matrixrtc_start(self, event: CallEvent) -> int:
        if not event.state_key:
            self._logger.warning("matrixrtc start without state_key event_id=%s", event.event_id)
            return 0

        if self._state_store.member_is_active(event.room_id, event.state_key):
            return 0

        room_was_active = self._state_store.room_is_active(event.room_id)
        sent_notices = 0
        if not room_was_active:
            sent_notices = self._send_room_start_notices(event)

        self._state_store.activate_member(event.room_id, event.state_key, event.event_id)
        return sent_notices

    def _handle_legacy_start(self, event: CallEvent, call_id: str) -> int:
        existing_call_id = self._state_store.get_legacy_call_id(event.room_id)
        if existing_call_id == call_id:
            return 0

        room_was_active = self._state_store.room_is_active(event.room_id)
        sent_notices = 0
        if not room_was_active:
            sent_notices = self._send_room_start_notices(event)

        self._state_store.set_legacy_call(event.room_id, call_id, event.event_id)
        return sent_notices

    def _send_room_start_notices(self, event: CallEvent) -> int:
        recipients = [user_id for user_id in self._repository.fetch_local_joined_members(event.room_id) if user_id != event.sender]
        if not recipients:
            self._logger.info(
                "room start detected, but no local recipients found room_id=%s sender=%s",
                event.room_id,
                event.sender,
            )
            return 0

        sent_count = 0
        for user_id in recipients:
            if self._state_store.notice_was_sent(event.event_id, user_id):
                continue

            request = NoticeRequest(
                user_id=user_id,
                body=self._render_notice_body(caller=event.sender, room_id=event.room_id),
                msgtype=self._settings.notice_msgtype,
                source_event_id=event.event_id,
            )
            self._notice_sender.send_server_notice(request)
            self._state_store.mark_notice_sent(event.event_id, user_id)
            sent_count += 1
            self._logger.info(
                "server notice sent event_id=%s room_id=%s sender=%s recipient=%s",
                event.event_id,
                event.room_id,
                event.sender,
                user_id,
            )

        return sent_count

    def _render_notice_body(self, caller: str, room_id: str) -> str:
        return self._settings.notice_body_template.format(caller=caller, room_id=room_id)
