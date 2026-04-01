from __future__ import annotations

import json

import psycopg
from psycopg.rows import dict_row

from domain.models.call_event import CallEvent


class SynapseCallEventRepository:
    def __init__(self, dsn: str, local_server_name: str) -> None:
        self._dsn = dsn
        self._local_server_name = local_server_name

    def get_max_stream_ordering(self) -> int:
        query = """
            SELECT COALESCE(MAX(stream_ordering), 0) AS max_stream_ordering
            FROM events
            WHERE type IN ('org.matrix.msc3401.call.member', 'm.call.invite', 'm.call.hangup')
        """
        row = self._fetch_one(query)
        return int(row["max_stream_ordering"])

    def fetch_call_events_after(self, stream_ordering: int, limit: int) -> list[CallEvent]:
        query = """
            SELECT
                e.event_id,
                e.room_id,
                e.sender,
                e.type AS event_type,
                e.state_key,
                e.stream_ordering,
                e.origin_server_ts,
                ej.json AS raw_json
            FROM events e
            JOIN event_json ej ON ej.event_id = e.event_id
            WHERE
                e.stream_ordering > %(stream_ordering)s
                AND e.type IN ('org.matrix.msc3401.call.member', 'm.call.invite', 'm.call.hangup')
            ORDER BY e.stream_ordering ASC
            LIMIT %(limit)s
        """
        rows = self._fetch_all(query, {"stream_ordering": stream_ordering, "limit": limit})
        return [
            CallEvent(
                event_id=row["event_id"],
                room_id=row["room_id"],
                sender=row["sender"],
                event_type=row["event_type"],
                state_key=row["state_key"],
                stream_ordering=int(row["stream_ordering"]),
                origin_server_ts=int(row["origin_server_ts"]),
                raw_event=json.loads(row["raw_json"]),
            )
            for row in rows
        ]

    def fetch_local_joined_members(self, room_id: str) -> list[str]:
        query = """
            SELECT cse.state_key
            FROM current_state_events cse
            JOIN users u ON u.name = cse.state_key
            WHERE
                cse.room_id = %(room_id)s
                AND cse.type = 'm.room.member'
                AND cse.membership = 'join'
                AND u.deactivated = 0
                AND cse.state_key LIKE %(server_suffix)s
            ORDER BY cse.state_key ASC
        """
        rows = self._fetch_all(
            query,
            {
                "room_id": room_id,
                "server_suffix": f"%:{self._local_server_name}",
            },
        )
        return [str(row["state_key"]) for row in rows]

    def _fetch_all(self, query: str, params: dict[str, object] | None = None) -> list[dict[str, object]]:
        with psycopg.connect(self._dsn, autocommit=True, row_factory=dict_row) as conn:
            with conn.cursor() as cursor:
                cursor.execute(query, params)
                return list(cursor.fetchall())

    def _fetch_one(self, query: str, params: dict[str, object] | None = None) -> dict[str, object]:
        with psycopg.connect(self._dsn, autocommit=True, row_factory=dict_row) as conn:
            with conn.cursor() as cursor:
                cursor.execute(query, params)
                row = cursor.fetchone()
                if row is None:
                    raise RuntimeError("Expected at least one row from Synapse query.")
                return dict(row)
