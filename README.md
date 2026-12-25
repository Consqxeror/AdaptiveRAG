# AdaptiveRAG

**Intelligence grounded in evidence.**

A research-oriented document intelligence assistant that retrieves, compares and inspects evidence from private document collections, with optional adaptive retrieval-augmented generation (RAG).

![Release](https://img.shields.io/badge/Release-v1.6.0%20RC-4338CA?style=flat-square) ![API](https://img.shields.io/badge/API-FastAPI-009688?style=flat-square) ![Frontend](https://img.shields.io/badge/Frontend-HTML%20%2F%20React-3178C6?style=flat-square) ![Database](https://img.shields.io/badge/Database-PostgreSQL%20%2B%20pgvector-4169E1?style=flat-square)

[Repository](https://github.com/Consqxeror/AdaptiveRAG) · [Local setup](README.local.md) · [Deployment](CLOUDFLARE-DEPLOY.md) · [Validation](VALIDATION.md)

**[Original interface preview](https://adaptiverag-preview.pandeyabhi941.workers.dev/)** — the original frontend is deployed to Cloudflare. Authentication, uploads, and model inference are disabled until the real backend is hosted. The full application is not live. Cloudflare control-plane deployment and route are confirmed; independent public HTTP verification is pending.

**Source release:** all 158 original archive files were SHA-256 checked and uploaded to `main` ([restore commit](https://github.com/Consqxeror/AdaptiveRAG/commit/97a9399d8fa9621370aa8d75abf1dd243006bc4e)). Existing database migrations and the historical text-only prototype were preserved.

## Features

- Responsive research workspace with light/dark themes, authentication and document library.
- PDF, DOCX and TXT processing, versioned indexing and protected file storage.
- Real lexical evidence search, source passages, comparison and conversation history.
- Optional BGE embeddings, hybrid RRF retrieval, MiniLM reranking, Ollama generation and bounded adaptive recovery.
- Citation checks, structured claim verification and abstention in optional AI mode.
- Pilot A/B/C/D evaluation and measured metrics; no fabricated benchmark results.

## Architecture

```mermaid
flowchart TD
    U[Research workspace] --> API[FastAPI]
    API --> D[Document processing and jobs]
    D --> DB[(SQLite or PostgreSQL + pgvector)]
    API --> R[Retrieval engine]
    DB --> R
    R --> V[Optional LLM and verification]
    V --> E[Evidence and citations]
```

| Layer | Technology |
| --- | --- |
| Default frontend | HTML, CSS, JavaScript |
| Optional frontend | React, TypeScript, Vite |
| Backend | FastAPI, Python, SQLAlchemy |
| Database | SQLite; optional PostgreSQL + pgvector |
| AI | BGE-small-en-v1.5, MiniLM, Ollama |
| Infrastructure | Docker Compose, Cloudflare Tunnel |

## Quick start

Windows PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe start.py
```

Open http://127.0.0.1:8000/. Default mode provides real lexical evidence search without an LLM. See [complete setup](README.local.md) for optional React, PostgreSQL and AI profiles.

## Deployment status

The existing Supabase project is provisioned with a private schema and restricted runtime role. This release adds a managed-schema startup check and a Supabase Docker override; login credentials and actual PostgreSQL application connectivity remain pending. The original UI and Python code are preserved. The full original source is now published; `PUBLISH-GITHUB.cmd` is retained for reviewed local publishing. See [RESTORE-DEPLOY.md](RESTORE-DEPLOY.md) for the secure hosting path. The old TXT-only preview has been replaced at its public route by the original UI with a visible backend-unavailable notice. The historical prototype is retained in source only.

## Project layout

- `frontend/` — runnable browser frontend
- `frontend-next/` — optional React migration frontend
- `backend/` — API, security, database, retrieval and worker
- `research/` — synthetic pilot fixtures
- `tests/` — automated tests
- `docs/`, `infra/`, `scripts/` — documentation, infrastructure and setup

## Validation and security

This is a local release candidate, not a production-certified release. A fresh Python regression run reported 69 passed in 32.35 seconds, but the test process did not exit within the tool timeout. The original frontend preview is not an end-to-end test. Real model inference, PostgreSQL runtime, full React build, browser tests and external security review remain pending. Read [validation](VALIDATION.md) and [Cloudflare validation](CLOUDFLARE-VALIDATION.md) before deployment. Never commit filled environment files, real credentials, model caches or user documents. Keep initial public origin access restricted until security and abuse controls have been verified.

---
**AdaptiveRAG** · Evidence-first document intelligence
