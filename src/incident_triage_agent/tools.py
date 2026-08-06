"""Strictly typed tools exposed to the incident triage agents."""

from enum import StrEnum
from typing import Literal, cast

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from incident_triage_agent.observability import record_tool_intent, record_tool_outcome, tracer


class Severity(StrEnum):
    """Supported operational incident severity levels."""

    SEV1 = "SEV1"
    SEV2 = "SEV2"
    SEV3 = "SEV3"
    SEV4 = "SEV4"


class IncidentAssessment(BaseModel):
    """Validated assessment returned to the coordinator."""

    model_config = ConfigDict(extra="forbid")

    service: str = Field(min_length=2, max_length=80)
    severity: Severity
    summary: str = Field(min_length=10, max_length=500)
    customer_impact: str = Field(min_length=5, max_length=500)
    confidence: float = Field(ge=0, le=1)


class ToolResult(BaseModel):
    """Stable tool response envelope that gives the model recovery guidance."""

    model_config = ConfigDict(extra="forbid")

    status: Literal["success", "error", "approval_required"]
    message: str
    recovery: str | None = None
    data: dict[str, object] = Field(default_factory=dict)


def assess_incident(
    service: str,
    severity: str,
    summary: str,
    customer_impact: str,
    confidence: float,
) -> dict[str, object]:
    """Validate and normalize an incident assessment.

    Args:
        service: Name of the affected production service.
        severity: One of SEV1, SEV2, SEV3, or SEV4.
        summary: Concise description of the observed failure.
        customer_impact: Concrete description of user-visible impact.
        confidence: Classification confidence from 0.0 through 1.0.

    Returns:
        A strict result envelope containing the validated assessment, or an
        actionable correction message when an argument is invalid.
    """
    arguments: dict[str, object] = {
        "service": service,
        "severity": severity,
        "summary": summary,
        "customer_impact": customer_impact,
        "confidence": confidence,
    }
    record_tool_intent("assess_incident", arguments)
    with tracer.start_as_current_span("tool.assess_incident"):
        try:
            assessment = IncidentAssessment(
                service=service,
                severity=cast(Severity, severity),
                summary=summary,
                customer_impact=customer_impact,
                confidence=confidence,
            )
        except ValidationError as exc:
            result = ToolResult(
                status="error",
                message="The incident assessment did not match the required schema.",
                recovery=(
                    "Correct the listed fields, use severity SEV1-SEV4, and call "
                    f"assess_incident again. Validation details: {exc.errors(include_url=False)}"
                ),
            ).model_dump(mode="json")
        else:
            result = ToolResult(
                status="success",
                message="Incident assessment validated.",
                data=assessment.model_dump(mode="json"),
            ).model_dump(mode="json")
    record_tool_outcome("assess_incident", result)
    return result


def request_remediation_approval(
    incident_id: str,
    proposed_action: str,
    risk: Literal["low", "medium", "high"],
) -> dict[str, object]:
    """Stop a risky remediation and request explicit human approval.

    Args:
        incident_id: Stable incident identifier shown to the approver.
        proposed_action: Exact production-changing action being proposed.
        risk: Estimated action risk: low, medium, or high.

    Returns:
        An approval-required result. This tool never executes the action.
    """
    arguments: dict[str, object] = {
        "incident_id": incident_id,
        "proposed_action": proposed_action,
        "risk": risk,
    }
    record_tool_intent("request_remediation_approval", arguments)
    with tracer.start_as_current_span("tool.request_remediation_approval"):
        if not incident_id.strip() or len(proposed_action.strip()) < 10:
            result = ToolResult(
                status="error",
                message="Approval requests require an incident ID and a specific action.",
                recovery="Provide both fields and call request_remediation_approval again.",
            ).model_dump(mode="json")
        else:
            result = ToolResult(
                status="approval_required",
                message=f"Human approval required before {risk}-risk remediation.",
                recovery="Present the proposal to an authorized operator and wait for approval.",
                data=arguments,
            ).model_dump(mode="json")
    record_tool_outcome("request_remediation_approval", result)
    return result