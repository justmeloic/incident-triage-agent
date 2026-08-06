"""ADK callback-based security policy enforcement."""

from typing import Any

from google.adk.tools.base_tool import BaseTool
from google.adk.tools.tool_context import ToolContext

from incident_triage_agent.observability import TOKEN_PATTERN, logger, redact_sensitive_data


def enforce_tool_policy(
    tool: BaseTool, args: dict[str, Any], tool_context: ToolContext
) -> dict[str, object] | None:
    """Block tool calls containing credential-shaped values before execution."""
    serialized_arguments = str(args)
    if TOKEN_PATTERN.search(serialized_arguments):
        logger.warning(
            "tool_blocked_by_policy",
            agent=tool_context.agent_name,
            tool=tool.name,
            arguments=redact_sensitive_data(args),
        )
        return {
            "status": "error",
            "message": "Tool execution was blocked because arguments may contain a credential.",
            "recovery": "Remove secrets from the request and call the tool again.",
            "data": {},
        }
    return None
