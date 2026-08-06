"""Non-blocking persistent session memory with bounded history."""

import asyncio
import json
import sqlite3
from dataclasses import dataclass
from pathlib import Path

from incident_triage_agent.config import settings
from incident_triage_agent.observability import redact_sensitive_data


@dataclass(frozen=True)
class MemoryEntry:
    """A single persisted conversation event."""

    role: str
    content: str


class AsyncSessionMemory:
    """Persist and retrieve bounded session history without blocking the event loop."""

    def __init__(self, database_path: str = settings.database_path) -> None:
        self.database_path = Path(database_path)

    async def initialize(self) -> None:
        """Create the session table in a worker thread when absent."""
        await asyncio.to_thread(self._initialize_sync)

    async def append(self, session_id: str, entry: MemoryEntry) -> None:
        """Persist one event and compact old history in the background."""
        await asyncio.to_thread(self._append_sync, session_id, entry)

    async def recent(self, session_id: str) -> list[MemoryEntry]:
        """Return the bounded recent history for one session."""
        rows = await asyncio.to_thread(self._recent_sync, session_id)
        return [MemoryEntry(role=row[0], content=row[1]) for row in rows]

    def _connect(self) -> sqlite3.Connection:
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        return sqlite3.connect(self.database_path)

    def _initialize_sync(self) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS session_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            connection.execute(
                "CREATE INDEX IF NOT EXISTS idx_session_events_session "
                "ON session_events(session_id, id)"
            )

    def _append_sync(self, session_id: str, entry: MemoryEntry) -> None:
        redacted_content = redact_sensitive_data(entry.content)
        with self._connect() as connection:
            connection.execute(
                "INSERT INTO session_events(session_id, role, content) VALUES (?, ?, ?)",
                (session_id, entry.role, json.dumps(redacted_content)),
            )
            connection.execute(
                """
                DELETE FROM session_events
                WHERE session_id = ? AND id NOT IN (
                    SELECT id FROM session_events
                    WHERE session_id = ? ORDER BY id DESC LIMIT ?
                )
                """,
                (session_id, session_id, settings.max_history_messages),
            )

    def _recent_sync(self, session_id: str) -> list[tuple[str, str]]:
        with self._connect() as connection:
            rows: list[tuple[str, str]] = connection.execute(
                "SELECT role, content FROM session_events "
                "WHERE session_id = ? ORDER BY id DESC LIMIT ?",
                (session_id, settings.max_history_messages),
            ).fetchall()
        entries: list[tuple[str, str]] = []
        for role, content in reversed(rows):
            decoded_content = json.loads(content)
            if not isinstance(decoded_content, str):
                raise ValueError("Persisted memory content must decode to a string.")
            entries.append((role, decoded_content))
        return entries
