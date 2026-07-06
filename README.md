# aix-agent-starter

Build a governed AIX agent in about 30 minutes. The template is intentionally small: a FastAPI app, a LangGraph-compatible loop, one sample tool, one knowledge source, gateway-only model calls, prompt serving, retrieval evidence, value outcome emission, and a console adapter example.

## What this gives you

- A workload-scoped AIX gateway client using `AIX_RUNTIME_KEY`.
- Prompt pull with TTL, ETag, last-known-good fallback, and content hash attestation.
- Retrieval evidence writes for cited chunks.
- Value outcome emission without fabricating approval or ROI.
- A console adapter file so the agent can appear in the AIX Agent Console.
- Docker and Kubernetes examples with the `aix.cloudverse.ai/workload-id` label.

## 30-minute path

1. Clone and install:

```bash
git clone https://github.com/CloudVerse-Pte-Ltd/aix-agent-starter.git
cd aix-agent-starter
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev,langgraph]"
```

2. Create a governed workload in AIX and mint a runtime key for that workload.

3. Configure the agent:

```bash
export AIX_RUNTIME_KEY="aix_live_..."
export AIX_WORKLOAD_ID="your-workload-id"
export AIX_GATEWAY_BASE_URL="https://aix.cloudverse.ai/v1"
export AIX_CONTROL_PLANE_BASE_URL="https://aix.cloudverse.ai"
export AIX_MODEL="aix/auto"
export AIX_PROMPT_NAME="starter-agent-system"
```

4. Run locally:

```bash
uvicorn aix_agent_starter.app:app --reload --port 8080
curl -s http://127.0.0.1:8080/health
curl -s -X POST http://127.0.0.1:8080/ask \
  -H 'content-type: application/json' \
  -d '{"question":"How do I connect this agent to AIX?","endUserId":"demo@example.com"}' | jq
```

5. Deploy:

```bash
docker build -t aix-agent-starter:local .
kubectl apply -f examples/k8s/deployment.yaml
```

6. Discovery and governance:

- AIX discovers the workload from the Kubernetes label.
- Govern the agent with a governance profile.
- Add an adapter in AIX using `examples/console-adapter/aix-console-adapter.ts`.
- Open the Agent Console and ask a real question.

## Honesty rules

The template never fabricates evidence. Missing fields remain missing:

- No run id returned by AIX means the response says `runId: null`.
- No prompt registry response means the prompt is marked stale/local.
- No retrieval hits means citations are empty and no retrieval evidence is written.
- Value outcomes are emitted only when your code explicitly calls the emitter.

## Endpoints

- `GET /health`: runtime readiness and prompt/cache metadata.
- `POST /ask`: question to governed agent.
- `POST /value-outcome`: optional value outcome event.

`POST /ask` returns:

```json
{
  "answer": "string",
  "citations": [{"ref":"data/knowledge/sample.md#0","title":"Sample","score":0.92}],
  "evidence": {
    "runId": "real AIX run id or null",
    "promptId": "registry prompt id or null",
    "promptVersion": "registry version or null",
    "route": "gateway metadata or null",
    "cost": "see run"
  }
}
```

## Files to customize

- `data/knowledge/sample.md`: replace with your source material.
- `src/aix_agent_starter/app.py`: replace `sample_tool_lookup_status`.
- `examples/console-adapter/aix-console-adapter.ts`: copy into the AIX BFF adapter registry when you are ready to expose this agent in the console.

