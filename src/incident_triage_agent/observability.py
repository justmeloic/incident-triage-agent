"""Structured logging, PII redaction, and OpenTelemetry setup."""

import re
from collections.abc import Mapping, MutableMapping
from typing import Any, cast, overload

import structlog
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter

from incident_triage_agent.config import settings

EMAIL_PATTERN = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
TOKEN_PATTERN = re.compile(r"(?i)\b(api[_-]?key|token|authorization)\s*[:=]\s*[^\s,]+")


@overload
def redact_sensitive_data(value: str) -> str: ...


@overload
def redact_sensitive_data(value: Mapping[str, Any]) -> dict[str, Any]: ...


@overload
def redact_sensitive_data(value: list[Any]) -> list[Any]: ...


@overload
def redact_sensitive_data(value: object) -> object: ...


def redact_sensitive_data(value: object) -> object:
    """Recursively scrub common email and credential patterns before storage."""
    if isinstance(value, str):
        value = EMAIL_PATTERN.sub("[REDACTED_EMAIL]", value)
        return TOKEN_PATTERN.sub(r"\1=[REDACTED_SECRET]", value)
    if isinstance(value, Mapping):
        return {key: redact_sensitive_data(item) for key, item in value.items()}
    if isinstance(value, list):
        return [redact_sensitive_data(item) for item in value]
    return value


def add_redaction(
    _logger: object, _method_name: str, event_dict: MutableMapping[str, Any]
) -> Mapping[str, Any]:
    """Structlog processor that redacts every emitted field."""
    return cast(Mapping[str, Any], redact_sensitive_data(event_dict))


def configure_observability() -> structlog.stdlib.BoundLogger:
    """Configure JSON logs and a trace provider for request-level spans."""
    provider = TracerProvider()
    exporter = (
        OTLPSpanExporter(endpoint=settings.otlp_endpoint)
        if settings.otlp_endpoint
        else ConsoleSpanExporter()
    )
    provider.add_span_processor(BatchSpanProcessor(exporter))
    trace.set_tracer_provider(provider)
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.TimeStamper(fmt="iso"),
            add_redaction,
            structlog.processors.JSONRenderer(),
        ]
    )
    return cast(structlog.stdlib.BoundLogger, structlog.get_logger("incident_triage"))


logger = configure_observability()
tracer = trace.get_tracer("incident_triage_agent")


def record_tool_intent(tool_name: str, arguments: dict[str, object]) -> None:
    """Record an agent's intended tool action before execution."""
    logger.info("tool_intent", tool=tool_name, arguments=arguments)


def record_tool_outcome(tool_name: str, outcome: dict[str, object]) -> None:
    """Record the actual tool outcome after execution."""
    logger.info("tool_outcome", tool=tool_name, outcome=outcome)
