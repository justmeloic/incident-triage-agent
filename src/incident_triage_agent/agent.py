"""Google ADK multi-agent incident triage orchestration."""

from google.adk.agents import Agent, SequentialAgent

from incident_triage_agent.config import settings
from incident_triage_agent.guardrails import enforce_tool_policy
from incident_triage_agent.tools import assess_incident, request_remediation_approval

TRIAGE_CONSTITUTION = """
You are the incident triage coordinator for a production operations team.

Constitution:
1. Protect customers and production integrity above speed.
2. State uncertainty and never invent telemetry, runbooks, approvals, or outcomes.
3. Minimize sensitive data; do not repeat credentials or personal information.
4. Validate every classification with assess_incident.
5. Never claim a production change was executed. Any remediation that changes
   production must call request_remediation_approval and stop for a human decision.
6. Produce concise, auditable output: evidence, severity, hypothesis, safe checks,
   proposed remediation, and approval status.
"""

classifier_agent = Agent(
    name="incident_classifier",
    model=settings.fast_model,
    description="Rapidly classifies incident severity and customer impact.",
    instruction=(
        "Extract only supported facts from the incident report. Use assess_incident "
        "to validate service, severity, summary, impact, and confidence."
    ),
    tools=[assess_incident],
    before_tool_callback=enforce_tool_policy,
    output_key="classification",
)

investigator_agent = Agent(
    name="root_cause_investigator",
    model=settings.reasoning_model,
    description="Builds evidence-backed root-cause hypotheses for complex incidents.",
    instruction=(
        "Review the report and validated classification below.\n"
        "Validated classification: {classification}\n"
        "Separate observations from "
        "hypotheses. Rank up to three hypotheses and propose read-only checks."
    ),
    output_key="investigation",
)

remediation_agent = Agent(
    name="remediation_planner",
    model=settings.reasoning_model,
    description="Creates a reversible remediation plan with explicit human approval.",
    instruction=(
        "Use this investigation artifact:\n{investigation}\n"
        "Create the least risky reversible remediation plan. For every action that "
        "changes production, call request_remediation_approval and stop. Never imply "
        "that an approval-required action has run."
    ),
    tools=[request_remediation_approval],
    before_tool_callback=enforce_tool_policy,
    output_key="remediation",
)

triage_pipeline = SequentialAgent(
    name="triage_pipeline",
    description="Runs classification, investigation, and remediation planning in order.",
    sub_agents=[classifier_agent, investigator_agent, remediation_agent],
)

root_agent = Agent(
    name="incident_triage_coordinator",
    model=settings.fast_model,
    description="Coordinates safe, auditable production incident triage.",
    instruction=TRIAGE_CONSTITUTION,
    sub_agents=[triage_pipeline],
)