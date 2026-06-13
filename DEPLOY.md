# Deployment Guide

Deploy **AI PR Review Coach** for free or low cost. The app is a single Python process — no Docker required.

## Start Command

All platforms should use:

```bash
uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

On Render, `$PORT` is injected automatically. Locally, default to `8000`:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## Required Environment Variables

| Variable | Required | Example |
|----------|----------|---------|
| `LLM_API_KEY` | Yes | Groq or OpenRouter API key |
| `LLM_BASE_URL` | Yes | `https://api.groq.com/openai/v1` |
| `LLM_MODEL` | Yes | `llama-3.3-70b-versatile` |
| `GITHUB_TOKEN` | No | GitHub PAT for private PRs / higher rate limits |
| `DATABASE_URL` | No | Defaults to `sqlite:///./reviews.db` |

### Groq example

```env
LLM_API_KEY=gsk_...
LLM_BASE_URL=https://api.groq.com/openai/v1
LLM_MODEL=llama-3.3-70b-versatile
```

### OpenRouter example

```env
LLM_API_KEY=sk-or-...
LLM_BASE_URL=https://openrouter.ai/api/v1
LLM_MODEL=meta-llama/llama-3.3-70b-instruct
```

## Render (Recommended)

1. Push the repo to GitHub.
2. In [Render](https://render.com), create a **New Web Service**.
3. Connect your repository.
4. Settings:
   - **Runtime**: Python 3
   - **Build command**: `pip install -r requirements.txt`
   - **Start command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
5. Add environment variables from the table above.
6. Deploy.

### Render notes

- SQLite persists only on a persistent disk. For a free demo, ephemeral storage is fine — reviews reset on redeploy.
- For durable history, attach a Render disk or switch `DATABASE_URL` to a hosted Postgres later.

## Hugging Face Spaces (Alternative)

1. Create a new **Space** with the **Docker → Gradio** or **Static** SDK is not ideal; use a custom **Docker** space or a Python SDK space with a `app.py` entry if you adapt the start command.
2. Simpler approach: use a **Docker Space** with this `Dockerfile`:

```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
CMD uvicorn app.main:app --host 0.0.0.0 --port 7860
```

3. Set secrets in Space settings (`LLM_API_KEY`, etc.).
4. HF Spaces expose port `7860`.

For a student portfolio, Render is usually simpler than Spaces for a full FastAPI app.

## Health Check

Configure your platform to hit:

```
GET /api/health
```

Expected response:

```json
{
  "status": "ok",
  "timestamp": 1710000000.123
}
```

## Post-Deploy Smoke Test

1. Open the root URL — form should load.
2. Paste a small raw diff and submit.
3. Confirm review page shows summary + issues.
4. Open `/history` — previous review appears.
