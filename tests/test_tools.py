from incident_triage_agent.tools import assess_incident, request_remediation_approval


def test_assess_incident_accepts_strict_valid_input() -> None:
    result = assess_incident(
        service="checkout-api",
        severity="SEV1",
        summary="Checkout requests are returning HTTP 503 responses.",
        customer_impact="Customers cannot complete purchases.",
        confidence=0.95,
    )

    assert result["status"] == "success"
    assert result["data"]["severity"] == "SEV1"


def test_assess_incident_returns_guided_validation_error() -> None:
    result = assess_incident("x", "urgent", "short", "none", 2.0)

    assert result["status"] == "error"
    assert "call assess_incident again" in result["recovery"]


def test_remediation_always_stops_for_human_approval() -> None:
    result = request_remediation_approval(
        incident_id="INC-1042",
        proposed_action="Roll back checkout-api deployment release-42.",
        risk="high",
    )

    assert result["status"] == "approval_required"
    assert "wait for approval" in result["recovery"]
