from __future__ import annotations

from typing import Protocol

from domain.models.notice_request import NoticeRequest


class NoticeSender(Protocol):
    def send_server_notice(self, request: NoticeRequest) -> None:
        ...

    def healthcheck(self) -> None:
        ...

    def close(self) -> None:
        ...
