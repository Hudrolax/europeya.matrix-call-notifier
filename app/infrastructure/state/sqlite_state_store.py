from __future__ import annotations

import os
import sqlite3


class SQLiteStateStore:
    def __init__(self, database_path: str) -> None:
        os.makedirs(os.path.dirname(database_path) or ".", exist_ok=True)
        self._connection = sqlite3.connect(database_path)
        self._initialize_schema()

    def get_cursor(self) -> int | None:
        row = self._connection.execute(
            "SELECT stream_ordering FROM cursor_state WHERE name = ?",
            ("events",),
        ).fetchone()
        if row is None:
            return None
        return int(row[0])

    def set_cursor(self, stream_ordering: int) -> None:
        self._connection.execute(
            """
            INSERT INTO cursor_state(name, stream_ordering)
            VALUES(?, ?)
            ON CONFLICT(name) DO UPDATE SET stream_ordering = excluded.stream_ordering
            """,
            ("events", stream_ordering),
        )
        self._connection.commit()

    def room_is_active(self, room_id: str) -> bool:
        member_active = self._exists(
            "SELECT 1 FROM active_call_members WHERE room_id = ? LIMIT 1",
            (room_id,),
        )
        if member_active:
            return True

        return self._exists(
            "SELECT 1 FROM legacy_active_calls WHERE room_id = ? LIMIT 1",
            (room_id,),
        )

    def member_is_active(self, room_id: str, state_key: str) -> bool:
        return self._exists(
            """
            SELECT 1
            FROM active_call_members
            WHERE room_id = ? AND state_key = ?
            LIMIT 1
            """,
            (room_id, state_key),
        )

    def activate_member(self, room_id: str, state_key: str, event_id: str) -> None:
        self._connection.execute(
            """
            INSERT INTO active_call_members(room_id, state_key, event_id)
            VALUES(?, ?, ?)
            ON CONFLICT(room_id, state_key) DO UPDATE SET event_id = excluded.event_id, updated_at = CURRENT_TIMESTAMP
            """,
            (room_id, state_key, event_id),
        )
        self._connection.commit()

    def deactivate_member(self, room_id: str, state_key: str) -> None:
        self._connection.execute(
            "DELETE FROM active_call_members WHERE room_id = ? AND state_key = ?",
            (room_id, state_key),
        )
        self._connection.commit()

    def get_legacy_call_id(self, room_id: str) -> str | None:
        row = self._connection.execute(
            "SELECT call_id FROM legacy_active_calls WHERE room_id = ?",
            (room_id,),
        ).fetchone()
        if row is None:
            return None
        return str(row[0])

    def set_legacy_call(self, room_id: str, call_id: str, event_id: str) -> None:
        self._connection.execute(
            """
            INSERT INTO legacy_active_calls(room_id, call_id, event_id)
            VALUES(?, ?, ?)
            ON CONFLICT(room_id) DO UPDATE SET call_id = excluded.call_id, event_id = excluded.event_id, updated_at = CURRENT_TIMESTAMP
            """,
            (room_id, call_id, event_id),
        )
        self._connection.commit()

    def clear_legacy_call(self, room_id: str) -> None:
        self._connection.execute("DELETE FROM legacy_active_calls WHERE room_id = ?", (room_id,))
        self._connection.commit()

    def notice_was_sent(self, source_event_id: str, recipient_user_id: str) -> bool:
        return self._exists(
            """
            SELECT 1
            FROM sent_notices
            WHERE source_event_id = ? AND recipient_user_id = ?
            LIMIT 1
            """,
            (source_event_id, recipient_user_id),
        )

    def mark_notice_sent(self, source_event_id: str, recipient_user_id: str) -> None:
        self._connection.execute(
            """
            INSERT OR IGNORE INTO sent_notices(source_event_id, recipient_user_id)
            VALUES(?, ?)
            """,
            (source_event_id, recipient_user_id),
        )
        self._connection.commit()

    def healthcheck(self) -> None:
        self._connection.execute("SELECT 1").fetchone()

    def close(self) -> None:
        self._connection.close()

    def _exists(self, query: str, params: tuple[object, ...]) -> bool:
        row = self._connection.execute(query, params).fetchone()
        return row is not None

    def _initialize_schema(self) -> None:
        self._connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS cursor_state (
                name TEXT PRIMARY KEY,
                stream_ordering INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS active_call_members (
                room_id TEXT NOT NULL,
                state_key TEXT NOT NULL,
                event_id TEXT NOT NULL,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (room_id, state_key)
            );

            CREATE TABLE IF NOT EXISTS legacy_active_calls (
                room_id TEXT PRIMARY KEY,
                call_id TEXT NOT NULL,
                event_id TEXT NOT NULL,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS sent_notices (
                source_event_id TEXT NOT NULL,
                recipient_user_id TEXT NOT NULL,
                sent_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (source_event_id, recipient_user_id)
            );
            """
        )
        self._connection.commit()
