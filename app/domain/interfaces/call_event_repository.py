from __future__ import annotations

from typing import Protocol

from domain.models.call_event import CallEvent


class CallEventRepository(Protocol):
    def get_max_stream_ordering(self) -> int:
        ...

    def fetch_call_events_after(self, stream_ordering: int, limit: int) -> list[CallEvent]:
        ...

    def fetch_local_joined_members(self, room_id: str) -> list[str]:
        ...
