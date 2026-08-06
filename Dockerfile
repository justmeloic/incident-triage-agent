FROM python:3.11-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8080

WORKDIR /app
RUN addgroup --system agent && adduser --system --ingroup agent agent
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-cache-dir .
RUN mkdir -p /app/data && chown -R agent:agent /app

USER agent
EXPOSE 8080
CMD ["sh", "-c", "adk web --host 0.0.0.0 --port ${PORT} src"]
