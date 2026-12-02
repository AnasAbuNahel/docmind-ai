<div align="center">

# 🧠 DocMind AI

**Chat with your documents. Upload PDFs and notes, ask questions in plain language, and get answers grounded in your files with a citation on every claim.**

Retrieval-Augmented Generation (RAG) with a Flask API, hybrid search and Claude, behind a streaming React interface.

![CI](https://github.com/AnasAbuNahel/docmind-ai/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.1-000000?logo=flask&logoColor=white)
![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-5-3178C6?logo=typescript&logoColor=white)
![Claude](https://img.shields.io/badge/LLM-Claude-D97757)
![License](https://img.shields.io/badge/license-MIT-green)

<img src="docs/screenshots/answer.png" alt="DocMind answering a question with citations and the source panel open" width="900">

</div>

---

## ✨ What it does

- **Upload** PDF, TXT or Markdown files (drag & drop). Text is extracted, cleaned and split into overlapping chunks that keep their page numbers.
- **Ask** anything. The answer **streams token by token** (Server-Sent Events), like ChatGPT.
- **Every claim is cited**: `[1]` `[2]` chips open the exact passage and page it came from, so answers can be checked.
- **Scope questions** to specific documents, keep **conversation history**, and ask follow-ups with context.
- **Demo mode**: with no API key the app still works end to end and returns the best-matching passages with citations, so anyone can try it for free.

## 🧩 How the RAG pipeline works

```
 Upload ──► validate (extension + magic bytes) ──► extract text (pypdf) ──► clean & re-flow
                                                                          │
                                                ┌─────────────────────────┘
                                                ▼
                         chunk (~900 chars, 150 overlap, page-aware) ──► store in SQL
                                                │                         (+ optional Voyage embeddings)
 Question ─────────────────────────────────────►│
                                                ▼
           BM25 keyword ranking ─┐
                                 ├─► Reciprocal Rank Fusion ──► top-k passages
   cosine vector ranking ────────┘     (when embeddings are on)        │
                                                                       ▼
          Claude (streaming, numbered <source> tags, cite-or-decline rules) ──► SSE ──► React UI
```

| Step | Implementation |
|---|---|
| Keyword search | Hand-written **BM25** (k1 = 1.5, b = 0.75) with Unicode tokenization, so Arabic and English both work. No external service needed. |
| Semantic search | Optional **Voyage AI embeddings** + cosine similarity (NumPy). If the service is down, search falls back to BM25 automatically. |
| Fusion | **Reciprocal Rank Fusion** merges both rankings, rewarding passages that score well on both. |
| Generation | **Claude** via the official Anthropic SDK, streamed. Configurable model and effort, with server-side refusal fallback enabled. |
| Grounding | The system prompt requires answers only from the provided sources, a `[n]` citation per claim, and an honest "not in your documents" when the answer isn't there. |

## 🔐 Security

| Concern | How it's handled |
|---|---|
| Session theft (XSS) | JWTs live in **httpOnly cookies**; refresh token scoped to `/api/auth/`; nothing in `localStorage`. |
| CSRF | **Double-submit CSRF token** required on every unsafe request (tested). |
| Malicious uploads | Extension **and magic-byte** validation, `secure_filename`, 10 MB limit, page limit, encrypted PDFs rejected. Only extracted text is stored, never the raw file. |
| Prompt injection | Document text is wrapped in `<source>` tags and the model is told to treat it as data, not instructions. |
| Multi-tenant isolation | Every query filters by owner; another user's document or conversation returns **404** (tested). |
| Abuse | **Rate limits** on auth (10/min), uploads (20/min) and questions (20/min), stored in Redis in production. |
| Input validation | **Pydantic** schemas on every request body. |
| Headers | HSTS, `nosniff`, `X-Frame-Options: DENY`, COOP, plus a strict **Content-Security-Policy** from nginx. |
| Secrets | The app refuses to start in production without strong `SECRET_KEY` / `JWT_SECRET_KEY`. The container runs as a non-root user. |

## ⚡ Performance

- **Streaming responses**: the first words show up almost immediately instead of after the whole answer is generated. nginx is configured with `proxy_buffering off` for SSE.
- gunicorn **threaded workers** so long-lived streams don't block other users.
- Indexed `(owner_id, document_id)` lookups; embeddings are computed once at upload, never per question.
- Front end: route-level code splitting, vendor chunks, React Query caching and request cancellation (a **Stop** button aborts generation).

## 🖼️ Screenshots

| Workspace | Sign up | Mobile |
|---|---|---|
| ![Home](docs/screenshots/home.png) | ![Register](docs/screenshots/register.png) | ![Mobile](docs/screenshots/mobile.png) |

> The screenshots show **demo mode** (no API key). With `ANTHROPIC_API_KEY` set, Claude writes the answer in prose with the same citation chips.

## 🚀 Getting started

### Docker

```bash
cp backend/.env.example .env          # optionally add ANTHROPIC_API_KEY / VOYAGE_API_KEY
docker compose --env-file .env up --build
```

Open **http://localhost:8081**, create an account and upload the files in [`samples/`](samples).

### Local development

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
FLASK_ENV=development flask --app wsgi run      # http://localhost:5000
```

```bash
cd frontend
npm install
npm run dev                                      # http://localhost:5174 (proxies /api)
```

### Configuration

| Variable | Purpose |
|---|---|
| `ANTHROPIC_API_KEY` | Enables Claude answers (otherwise demo mode). |
| `CLAUDE_MODEL` / `CLAUDE_EFFORT` | Model (default `claude-opus-5-5`) and effort (`low`…`max`, default `medium`). |
| `VOYAGE_API_KEY` / `VOYAGE_MODEL` | Enables semantic embeddings for hybrid search. |
| `DATABASE_URL` | SQLAlchemy URL, e.g. PostgreSQL. |
| `RATELIMIT_STORAGE_URI` | `redis://…` in production. |

## 🧪 Tests

```bash
cd backend && pytest      # 34 tests: auth, CSRF, uploads, isolation, retrieval, streaming, Claude client
cd frontend && npm test   # SSE parser, citation linking, message rendering
```

The Claude integration is tested against a **mocked HTTP transport**. The tests check the exact request sent (model, effort, streaming, refusal fallback, source formatting) and the handling of refusals and auth errors, with no network calls and no API key needed. CI runs lint, tests and the production build on every push, then builds the Docker images.

## 📁 Project structure

```
backend/
  app/auth.py            register / login / refresh / logout (cookie JWT + CSRF)
  app/documents.py       upload, list, delete (validation + ingestion)
  app/chat.py            conversations + streaming /ask endpoint (SSE)
  app/services/ingest.py      text extraction, cleaning, page-aware chunking
  app/services/retrieval.py   BM25, vector ranking, Reciprocal Rank Fusion
  app/services/embeddings.py  Voyage AI client with graceful fallback
  app/services/llm.py         Claude streaming answerer + demo answerer
frontend/
  src/lib/sse.ts         incremental Server-Sent-Events parser
  src/lib/ask.ts         streaming client with silent token refresh
  src/components/        sidebar, knowledge base, messages, citations, source panel
samples/                 demo documents to try the app with
```

---

<div align="center">

Built by **[Anas Abu Nahel](https://github.com/AnasAbuNahel)**, Full-Stack Developer (React · Django · Flask · AI integration).
Need an AI assistant trained on your company's documents? Let's talk.

</div>
