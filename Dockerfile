FROM python:3.12-slim

WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
COPY data ./data
RUN pip install --no-cache-dir .

ENV AIX_KNOWLEDGE_DIR=/app/data/knowledge
EXPOSE 8080
CMD ["uvicorn", "aix_agent_starter.app:app", "--host", "0.0.0.0", "--port", "8080"]

