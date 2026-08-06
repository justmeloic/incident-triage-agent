"""Persistent ADK runtime components for programmatic deployments."""

from google.adk.runners import Runner
from google.adk.sessions import DatabaseSessionService

from incident_triage_agent.agent import root_agent
from incident_triage_agent.config import settings

APP_NAME = "incident_triage_agent"
session_service = DatabaseSessionService(
    db_url=f"sqlite+aiosqlite:///{settings.database_path}"
)
runner = Runner(agent=root_agent, app_name=APP_NAME, session_service=session_service)
