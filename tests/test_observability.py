from incident_triage_agent.observability import redact_sensitive_data


def test_redaction_scrubs_nested_pii_and_secrets() -> None:
    value = {
        "reporter": "operator@example.com",
        "metadata": ["token=abc123", "safe"],
    }

    assert redact_sensitive_data(value) == {
        "reporter": "[REDACTED_EMAIL]",
        "metadata": ["token=[REDACTED_SECRET]", "safe"],
    }
