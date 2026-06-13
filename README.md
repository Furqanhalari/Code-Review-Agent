# AI PR Review Coach

A minimal, portfolio-ready web app that turns a GitHub pull request URL or raw git diff into structured AI code review feedback.


---

## Why This Exists

Most "code review agent" tutorials jump straight into webhooks, JWT auth, microservices, and React dashboards. That is hard to demo locally and harder to defend in a 30-minute interview.

This project keeps the valuable parts:

- Fetch a PR diff from GitHub
- Ground the LLM with a small RAG knowledge base
- Return structured, validated JSON feedback (Pydantic)
- Persist reviews in SQLite
- Show results in a simple server-rendered UI (Jinja2)

---

## Tech Stack

| Layer      | Choice                                              |
|------------|-----------------------------------------------------|
| Backend    | FastAPI                                             |
| Templates  | Jinja2 (server-rendered HTML)                       |
| Styling    | Tailwind CDN                                        |
| LLM        | LangChain + OpenAI-compatible API (Groq/OpenRouter) |
| RAG        | ChromaDB + local Markdown docs                      |
| Database   | SQLite + SQLAlchemy ORM                             |
| Validation | Pydantic v2                                         |
| Tests      | pytest                                              |

---

## Architecture

```
flowchart LR
    User[Browser] --> FastAPI
    FastAPI --> GitHub[GitHub .diff API]
    FastAPI --> RAG[ChromaDB]
    FastAPI --> LLM[OpenAI-compatible LLM]
    FastAPI --> SQLite[(SQLite DB)]
    RAG --> Docs[review_knowledge/*.md]
```

**Request lifecycle:**

1. User submits a PR URL or pastes a raw diff on `/`
2. If PR URL → `github.py` fetches `https://github.com/owner/repo/pull/N.diff`
3. `rag.py` queries ChromaDB to retrieve the most relevant review-checklist snippets
4. `reviewer.py` sends diff + guidance to the LLM (LangChain) and parses JSON with Pydantic
5. Review + issues are saved to SQLite via SQLAlchemy
6. User is redirected to `/reviews/{id}` and can browse `/history`

---

## Project Structure

```
app/
  main.py              # FastAPI routes and UI glue
  config.py            # Environment settings via dotenv
  db.py                # SQLite engine, session, save helper
  models.py            # SQLAlchemy table definitions
  schemas.py           # Pydantic request/response models
  services/
    github.py          # PR URL parser + diff fetcher
    rag.py             # ChromaDB retrieval
    reviewer.py        # LangChain LLM call + JSON parsing
  templates/           # Jinja2 HTML pages
  static/              # CSS
  review_knowledge/    # Markdown docs used as RAG source

scripts/
  seed.py              # Manually seed ChromaDB knowledge base

tests/
  test_github.py       # Unit tests for URL parser
  test_reviewer.py     # Unit tests for schema + health endpoint

requirements.txt
.env.example
README.md
DEPLOY.md
LEARNING_GUIDE.md
```

---

## Setup

### 1. Clone and create a virtual environment

```bash
python -m venv .venv

# Windows PowerShell
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment variables

```bash
copy .env.example .env      # Windows
# or
cp .env.example .env        # macOS/Linux
```

Edit `.env`:

```env
LLM_API_KEY=your_groq_or_openrouter_key
LLM_BASE_URL=https://api.groq.com/openai/v1
LLM_MODEL=llama-3.3-70b-versatile
GITHUB_TOKEN=                        # optional for public PRs
DATABASE_URL=sqlite:///./reviews.db
```

Get a free API key from [Groq Console](https://console.groq.com) or [OpenRouter](https://openrouter.ai).

### 4. Seed the knowledge base (optional)

```bash
python scripts/seed.py
```

ChromaDB also auto-seeds itself on the first review request.

### 5. Run locally

```bash
uvicorn app.main:app --reload
```

Open: http://127.0.0.1:8000

---

## Port Already in Use? (WinError 10048)

If you see this error when starting the server:

```
[WinError 10048] Only one usage of each socket address is normally permitted
```

Port 8000 is occupied by another process. You have two options:

### Option A — Run on a different port

```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8001
```

Open: http://127.0.0.1:8001

### Option B — Free port 8000 (Windows PowerShell)

```powershell
# Step 1: Find the PID using port 8000
netstat -ano | findstr :8000

# Step 2: Kill it (replace 12345 with the actual PID)
taskkill /PID 12345 /F

# Step 3: Start normally
uvicorn app.main:app --reload
```

---

## Usage Examples

### Submit a GitHub PR URL

```
https://github.com/python/cpython/pull/1
```

### Paste a raw diff

```diff
diff --git a/hello.py b/hello.py
--- a/hello.py
+++ b/hello.py
@@ -1,3 +1,4 @@
 def greet(name):
-    print("Hello " + name)
+    print(f"Hello {name}")
+    return name.upper()
```

Click **Generate Review** → view structured summary and issues grouped by file.

---

## Run Tests

```bash
pytest -v
```

---

## License

MIT — use freely for portfolios and learning.
