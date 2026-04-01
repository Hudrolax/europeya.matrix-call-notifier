from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(slots=True)
class CallEvent:
    event_id: str
    room_id: str
    sender: str
    event_type: str
    state_key: str | None
    stream_ordering: int
    origin_server_ts: int
    raw_event: dict[str, Any]

    @property
    def content(self) -> dict[str, Any]:
        content = self.raw_event.get("content", {})
        if isinstance(content, dict):
            return content
        return {}
