from incident_triage_agent.memory import AsyncSessionMemory, MemoryEntry


async def test_session_memory_persists_entries(tmp_path) -> None:
    memory = AsyncSessionMemory(str(tmp_path / "sessions.db"))
    await memory.initialize()
    await memory.append("session-1", MemoryEntry(role="user", content="API latency is high"))

    assert await memory.recent("session-1") == [
        MemoryEntry(role="user", content="API latency is high")
    ]
