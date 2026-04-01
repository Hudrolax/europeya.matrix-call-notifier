from domain.models.call_event import CallEvent
from domain.services.call_event_classifier import CallEventClassifier


def build_event(event_type: str, content: dict[str, object], state_key: str | None = "_user_device_m.call") -> CallEvent:
    return CallEvent(
        event_id="$event",
        room_id="!room:chat.hudnet.xyz",
        sender="@caller:chat.hudnet.xyz",
        event_type=event_type,
        state_key=state_key,
        stream_ordering=1,
        origin_server_ts=1,
        raw_event={"content": content},
    )


def test_classifier_detects_matrixrtc_start() -> None:
    classifier = CallEventClassifier()

    result = classifier.classify(
        build_event(
            "org.matrix.msc3401.call.member",
            {
                "application": "m.call",
                "device_id": "DEVICE",
            },
        )
    )

    assert result.kind == "matrixrtc_start"


def test_classifier_detects_matrixrtc_end_on_empty_content() -> None:
    classifier = CallEventClassifier()

    result = classifier.classify(build_event("org.matrix.msc3401.call.member", {}))

    assert result.kind == "matrixrtc_end"


def test_classifier_detects_legacy_start_and_end() -> None:
    classifier = CallEventClassifier()

    invite_result = classifier.classify(build_event("m.call.invite", {"call_id": "call-1"}, state_key=None))
    hangup_result = classifier.classify(build_event("m.call.hangup", {"call_id": "call-1"}, state_key=None))

    assert invite_result.kind == "legacy_start"
    assert invite_result.call_id == "call-1"
    assert hangup_result.kind == "legacy_end"
    assert hangup_result.call_id == "call-1"
