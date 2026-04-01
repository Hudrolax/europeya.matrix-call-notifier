from __future__ import annotations

from typing import Any

import httpx

from domain.models.notice_request import NoticeRequest


class SynapseAdminClient:
    def __init__(
        self,
        base_url: str,
        request_timeout_seconds: float,
        admin_user: str | None = None,
        admin_password: str | None = None,
        access_token: str | None = None,
    ) -> None:
        self._admin_user = admin_user
        self._admin_password = admin_password
        self._access_token = access_token
        self._client = httpx.Client(base_url=base_url, timeout=request_timeout_seconds)

    def send_server_notice(self, request: NoticeRequest) -> None:
        payload = {
            "user_id": request.user_id,
            "content": {
                "msgtype": request.msgtype,
                "body": request.body,
            },
        }
        self._request("POST", "/_synapse/admin/v1/send_server_notice", json=payload)

    def healthcheck(self) -> None:
        self._request("GET", "/_matrix/client/v3/account/whoami")

    def close(self) -> None:
        self._client.close()

    def _request(self, method: str, path: str, json: dict[str, Any] | None = None) -> httpx.Response:
        response = self._client.request(method, path, json=json, headers=self._auth_headers())
        if response.status_code == 401 and self._can_relogin():
            self._access_token = None
            response = self._client.request(method, path, json=json, headers=self._auth_headers())

        response.raise_for_status()
        return response

    def _auth_headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self._ensure_access_token()}",
        }

    def _ensure_access_token(self) -> str:
        if self._access_token:
            return self._access_token

        if not self._can_relogin():
            raise RuntimeError("No usable Synapse admin credentials configured.")

        response = self._client.post(
            "/_matrix/client/v3/login",
            json={
                "type": "m.login.password",
                "identifier": {
                    "type": "m.id.user",
                    "user": self._admin_user,
                },
                "password": self._admin_password,
                "initial_device_display_name": "europeya.matrix-call-notifier",
            },
        )
        response.raise_for_status()
        payload = response.json()
        access_token = payload.get("access_token")
        if not isinstance(access_token, str) or not access_token:
            raise RuntimeError("Synapse login did not return an access_token.")

        self._access_token = access_token
        return access_token

    def _can_relogin(self) -> bool:
        return bool(self._admin_user and self._admin_password)
