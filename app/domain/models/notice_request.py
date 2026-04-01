from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class NoticeRequest:
    user_id: str
    body: str
    msgtype: str
    source_event_id: str | None = None
