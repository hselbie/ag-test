FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PORT=8080

WORKDIR /app

COPY pyproject.toml .
COPY vendor/ ./vendor/
COPY learned-rules/ ./learned-rules/
COPY agent_gym_config.json .
COPY healthcare_agent/ ./healthcare_agent/
COPY server.py .

RUN pip install --no-cache-dir ./vendor/agent-gym-sdk .

EXPOSE 8080

CMD ["sh", "-c", "uvicorn server:fastapi_app --host 0.0.0.0 --port ${PORT:-8080}"]
