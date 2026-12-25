# AdaptiveRAG — Evidence-first Document Intelligence

**Current cumulative release: v1.6.0 — final local website release candidate.** Start with [final release guide](docs/PHASE_06_FINAL_RELEASE.md), [validation](VALIDATION.md) and [measured smoke report](docs/RELEASE_SMOKE_RESULTS.json).

**Quickest launch:** Windows: double-click `START-WINDOWS.cmd`; macOS/Linux: `sh START-MAC-LINUX.sh`. Python and first-run dependency installation required. The default website opens at http://127.0.0.1:8000 and works without npm or AI model downloads. Optional LLM mode and React preview need separate setup. This is not public production-certified software.

**Phase 2 Premium Website Design · v1.2.0**

The default Python-served website now has a redesigned premium public landing page, responsive navigation, capability grid, research section, FAQ, and real sign-in/registration screens. The existing workspace, document processing, evidence search and history remain available. A matching React/TypeScript/Vite implementation in `frontend-next/` includes public routes and authentication actions wired to the existing API, plus the Phase 1 architecture and read-only workspace previews. See [Phase 2](docs/PHASE_02_PREMIUM_DESIGN.md) and [Phase 1](docs/PHASE_01_WEBSITE_FOUNDATION.md). React dependencies are declared but could not be installed in the build environment; the full React build and browser checks remain unverified. No npm is needed for the default website.

See `docs/STEP_01_FOUNDATION.md` for incremental changes. Run `python start.py --check` after installing dependencies to check configuration and required assets without creating a database. Use `python start.py --port 8080` to change the local port, or `python start.py --data-dir /path/to/private-data` to isolate stored content. Setup helpers: `scripts/setup.ps1` (Windows) and `sh scripts/setup.sh` (macOS/Linux).

A working local-first website implementation, built from the AdaptiveRAG six-phase roadmap. This is a **local MVP / research starter**, not a certified production release or a completed thesis experiment.

## Quick start (Windows, macOS, Linux)

1. Extract the ZIP, then open the `AdaptiveRAG` folder in VS Code or another editor.
2. Install Python 3.11–3.13 and ensure it is available on your PATH. The reference tests were run on Python 3.13.5.
3. Open a terminal in the extracted folder.

Windows PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe start.py
```

macOS / Linux:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python start.py
```

4. Open **http://127.0.0.1:8000/**. Create your own account (password at least 10 characters).
5. Open Documents → Upload documents. The included `research/example-policy.txt` is a synthetic fixture. Wait until the document is Ready.
6. Open Workspace → Sources → select the ready document → ask “What is the minimum attendance?” → inspect source citations. This default mode performs real lexical evidence retrieval, not LLM answer generation. It never invents a verified answer.

The initial pip install needs internet access or an offline wheel repository. No Node.js or npm installation is needed for the original Python-served website. The separate React development preview requires Node.js and npm. The server serves its HTML/CSS/JavaScript and API on the same origin. Swagger is available at http://127.0.0.1:8000/docs in development (the app's restrictive CSP may block CDN-based Swagger UI; the raw OpenAPI schema remains at `/openapi.json`).

## Two runtime profiles

| Profile | Storage | Retrieval and generation | Validation status |
| --- | --- | --- | --- |
| Default `extractive` | SQLite | Real lexical retrieval; exact stored passages; no LLM | Backend integration tested |
| Optional `ai` | PostgreSQL/pgvector (or SQLite for small local experiments) | BGE embeddings, vector retrieval, lexical fusion, MiniLM reranking, local Ollama generation, structured claim verifier, bounded recovery, A–D pilot | Source implemented; dependencies, models and PostgreSQL runtime not exercised in build environment |

The default mode needs no GPU or model downloads. It is deliberately labeled **Evidence search**. Install and configure the optional AI profile to enable generated answers, verification, and A–D evaluation. Never treat verifier support as independent factual truth.

## Optional Docker local mode

With Docker Engine / Desktop and Compose installed:

```bash
docker compose up --build -d
docker compose ps
```

Open http://localhost:8000/ (use `localhost` for the Compose origin). Stop with `docker compose down` (do not add `-v` unless you intend to erase data). Docker was not available to run these commands in the build environment.

## Optional full AI profile: PostgreSQL + pgvector + Ollama

This setup is provided as code and configuration, **not verified as operational**. Model weights are not included. Allow sufficient disk/RAM; an 8B quantized model still needs additional memory beyond its downloaded size. Review licenses, model revisions, hardware and current dependency availability first. AI profile uses its own storage volumes; it does not migrate the default SQLite database automatically.

1. Install Docker Compose, then copy `.env.example` to `.env`.
2. Generate two different random hex passwords (use `python -c "import secrets; print(secrets.token_hex(24))"` twice) and assign `POSTGRES_PASSWORD` and `APP_DB_PASSWORD`. Keep them secret; using hex avoids URL-encoding ambiguity in the included Compose file.
3. Set `EMBEDDING_REVISION` and `RERANKER_REVISION` to reviewed full Hugging Face commit hashes. Verify the model licenses and selected Ollama tag. The default embedding is `BAAI/bge-small-en-v1.5` (384 dimensions), reranker `cross-encoder/ms-marco-MiniLM-L-6-v2`, generator `llama3.1:8b`. The generator tag itself is not an immutable digest; record the installed model digest before research use.
4. Build and explicitly download assets:

```bash
docker compose -f compose.ai.yaml build app
docker compose -f compose.ai.yaml up -d postgres ollama
docker compose -f compose.ai.yaml exec ollama ollama pull llama3.1:8b
docker compose -f compose.ai.yaml run --rm app python infra/download_models.py
docker compose -f compose.ai.yaml up -d app
docker compose -f compose.ai.yaml ps
```

5. Open http://localhost:8000/. Register and upload documents again. If using an existing database in AI mode, reindex extractive documents before querying. If model revisions change, rebuild the index. The default container is CPU-oriented; GPU passthrough needs host-specific configuration. Database and Ollama are not exposed to host/public ports in the AI Compose file.

Local non-Docker AI mode is also possible: install `requirements-ai.txt`, configure `RAG_MODE=ai`, `EMBEDDING_REVISION`, `RERANKER_REVISION`, `OLLAMA_BASE_URL`, and the model environment variables; run `infra/download_models.py`, start Ollama, then run `start.py`. SQLite is suitable only for small local trials. Environment variables must be exported in your shell; `start.py` does not automatically load `.env`.

## Included functionality

- Responsive dark/light/system UI; landing, login/register, workspace, document library, evidence explorer, comparison, evaluation, history and settings.
- Actual FastAPI authentication with Argon2id, hashed opaque sessions, CSRF token and account-scoped API access.
- Protected local file storage; PDF/DOCX/TXT extraction; source locator preservation; durable job records; worker; status stream with polling fallback; retry/reindex and deletion.
- Real evidence retrieval and saved conversations in default mode. Optional AI source includes exact vector retrieval, RRF hybrid fusion, cross-encoder ranking, rule-based query classification, bounded adaptive attempts, structured claims and citation resolution.
- Optional pilot A/B/C/D evaluation with document-level retrieval recall, latency, failures, abstention precision/recall, sample counts and JSON export. Provide actual labeled questions and reference document IDs; no fake research results.

## Source layout

```text
AdaptiveRAG/
  frontend/       HTML, CSS, JavaScript, logo
  backend/        FastAPI routes, schema, retrieval, models and worker
  tests/          local integration and algorithm tests
  research/       synthetic sample documents
  infra/          database bootstrap and model download helper
  Dockerfile      local / optional AI build
  compose.yaml    local profile
  compose.ai.yaml optional PostgreSQL and Ollama profile
  requirements*.txt
  start.py
  README.md
  VALIDATION.md
```

## Testing

```bash
python -m pip install pytest
python -m pytest -q tests/test_app.py
node --check frontend/app.js   # optional; requires Node
python -m compileall -q backend
```

Tests force an isolated temporary SQLite directory and never read your application data. See `VALIDATION.md` for actual build-session results and remaining gaps.

## Data, safety and deployment

Default data is under `data/` and excluded from version control. Do not publish that directory, `.env`, model cache or test credentials. The local startup binds to loopback only. Public hosting requires independently verified TLS/reverse proxy, strict request size limits, hardened parser isolation, rate-limit storage, migration/rollback strategy, consistent encrypted backups/restore, privacy and license review, monitoring, and full security testing. Do not expose this starter directly to the internet. The code supports Secure cookies when `APP_ENV=production`; that switch alone does not make it production-ready.

The reference schema is created at startup for a new installation; it is not the previously planned full 19-table Alembic schema. Each account acts as a single private workspace. This source uses dependency-free browser JS/CSS rather than the earlier React/TypeScript/Vite/Tailwind plan, because the package registry was unavailable in the build environment. The default local profile deliberately uses SQLite instead of requiring PostgreSQL. The optional PostgreSQL profile uses pgvector.

## Remaining scope before claiming the original six-phase production specification is complete

Actual browser E2E and accessibility/visual validation, optional AI/pgvector runtime and GPU profiling, immutable model and document version manifests, calibrated retrieval gates, trained ML classifier, robust conversation-aware rewriting, exact generator tokenizer budgeting, durable event replay/idempotency, parser subprocess sandboxing, migrations, backup/restore, full evaluation (human-reviewed source-level labels, held-out split, Ragas/custom full metrics, paired statistics), and production hosting/CI/CD. URL imports, OCR, multimodal and knowledge graphs are not implemented. No public domain or cloud service has been provisioned. No actual thesis results or performance promises are included.


## Phase 2 React preview

Start the default backend first at `http://127.0.0.1:8000` with the default development origin settings (leave `APP_ORIGIN` unset or use `http://127.0.0.1:8000`). In a second terminal:

```bash
cd frontend-next
npm install
npm run dev
```

Open `http://127.0.0.1:5173/` (not a different hostname). The Vite proxy translates only the exact local preview origins for the existing backend origin check. This is development-only configuration, not a public deployment proxy. Routes include `/#/login`, `/#/register`, `/#/foundation`, `/#/workspace`, and `/#/history`. Existing private feature workflows are still in the Python-served interface. Run `npm run typecheck`, `npm run test`, and `npm run build` after dependency installation. Optional browser checks: `npx playwright install chromium`, then `npm run test:e2e`.

For the default website browser test, install the optional Playwright Python package and browser, run the backend on port 8000, then `python tests/browser_public.py` against an isolated development database. The script creates a test account.


## Phase 3 core application

The default website now includes improved document type/sort filters, history search, grouped evidence and active-job guards. The React preview contains all seven application screens under the private workspace routes, using the existing APIs. It is not yet a verified production build. Run the default website first; for React install dependencies in `frontend-next` and start its development server. AI mode and benchmark execution remain separately configured and unverified.

## Phase 4 database and indexing upgrade

Back up the existing data directory and stop old processes before startup. `python -m backend.migrations` applies additive schema revision 2; it also runs on startup. Existing data is not overwritten. Local SQLite remains the default. For PostgreSQL without model downloads, follow [Phase 4 setup](docs/PHASE_04_BACKEND_DATABASE.md) and run `docker compose -f compose.postgres.yaml up -d --build` after configuring secrets. The optional profile uses a dedicated database and does not automatically migrate SQLite records into PostgreSQL. The actual database and embedding smoke test commands are documented there. PostgreSQL/Docker/real-model execution and full React build remain unverified.


## Phase 5 — AI intelligence upgrade

The default website remains usable with no language model. The optional AI mode now has hardened structured output and citation checks, bounded recovery, explicit configurable experimental relevance gate, per-attempt trace timings, version-scoped retrieval, durable chat replay keys and checkpointed A/B/C/D pilot runs. Follow [Phase 5 setup](docs/PHASE_05_AI_INTELLIGENCE.md) to configure pinned model revisions and execute `python -m backend.ai_smoke` on your own machine. Do not interpret model-double tests as real inference or pilot metrics as thesis results. See `research/pilot_questions.template.json` for a clearly synthetic, replaceable example.


## Phase 6 — final cumulative release

Security and performance hardening, schema revision 3, local backup/restore, final UI refinement and deployment/CI templates are included. See [final release guide](docs/PHASE_06_FINAL_RELEASE.md) for exact commands, security boundaries, backup and launch notes. Earlier phase sections are historical; their version numbers and remaining-scope descriptions reflect those releases.

## Cloudflare publishing edition

For the full website on a public HTTPS domain, start with [CLOUDFLARE-DEPLOY.md](CLOUDFLARE-DEPLOY.md). The included Tunnel Compose profiles preserve the existing Python backend and same-origin sessions. Do not upload the entire source archive to static Pages hosting. See [CLOUDFLARE-VALIDATION.md](CLOUDFLARE-VALIDATION.md) for actual checks and pending runtime tests.
