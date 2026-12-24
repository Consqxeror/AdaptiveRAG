# AdaptiveRAG

**Intelligence grounded in evidence.**

A research-oriented document intelligence assistant designed to retrieve, compare and verify evidence from private document collections using adaptive retrieval-augmented generation (RAG).

![Python](https://img.shields.io/badge/Python-FastAPI-3776AB?style=flat-square) ![Frontend](https://img.shields.io/badge/Frontend-React%20%2F%20TypeScript-3178C6?style=flat-square) ![Database](https://img.shields.io/badge/Database-PostgreSQL%20%2B%20pgvector-4169E1?style=flat-square) ![Release](https://img.shields.io/badge/Release-v1.6.0%20RC-4338CA?style=flat-square)

## Project status

| Item | Status |
| --- | --- |
| Repository | Public |
| Source release | v1.6.0 release candidate prepared separately; source upload pending |
| Local evidence-search mode | Previously integration-tested |
| Live website | Not deployed yet |
| Cloudflare | Personal account selected; backend hosting pending |
| Supabase | Existing project access and database configuration pending |
| Real LLM and vector-model runtime | Independent validation pending |

The public demo URL will be added here after the full-stack service is deployed and verified. This repository is being initialized; the application source is not yet present. No scientific benchmark results or production-readiness claims are made.

## Overview

AdaptiveRAG aims to make document-based research more transparent by connecting responses to original passages. The prepared release includes a responsive workspace, a private document library, evidence search, comparison, conversation history, and a pilot evaluation dashboard.

## Technical architecture

```mermaid
flowchart TD
    U[Research workspace] --> API[FastAPI]
    API --> D[Private document processing]
    D --> DB[(SQLite or PostgreSQL + pgvector)]
    API --> R[Adaptive retrieval]
    DB --> R
    R --> V[Optional model generation and claim verification]
    V --> E[Evidence and citations]
```

## Core capabilities in the prepared release

- PDF, DOCX and TXT ingestion, document versioning and background indexing.
- Account-scoped authentication and protected document storage.
- Lexical evidence retrieval in the default local mode.
- Optional BGE embeddings, hybrid retrieval, reciprocal rank fusion, MiniLM reranking and Ollama generation.
- Structured citation validation, bounded adaptive recovery and abstention.
- A/B/C/D pilot evaluation with measured metrics rather than fabricated results.
- Responsive light and dark UI; a separate React/TypeScript migration frontend.

## Technology stack

| Layer | Technology |
| --- | --- |
| Frontend | HTML/CSS/JavaScript; optional React, TypeScript and Vite |
| API | Python, FastAPI, SQLAlchemy |
| Database | SQLite locally; PostgreSQL + pgvector optional |
| AI | BGE-small-en-v1.5, MiniLM cross-encoder, Ollama |
| Infrastructure | Docker Compose, Cloudflare Tunnel configuration |

## Local setup (after source upload)

Windows PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe start.py
```

Open `http://127.0.0.1:8000/`. The default mode retrieves evidence without an LLM. Real AI mode needs model downloads and explicit runtime configuration.

## Deployment plan

Cloudflare will provide the public HTTPS entry point. The existing Python parser, durable worker, database and model runtime require a compatible persistent origin. The existing Supabase project is intended for PostgreSQL and pgvector once access, schema isolation and credentials are verified. A static Pages upload alone is not a functioning full-stack deployment.

The prepared release contains `CLOUDFLARE-DEPLOY.md`, `VALIDATION.md`, `CLOUDFLARE-VALIDATION.md`, environment templates and Docker profiles. These will be available after the source upload. Never commit real environment files, database credentials, tunnel tokens, model caches or user documents.

## Research and validation

This is an academic-oriented release candidate, not a completed scientific benchmark or a production-certified service. Local tests and model-double tests are distinct from real model inference and live end-to-end validation. Full deployment, browser checks and research metrics must be verified independently.

---

**AdaptiveRAG** · Evidence-first document intelligence
