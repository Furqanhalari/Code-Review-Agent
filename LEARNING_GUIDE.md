# AI PR Review Coach — Learning Guide

This guide explains every file in the project in plain English, how they connect, and how to talk about them confidently in interviews.

---

## Table of Contents

1. [The Big Picture — What does this app do?](#1-the-big-picture)
2. [app/main.py — The front door](#2-appmainpy)
3. [app/templates/index.html — The web page the user sees](#3-apptemplatesindexhtml)
4. [app/services/github.py — Fetching the PR diff](#4-appservicesgithubpy)
5. [app/services/rag.py — The knowledge retrieval engine](#5-appservicesragpy)
6. [app/services/reviewer.py — Talking to the AI](#6-appservicesreviewerpy)
7. [app/schemas.py — Defining what "valid" means](#7-appschemaspy)
8. [app/models.py — The database tables](#8-appmodelspy)
9. [app/db.py — Connecting to SQLite](#9-appdbpy)
10. [app/templates/review.html and history.html — Results pages](#10-results-pages)
11. [tests/ — Making sure things work](#11-tests)
12. [Full Request Lifecycle — Step by step](#12-full-request-lifecycle)
13. [Key Concept: What is RAG?](#13-what-is-rag)
14. [Key Concept: What is LangChain?](#14-what-is-langchain)
15. [Key Concept: Pydantic Structured Output](#15-pydantic-structured-output)
16. [Key Concept: SQLite Persistence](#16-sqlite-persistence)
17. [Interview Preparation](#17-interview-preparation)
18. [LinkedIn Post Draft](#18-linkedin-post-draft)
19. [Resume Bullets](#19-resume-bullets)
20. [2-Minute Interview Script](#20-2-minute-interview-script)

---

## 1. The Big Picture

**What does this app do?**

A developer pastes a GitHub pull request URL (or a raw git diff) into a web form.
The app:
1. Fetches the code changes (the "diff")
2. Looks up relevant review guidelines from a local knowledge base
3. Sends everything to an AI model
4. Gets back structured JSON feedback
5. Saves it to a database
6. Shows it to the developer in a clean web page

**Why is this interesting?**

It combines four real engineering concepts in one small project:
- **HTTP APIs** (FastAPI + GitHub API)
- **RAG** (Retrieval-Augmented Generation with ChromaDB)
- **LLM integration** (LangChain + Groq/OpenRouter)
- **Database persistence** (SQLite + SQLAlchemy)

---

## 2. app/main.py

### What it does

`main.py` is the **entry point** of the web application. It defines all the URL routes (pages) that the browser can visit.

Think of it like the receptionist at a hotel — it receives every incoming request and decides which room (function) to send it to.

### Routes defined

| URL | Method | What happens |
|-----|--------|--------------|
| `/` | GET | Show the home page (empty form) |
| `/reviews` | POST | User submits a PR URL or diff → triggers the full review pipeline |
| `/reviews/{id}` | GET | Show one saved review |
| `/history` | GET | Show all past reviews |
| `/api/health` | GET | Simple health check endpoint |

### Key concepts it teaches

- **FastAPI route decorators** (`@app.get`, `@app.post`) — how URLs map to Python functions
- **Dependency Injection** (`Depends(get_db)`) — FastAPI automatically creates and closes a DB session per request
- **Form data** (`Form(...)`) — how HTML form submissions are received in Python
- **RedirectResponse** — after saving a review, the user is sent to `/reviews/{id}` (a redirect pattern called POST-Redirect-GET)
- **Template rendering** — how Python data is passed into HTML templates

### How it connects to other files

```
main.py
  ├── imports github.py  (to fetch PR diffs)
  ├── imports reviewer.py (to call the AI)
  ├── imports db.py (to save results)
  └── renders templates/*.html (to show results)
```

### What to say in interviews

> "main.py is the web layer. It handles HTTP routing, reads the form input, calls the service layer (github.py and reviewer.py), saves to the database, and returns an HTML response using Jinja2 templates. I kept it thin — no business logic lives here."

---

## 3. app/templates/index.html

### What it does

This is the **home page** — a simple HTML form with two inputs:
- A GitHub PR URL field
- A textarea to paste a raw diff

### Why it exists

Jinja2 templates let us write HTML once and inject Python data into it using `{{ variable }}` syntax. The `index.html` template receives `error`, `pr_url`, and `raw_diff` variables from `main.py` so the form can show error messages and preserve the user's input on validation errors.

### What concepts it teaches

- **Server-rendered HTML** — Python generates the full HTML page on the server, not JavaScript in the browser
- **Jinja2 template inheritance** — `index.html` extends `base.html` (which defines the navbar, fonts, and styles)
- **Form validation UX** — the form shows an inline error and keeps the user's input when something goes wrong

### What to say in interviews

> "I chose Jinja2 server-rendered templates intentionally — no JavaScript build step, no npm, no React. For a demo tool where simplicity is the goal, this is the right trade-off."

---

## 4. app/services/github.py

### What it does

This file handles **fetching the code diff** from a GitHub pull request URL.

Given a URL like `https://github.com/python/cpython/pull/12345`, it:
1. Parses the URL with a regex to extract `owner`, `repo`, and `pull number`
2. Constructs the direct diff URL: `https://github.com/.../pull/12345.diff`
3. Makes an HTTP GET request using `httpx` (an async HTTP library)
4. Returns the raw diff text

### Why it exists

Separating this into its own file means it's:
- Independently testable (see `tests/test_github.py`)
- Easy to swap out (e.g., replace GitHub API with GitLab someday)
- Focused on one thing (Single Responsibility Principle)

### Key concepts it teaches

- **Regex URL parsing** — `re.compile(...)` with named groups
- **Python dataclasses** — `ParsedPrUrl` is a lightweight data container
- **httpx async client** — like `requests` but works with async Python
- **Optional auth headers** — GITHUB_TOKEN is used when set, otherwise the request is anonymous (works for public repos)

### What to say in interviews

> "github.py is a pure service module with no framework dependencies. I used a regex with named capture groups to parse the URL and validate it strictly, then httpx for the async HTTP call. The dataclass gives me typed properties like `.diff_url` instead of string formatting scattered everywhere."

---

## 5. app/services/rag.py

### What it does

RAG stands for **Retrieval-Augmented Generation**. Instead of giving the AI a blank prompt and hoping it knows your conventions, you first retrieve relevant guidelines from a knowledge base and include them in the prompt.

`rag.py` manages a **ChromaDB vector database** that stores chunks of your `review_knowledge/*.md` files. When a review is requested, it searches for the most relevant chunks and returns them as context for the AI prompt.

### Step by step

1. `_get_collection()` — loads (or creates) the ChromaDB collection
2. `_seed_knowledge_docs()` — reads each `.md` file, splits it into ~800-character chunks, and adds them to ChromaDB
3. `_chunk_markdown()` — splits text by paragraph so chunks don't cut mid-sentence
4. `retrieve_review_guidance()` — the main function called by `reviewer.py`; takes the first 2000 chars of the diff as a search query and returns the top-4 most relevant checklist snippets

### Why it exists

Without RAG, the AI might forget to check security or performance issues. With RAG, every review is grounded in a consistent checklist pulled from your own docs.

### Key concepts it teaches

- **Vector embeddings** — text is converted to numbers (vectors) so similar meanings are "close" in vector space
- **Semantic search** — searching by *meaning*, not exact keyword match
- **Chunking strategy** — why you can't just embed the whole document at once
- **ChromaDB persistent client** — the vector index is saved to disk, not rebuilt every time

### What to say in interviews

> "rag.py uses ChromaDB to do semantic retrieval over my local Markdown checklist docs. When a diff comes in, I embed the first 2000 characters and query ChromaDB for the top 4 most similar checklist entries. Those go into the LLM prompt as context — that's the 'augmented' part of RAG."

---

## 6. app/services/reviewer.py

### What it does

This is **the brain** of the application. It:
1. Truncates very long diffs to 12,000 chars (to stay within LLM context limits)
2. Calls `rag.py` to get relevant guidelines
3. Builds a structured prompt with a system message and user message
4. Calls the LLM via LangChain
5. Parses the JSON response and validates it with Pydantic

### The system prompt

The system prompt tells the AI to act as a senior software engineer and return **only valid JSON** matching a specific schema (no markdown fences, no prose). This is called "structured output via prompting."

### JSON repair logic

Sometimes LLMs return slightly malformed JSON (e.g., a trailing comma). `_parse_review_json` has a fallback:
1. Try `json.loads()` directly
2. Strip markdown fences if present
3. Use regex to remove trailing commas
4. Try `json.loads()` again
5. If still broken, raise a `ValueError` shown to the user

### Key concepts it teaches

- **LangChain `ChatOpenAI`** — a unified LLM client that works with any OpenAI-compatible API (Groq, OpenRouter, etc.)
- **System vs Human messages** — system messages set the AI's behavior; human messages contain the actual input
- **`ainvoke()`** — asynchronous LLM call (non-blocking)
- **Structured output via prompting** — telling the AI exactly what JSON schema to return
- **Pydantic model validation** — `ReviewResultSchema.model_validate(data)` rejects invalid data shapes

### What to say in interviews

> "reviewer.py is where LangChain, RAG, and Pydantic meet. I send a structured system prompt that constrains the LLM to return JSON only, then validate that JSON with Pydantic. If the JSON is malformed, I have a repair step before raising an error. This makes the output reliable and testable."

---

## 7. app/schemas.py

### What it does

Defines **Pydantic models** — Python classes that describe what valid data looks like.

Think of schemas as a contract. If the AI returns `"severity": "critical"` but the schema only allows `"low"`, `"medium"`, or `"high"`, Pydantic immediately raises a validation error.

### Classes defined

| Class | Purpose |
|-------|---------|
| `ReviewIssueSchema` | One issue found in the code (file, line, severity, category, description, suggestion) |
| `ReviewResultSchema` | The full review — a summary string + list of issues |
| `ReviewCreateRequest` | Input validation for the form (either `pr_url` or `raw_diff`) |
| `ReviewIssueResponse` | How an issue is serialized when reading from the DB |
| `ReviewResponse` | How a full review is serialized when reading from the DB |
| `HealthResponse` | Response shape for `/api/health` |

### Why `Literal` types matter

```python
Severity = Literal["low", "medium", "high"]
```

This tells Pydantic (and your IDE) that only these three strings are valid. Any other value raises a `ValidationError`. This is runtime type safety.

### What to say in interviews

> "schemas.py is my data contract layer. Pydantic validates every piece of data flowing in and out of the AI model. I use `Literal` types for severity and category so the AI can't return unexpected values. `model_config = {'from_attributes': True}` lets SQLAlchemy ORM objects be serialized directly — no manual mapping needed."

---

## 8. app/models.py

### What it does

Defines the **SQLAlchemy ORM models** — Python classes that map to SQLite database tables.

Two tables:

**`reviews`** table:
- `id` — auto-incrementing primary key
- `source_type` — `"pr_url"` or `"raw_diff"`
- `source_reference` — the actual URL or `"pasted diff"`
- `pr_title` — extracted from the diff header (optional)
- `summary` — the AI-generated summary
- `created_at` — timestamp set automatically by the DB

**`review_issues`** table:
- `id` — primary key
- `review_id` — foreign key linking back to `reviews`
- `file_path`, `line_number`, `severity`, `category`, `issue`, `suggestion`

### Why two tables?

One review can have many issues — this is a **one-to-many relationship**. Putting them in separate tables (normalized) means you can query issues independently and avoid storing a big blob of JSON.

### Key concepts it teaches

- **ORM (Object-Relational Mapper)** — write Python classes instead of raw SQL
- **Mapped columns** — SQLAlchemy 2.x `Mapped[int]` syntax provides full type hints
- **Relationships** — `relationship("ReviewIssue", ...)` lets you do `review.issues` in Python and SQLAlchemy fetches the related rows
- **Cascade delete** — when a Review is deleted, all its issues are deleted too

### What to say in interviews

> "I used SQLAlchemy's modern Mapped[] syntax for type-safe ORM models. The one-to-many relationship between Review and ReviewIssue is handled by SQLAlchemy's relationship() — so I can do `review.issues` and get all issues without writing a JOIN. Cascade delete keeps the data consistent."

---

## 9. app/db.py

### What it does

Handles the **SQLite database connection** and provides helper functions.

Three responsibilities:
1. **`engine`** — the SQLAlchemy engine connected to `reviews.db` (the SQLite file)
2. **`get_db()`** — a generator function FastAPI calls automatically (dependency injection). It creates a DB session per request and closes it when the request is done — even if an error occurred.
3. **`save_review()`** — creates a `Review` row and all its `ReviewIssue` rows in one transaction

### Why `check_same_thread: False`?

SQLite by default only allows one thread to use a connection. FastAPI is async and may share connections across threads, so this flag is required for SQLite to work correctly with FastAPI.

### Key concepts it teaches

- **Context manager pattern** — `yield` in a generator function means "run the code after yield on cleanup"
- **Database transactions** — `db.flush()`, `db.commit()`, `db.refresh()` — why you need all three
- **Dependency injection** — FastAPI resolves `Depends(get_db)` automatically

### What to say in interviews

> "db.py uses a generator-based context manager for the database session. `yield` gives the session to the route function, then the `finally` block closes it no matter what. This prevents connection leaks. `save_review` does a `flush()` to get the review ID before inserting the issues that need it as a foreign key."

---

## 10. Results Pages

### app/templates/review.html

Shows one saved review:
- PR title and source reference
- AI-generated summary
- Issues grouped by file (using the `issues_by_file` dict from `main.py`)
- Each issue shows: file path, line number, severity badge, category, description, suggestion

The grouping by file is done in Python (`defaultdict(list)`) — the template just iterates over a dict.

### app/templates/history.html

Lists all past reviews:
- Sorted by newest first (done in the DB query with `order_by(Review.created_at.desc())`)
- Each entry links to its full review page
- Shows source type, source reference, and creation time

### What to say in interviews

> "I use Jinja2's `{% for %}` loops and `{{ variable }}` syntax to render dynamic content. The data prep (grouping issues by file, sorting by date) happens in Python, not in the template — templates should just display data, not compute it."

---

## 11. tests/

### test_github.py

Tests the URL parser (`parse_pr_url`) in isolation — no internet, no AI, no database.

- `test_parse_valid_github_pr_url` — happy path
- `test_parse_valid_pr_url_with_trailing_slash` — edge case
- `test_reject_invalid_github_pr_url` — three different bad URLs all raise `ValueError`

### test_reviewer.py

Tests:
- `test_validate_review_schema` — valid Pydantic data passes
- `test_reject_invalid_review_schema` — invalid data raises `ValidationError`
- `test_parse_review_json_with_markdown_fence` — LLM wraps JSON in ```json``` fences, make sure we strip them
- `test_health_route_works` — uses `TestClient` to make a real HTTP request to `/api/health`

### Key concepts it teaches

- **pytest** — test discovery, `assert`, `pytest.raises()`
- **Unit vs integration tests** — `test_github.py` is pure unit testing; `test_health_route_works` is a light integration test
- **FastAPI TestClient** — lets you make HTTP requests to your app without starting a real server
- **Testing error paths** — testing that bad inputs raise errors is as important as testing the happy path

### What to say in interviews

> "I have two test files. test_github.py tests the URL parsing logic with no dependencies at all — fast and reliable. test_reviewer.py tests both pure logic (schema validation) and a light integration (FastAPI TestClient hitting the health endpoint). pytest discovers and runs both with `pytest -v`."

---

## 12. Full Request Lifecycle

Here's exactly what happens when a user submits a GitHub PR URL:

```
Browser
  │
  │  POST /reviews  (pr_url = "https://github.com/python/cpython/pull/1")
  ▼
main.py: create_review()
  │
  ├── Validates that exactly one of pr_url or raw_diff is provided
  │
  ├── github.py: fetch_pr_diff(pr_url)
  │     ├── parse_pr_url() → regex validates URL, extracts owner/repo/number
  │     ├── Builds diff URL: https://github.com/python/cpython/pull/1.diff
  │     └── httpx.AsyncClient.get() → returns raw diff text + PR title
  │
  ├── reviewer.py: generate_review(diff_text)
  │     ├── _truncate_diff() → caps at 12,000 chars
  │     ├── rag.py: retrieve_review_guidance(diff_excerpt)
  │     │     ├── _get_collection() → opens ChromaDB (auto-seeds if empty)
  │     │     └── collection.query() → returns top 4 relevant checklist snippets
  │     ├── Builds prompt = system_prompt + guidance + diff
  │     ├── LangChain ChatOpenAI.ainvoke() → calls Groq/OpenRouter API
  │     └── _parse_review_json() → strips fences, repairs JSON, Pydantic validates
  │
  ├── db.py: save_review()
  │     ├── Inserts Review row → gets review.id
  │     └── Inserts ReviewIssue rows (one per issue)
  │
  └── RedirectResponse to /reviews/{id}
        │
        ▼
     main.py: show_review()
        ├── SQLAlchemy query with joinedload(Review.issues)
        ├── Groups issues by file_path using defaultdict
        └── Renders review.html template → HTML response to browser
```

---

## 13. What is RAG?

**RAG = Retrieval-Augmented Generation**

### The problem RAG solves

A general-purpose LLM doesn't know your team's coding standards, your preferred patterns, or your security requirements. If you just ask it to "review this code", the feedback will be generic.

### How RAG works

Instead of relying on the LLM's training data alone, you:
1. **Index your own documents** — store them in a vector database (ChromaDB)
2. **Retrieve at query time** — when a diff arrives, find the most relevant document chunks
3. **Augment the prompt** — add those chunks to the LLM prompt as extra context
4. **Generate grounded output** — the LLM now responds based on *your* knowledge

### In this project

Your knowledge base is three Markdown files in `app/review_knowledge/`:
- `checklist.md` — general code review checklist
- `security.md` — security-specific guidance
- `performance.md` — performance-specific guidance

These are chunked into ~800-char pieces and embedded into ChromaDB. When a diff arrives, the first 2000 chars of the diff are used as a semantic query to find the top 4 most relevant chunks.

### Why vector search?

Keyword search (like `grep`) misses synonyms and context. "buffer overflow" and "memory corruption" are related, but a keyword search for one won't find the other. Vector embeddings capture semantic meaning.

---

## 14. What is LangChain?

**LangChain** is a Python library that provides a unified interface for working with LLMs.

### Why use it instead of calling the API directly?

| Without LangChain | With LangChain |
|-------------------|----------------|
| Build HTTP request manually | `ChatOpenAI(api_key=..., base_url=...)` |
| Format messages as dicts | `SystemMessage(...)`, `HumanMessage(...)` |
| Handle streaming, retries manually | Built-in |
| Switch providers = rewrite client | Change one line: `base_url=...` |

### In this project

```python
llm = ChatOpenAI(
    api_key=LLM_API_KEY,
    base_url=LLM_BASE_URL,   # Groq, OpenRouter, or any OpenAI-compatible endpoint
    model=LLM_MODEL,
    temperature=0.2,          # Low temp = consistent, less creative
)
response = await llm.ainvoke([SystemMessage(...), HumanMessage(...)])
```

`ainvoke()` is the async version — it doesn't block the web server while waiting for the AI.

The `base_url` trick means you can switch from Groq to OpenRouter to a local Ollama instance by changing one environment variable — no code changes.

---

## 15. Pydantic Structured Output

### The problem

LLMs return text. We want structured data.

If you ask an LLM "return JSON", it might:
- Wrap it in ```json``` code fences
- Add trailing commas
- Use a slightly different field name
- Return prose with JSON embedded in it

### This project's solution

**Step 1: Constrain via prompt**

The system prompt explicitly says:
> "Respond with ONLY valid JSON matching this schema... Do not wrap JSON in markdown fences."

**Step 2: Repair**

If the LLM still wraps it, `_extract_json()` strips the fence.
If there are trailing commas, regex fixes them.

**Step 3: Validate with Pydantic**

```python
ReviewResultSchema.model_validate(data)
```

Pydantic checks:
- All required fields are present
- Types match (`line_number` must be `int | None`)
- Values match Literals (`severity` must be `"low"`, `"medium"`, or `"high"`)

If validation fails, the user sees a clear error message.

### What to say in interviews

> "I use Pydantic for output validation, not just input validation. The LLM must return data that matches my ReviewResultSchema — if it doesn't, we try to repair it, and if repair fails, we surface a clear error. This is production-grade thinking applied to a demo project."

---

## 16. SQLite Persistence

### Why SQLite?

SQLite is a file-based database — it's a single file (`reviews.db`) with no separate server process. For a local demo tool:
- No setup required
- No connection credentials to manage
- Easy to inspect (open with DB Browser for SQLite)
- Works everywhere Python works

### SQLAlchemy ORM

Instead of writing raw SQL:
```sql
INSERT INTO reviews (source_type, summary, ...) VALUES (?, ?, ...)
```

You write Python:
```python
review = Review(source_type="pr_url", summary="Looks good...")
db.add(review)
db.commit()
```

SQLAlchemy translates this to SQL automatically.

### The `created_at` trick

```python
created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
```

`server_default=func.now()` means SQLite itself sets the timestamp when the row is inserted — you don't need to pass it from Python. This is more reliable than `datetime.utcnow()` in application code.

---

## 17. Interview Preparation

### Common questions and answers

**Q: Why FastAPI instead of Flask or Django?**
> FastAPI has native async support, automatic OpenAPI docs, and Pydantic integration built in. For a project involving LLM calls (which are slow I/O), async is the right choice. Django would be overkill — I don't need an admin panel or auth system.

**Q: Why ChromaDB instead of Pinecone or Weaviate?**
> ChromaDB runs locally as a Python library with no external service. For a portfolio project, that means zero infrastructure cost and instant setup. The code would look nearly identical if I switched to Pinecone — just change the client import and connection string.

**Q: What happens if the LLM returns bad JSON?**
> I have a two-step repair: first strip markdown fences with regex, then remove trailing commas with regex. If both fail, I surface a clear error message to the user. In production I'd add structured output via function calling, which guarantees valid JSON from the API.

**Q: How would you scale this?**
> Several ways: add Redis for caching repeated diffs, use PostgreSQL instead of SQLite (one line change in DATABASE_URL), add Celery for async background processing so the HTTP response is immediate, chunk large diffs and batch multiple LLM calls, add a GitHub Actions webhook integration.

**Q: Why no authentication?**
> This is a developer coaching tool, not a production GitHub bot. The decision to skip auth is intentional — it keeps the architecture simple and demos cleanly. If I added auth, the complexity would obscure the interesting parts (RAG + LLM + structured output).

**Q: What are the biggest risks in production?**
> LLM cost (every review calls an API), LLM latency (reviews take 3-10 seconds), prompt injection (someone could craft a diff that manipulates the AI), and diff size (very large PRs hit token limits). I address diff size with truncation and would address the others with rate limiting, output filtering, and chunking.

---

## 18. LinkedIn Post Draft

```
🚀 Built something I'm genuinely proud of: an AI-powered Pull Request Review Coach

The idea: paste a GitHub PR URL → get structured, actionable code review feedback instantly.

What's under the hood:

🔹 FastAPI backend — clean async Python, zero JavaScript
🔹 RAG pipeline — ChromaDB vector search retrieves relevant review guidelines
   before the AI even sees your code
🔹 LangChain + Groq — structured JSON output, validated with Pydantic
🔹 SQLite + SQLAlchemy — full review history, persisted locally
🔹 pytest — unit and integration test coverage

The interesting part? The AI doesn't just free-form review your code.
It first retrieves the most relevant checklist entries from a local knowledge base
(security, performance, maintainability) and uses those as grounded context.
That's RAG — Retrieval-Augmented Generation — applied to code review.

This started as a complex TypeScript/React/Express monorepo.
I stripped it down to pure Python to prove the concept is sound
and to build something I can explain end-to-end in 5 minutes.

Tech: Python · FastAPI · LangChain · ChromaDB · Pydantic · SQLAlchemy · pytest

GitHub: [your repo link here]

#Python #FastAPI #LLM #RAG #LangChain #AIEngineering #OpenToWork
```

---

## 19. Resume Bullets

Pick 3-4 of these depending on the role:

**RAG / AI Engineering angle:**
- Built a RAG pipeline using ChromaDB and LangChain that grounds LLM code reviews with domain-specific checklist documents, reducing generic feedback
- Implemented Pydantic-validated structured output from an OpenAI-compatible LLM (Groq) with automatic JSON repair on malformed responses

**Backend / API angle:**
- Developed an async FastAPI web application with SQLAlchemy/SQLite persistence and Jinja2 server-rendered UI covering full CRUD lifecycle
- Engineered GitHub PR diff ingestion via async httpx with regex URL validation and optional token-based auth for private repositories

**Testing / Software Engineering angle:**
- Maintained pytest unit and integration test suite covering URL parsing, Pydantic schema validation, JSON repair, and FastAPI health endpoints
- Applied Single Responsibility Principle across three service modules (github.py, rag.py, reviewer.py), enabling independent testing and future replacement

---

## 20. 2-Minute Interview Script

Here is a natural, confident way to walk through this project in exactly 2 minutes:

---

*"I built an AI PR Review Coach — a web app where you paste a GitHub pull request URL and get back structured code review feedback.*

*The interesting engineering part is the pipeline. When a request comes in, the app first fetches the raw diff from GitHub using their public diff endpoint. Then — and this is the RAG part — before calling the AI, I do a semantic vector search over my own code review guidelines. These are Markdown files I wrote covering security, performance, and maintainability. They're stored in ChromaDB as vector embeddings. The top 4 most relevant snippets get injected into the AI prompt as context.*

*Then LangChain calls the LLM — I use Groq's Llama model via an OpenAI-compatible API. The system prompt constrains the AI to return only JSON in a specific schema: a summary string and a list of issues with file, line number, severity, category, description, and suggested fix. Pydantic validates that output. If the JSON is malformed, I have a repair step before surfacing an error.*

*The result is saved to SQLite with SQLAlchemy and the user sees the review grouped by file.*

*Why this stack? FastAPI for clean async routing, SQLite because I don't need infrastructure for a demo tool, ChromaDB because it runs as a Python library with no external service, and Pydantic because I want runtime type safety on every piece of AI output.*

*Trade-offs I made deliberately: no auth, no Docker, no webhooks. This is a coaching tool, not a production bot. The simplicity means you can trace a full request in 5 minutes — which I just did."*

---

*End of learning guide. Good luck in your interviews!*
