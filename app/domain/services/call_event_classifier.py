from __future__ import annotations

from domain.models.call_classification import CallClassification
from domain.models.call_event import CallEvent


class CallEventClassifier:
    def classify(self, event: CallEvent) -> CallClassification:
        content = event.content

        if event.event_type == "org.matrix.msc3401.call.member":
            if not content:
                return CallClassification(kind="matrixrtc_end")

            if content.get("application") != "m.call":
                return CallClassification(kind="ignore", reason="unsupported matrixrtc application")

            return CallClassification(kind="matrixrtc_start", call_id=self._extract_call_id(content))

        if event.event_type == "m.call.invite":
            call_id = self._extract_call_id(content)
            if not call_id:
                return CallClassification(kind="ignore", reason="legacy invite without call_id")
            return CallClassification(kind="legacy_start", call_id=call_id)

        if event.event_type == "m.call.hangup":
            return CallClassification(kind="legacy_end", call_id=self._extract_call_id(content))

        return CallClassification(kind="ignore", reason="unsupported event type")

    @staticmethod
    def _extract_call_id(content: dict[str, object]) -> str | None:
        value = content.get("call_id")
        if isinstance(value, str) and value.strip():
            return value.strip()
        return None
