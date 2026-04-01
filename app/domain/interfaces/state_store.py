from __future__ import annotations

from typing import Protocol


class StateStore(Protocol):
    def get_cursor(self) -> int | None:
        ...

    def set_cursor(self, stream_ordering: int) -> None:
        ...

    def room_is_active(self, room_id: str) -> bool:
        ...

    def member_is_active(self, room_id: str, state_key: str) -> bool:
        ...

    def activate_member(self, room_id: str, state_key: str, event_id: str) -> None:
        ...

    def deactivate_member(self, room_id: str, state_key: str) -> None:
        ...

    def get_legacy_call_id(self, room_id: str) -> str | None:
        ...

    def set_legacy_call(self, room_id: str, call_id: str, event_id: str) -> None:
        ...

    def clear_legacy_call(self, room_id: str) -> None:
        ...

    def notice_was_sent(self, source_event_id: str, recipient_user_id: str) -> bool:
        ...

    def mark_notice_sent(self, source_event_id: str, recipient_user_id: str) -> None:
        ...

    def healthcheck(self) -> None:
        ...

    def close(self) -> None:
        ...
