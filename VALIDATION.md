# Final release validation — v1.6.0

Executed on Python 3.13.5 and Node 22.16.0 in the current environment:

- `python -m pytest -q tests --disable-warnings`: **60 passed in 31.43 seconds** (51 prior tests + 9 release tests; existing migration test updated for schema revision 3).
- `node --experimental-strip-types --test frontend-next/tests/*native.test.mjs tests/*native.test.cjs`: **32 passed** (22 TypeScript + 10 JavaScript logic tests). Combined executed test count: **92**. Model-dependent tests use test doubles.
- `python start.py --check`, Python compilation, JavaScript syntax, shell syntax, YAML parsing (four Compose files + CI), and TypeScript transpilation diagnostics (42 files, zero errors) passed. Transpilation is not full React build or dependency-aware typechecking.
- All ten pinned base Python direct dependency versions match the installed versions. `pip check` on the shared environment reported unrelated moviepy/Pillow conflict; no claim of a clean global environment or vulnerability scan.
- Real disposable loopback Uvicorn HTTP smoke: root and six assets returned 200, registration, upload/indexing, actual source passage retrieval and conversation persistence passed. Offline backup and fresh isolated restore passed: login, original file bytes and saved citation remained intact. Measured sample: 40 sequential warm readiness calls, p50 1.27 ms / p95 2.73 ms; one tiny TXT indexing job 1308.31 ms; one extractive query 437.9 ms. These are local sample timings, not AI latency, load results or a production SLA. See `docs/RELEASE_SMOKE_RESULTS.json`.
- Chromium launch attempted; navigation failed with `net::ERR_BLOCKED_BY_ADMINISTRATOR`. No actual browser screenshot, rendered visual check, accessibility audit or Lighthouse score claimed.
- npm registry ping failed with `EAI_AGAIN`. React install, full typecheck/build/lint and E2E not executed. Docker, Ollama, pgvector/psycopg and real embedding/reranker assets unavailable. Bandit, pip-audit, Trivy, Gitleaks unavailable; scanning commands are provided but not executed. CI and TLS staging configuration not deployed. Windows launch scripts not run on Windows.
- Full planned 19-table/Alembic architecture, calibrated ML classifier, human-audited held-out benchmark, distributed limits, OS parser sandbox, full production audit and public hosting remain incomplete. Restore utility is SQLite-only, offline, not encrypted by itself, and does not implement a cross-backup deletion ledger.

**Release decision: local research MVP candidate; public production launch and scientific research release are not verified.** The final cumulative archive includes previous phase source and instructions, not external dependencies, models, credentials or private data.

---

## Historical validation records

# Phase 4 validation — v1.4.0

Executed in the provided environment (Python 3.13.5, Node 22.16.0):

- `python -m pytest -q tests --disable-warnings`: **35 passed** (27 regression + 8 new Phase 4 tests).
- `node --experimental-strip-types --test frontend-next/tests/*native.test.mjs tests/*native.test.cjs`: **30 passed** (22 native TypeScript and 8 JavaScript logic tests).
- `python -m compileall -q backend`: passed.
- `node --check frontend/app.js`: passed.
- All three Compose YAML files parsed with PyYAML; this is syntax/structure checking, not Docker Compose runtime verification.
- Migration exercised on a legacy SQLite fixture, twice; original IDs/text preserved.
- Real local SQLite API workflows tested: workspace/session isolation, MIME/signature/encoding rejection, version creation and current-only retrieval, SSE replay, deletion and checksum rejection.
- Embedding contract tested with a test double: 384 finite nonzero values; rejects wrong dimensions, zero vectors and NaN. No actual AI inference in those tests.

**Blocked/not executed:** Docker, PostgreSQL, pgvector driver/runtime and model assets were unavailable. PostgreSQL SQL/trigger behavior is not independently validated on PostgreSQL. Full React dependencies/build and browser visual validation were not run in this phase. Full planned schema normalization, Alembic, OS parser sandbox, malware scanning, production audit, and research evaluation remain pending. See `docs/PHASE_04_BACKEND_DATABASE.md`.

## Earlier phase validation history

# Build-session validation

## Executed successfully

- Python compilation: `python -m compileall -q backend`.
- JavaScript syntax: `node --check frontend/app.js` (Node 22.16.0).
- `python -m pytest -q tests/test_app.py`: **3 passed**, reference run 4.19 seconds.
- API integration covers registration, login/logout, CSRF, protected endpoints, unsupported-file rejection, TXT/PDF/DOCX upload and actual extraction/indexing, scoped lexical retrieval, source locator fidelity, insufficient-evidence response, SSE terminal snapshot, comparison evidence across two documents, conversation retrieval, two-account isolation, and document deletion/redaction.
- Real FastAPI process startup and HTTP liveness check succeeded (SQLite extractive profile).

## Not verified / blockers

- Chromium navigation was blocked by the execution environment (`ERR_BLOCKED_BY_ADMINISTRATOR`), including an isolated routed navigation. Browser E2E, rendered visual checks, mobile layout, accessibility, and interaction tests remain unverified. JavaScript syntax check is not a browser test.
- Docker, PostgreSQL/pgvector dependencies, Ollama, embedding weights and reranker weights were unavailable. Package registry network DNS was unavailable. The optional AI profile was not executed. Its correctness, latency, model compatibility and security need local testing.
- No dependency vulnerability scan, load test, penetration test, migration test, backup/restore test, public deployment or full research benchmark was performed. No research metrics are claimed.
- Exact base Python package versions are recorded in requirements.txt; AI dependency ranges and Docker images still require compatibility testing and immutable pinning.

## Scope deviations

The user has the prior architecture documents. This package is a new, runnable local MVP based on those specifications, not an edit of an existing source repository. It uses dependency-free HTML/CSS/JS rather than the previously planned React/Vite/TypeScript/Tailwind, and SQLite by default; an optional PostgreSQL+pgvector/Ollama profile is included. Model weights, private files, databases, passwords and installed dependencies are intentionally excluded. Read the README for remaining release gates.

## Step 01 incremental validation (v1.0.1)

- `python start.py --check`: passed; no missing dependencies or assets in this environment.
- `python -m compileall -q backend start.py`: passed.
- `node --check frontend/app.js`: passed.
- `python -m pytest -q tests/test_foundation.py tests/test_app.py`: **17 passed in 6.38 seconds** (14 foundation tests, 3 existing regression tests).
- Started a real loopback Uvicorn process with a temporary isolated data directory and ephemeral port. `/api/v1/health/ready` returned HTTP 200 and connected SQLite; `/`, CSS, JS, logo and liveness returned HTTP 200.
- This does not validate browser rendering, Windows setup execution, Docker, optional AI models, PostgreSQL, or public production security. Previous limitations remain in effect.

## Step 02 incremental validation (v1.0.2)

- Node 22.16.0, npm 10.9.2, globally installed TypeScript 5.8.3, Python 3.13.5.
- `python -m pytest -q tests/test_foundation.py tests/test_app.py tests/test_step02.py`: **20 passed in 5.89s**.
- `node --experimental-strip-types --test tests/health-native.test.mjs` (from frontend-next): **4 passed**. Fetch tests use controlled test doubles, not a live network.
- `tsc --noEmit --strict --target es2022 --lib ES2022,DOM src/lib/health.ts`: passed for the dependency-free adapter only.
- TypeScript compiler transpileModule syntax diagnostics: **14 TS/TSX files, 0 errors**. This is not a complete dependency-aware typecheck or build.
- Python compilation, legacy JS syntax, ESLint config syntax, native test syntax, POSIX setup script syntax and launcher preflight passed.
- Real loopback FastAPI process started with temporary SQLite data directory; readiness returned connected/extractive/sqlite and five website/asset/liveness HTTP checks returned 200.
- `npm view react@19.1.0 version --fetch-retries=0 --fetch-timeout=4000`: failed with EAI_AGAIN (registry DNS). `npm install --offline --ignore-scripts --no-audit --no-fund --fetch-retries=0`: failed with ENOTCACHED for @eslint/js. No node_modules or lockfile generated. Dependency resolution, React build, lint, Vitest/Playwright execution, and new UI rendering remain blocked.
- Original static assets remain byte-for-byte unchanged. Existing Docker, PostgreSQL, AI and research release limitations remain.

## Phase 1 cumulative validation — v1.1.0

Executed in this environment:
- `python -m pytest -q`: 23 passed, including prior backend regression tests and new architecture/configuration checks.
- `npm run test:native`: 10 passed (Node 22 dependency-free TS tests; no React dependencies needed).
- `tsc --noEmit --strict --target ES2022 --module ESNext --moduleResolution bundler --lib ES2022,DOM src/lib/api/client.ts src/types/domain.ts src/app/theme.ts src/lib/health.ts`: passed.
- TypeScript transpilation syntax checks: 23 TS/TSX source files passed. This is NOT full React type checking or a Vite build.
- Python compilation and legacy JavaScript syntax checks passed.
- Real local server started with a disposable database; readiness returned SQLite connected in extractive mode; `/`, `/assets/style.css`, `/assets/foundation.css`, `/assets/app.js`, `/assets/logo.svg` returned HTTP 200.
- Registry probe `npm view react version --fetch-retries=0 --fetch-timeout=5000` failed with EAI_AGAIN DNS resolution. Full npm installation, lockfile generation, full React typecheck/build/lint, Vitest, Playwright UI and accessibility testing remain blocked/unexecuted. Browser test source added but not executed.
- No new claim of PostgreSQL, Ollama, scientific benchmark, public deployment, or production security validation.

## Phase 2 cumulative validation — v1.2.0

Executed in the current environment:
- `python -m pytest -q`: **25 passed in 5.95 seconds**. Existing ingestion, retrieval, authentication, deletion and account-isolation tests plus Phase 2 asset and source contract checks.
- `npm run test:native` from frontend-next: **16 passed**. Dependency-free tests cover auth validation, server request contract, CSRF sign-out, error handling and existing adapter contracts. Fetch calls here use controlled test doubles.
- `node --test tests/public-native.test.cjs`: **4 passed**. Actual legacy markup generation and password toggle handler with a minimal test DOM, not browser rendering.
- `node --check frontend/app.js`, Python compilation, launcher preflight: passed.
- Global TypeScript compiler transpileModule diagnostics: **33 TS/TSX files, zero syntax errors**; strict typecheck of the six dependency-free API/domain/theme/health/auth modules passed. This is not a full dependency-aware React build.
- Fresh Uvicorn process on a disposable SQLite database: readiness connected; root, CSS (including marketing.css), JS, logo and liveness returned HTTP 200. Real registration, profile retrieval, rejected foreign-origin registration, CSRF sign-out, session revocation and login passed via HTTP client.
- Total automated Python/native Node tests: **45 passed** (25 + 16 + 4).

Blocked or unexecuted:
- `npm ping --fetch-retries=0 --fetch-timeout=5000` returned EAI_AGAIN (registry DNS failure). npm install, lockfile resolution, React runtime rendering, full typecheck/build/lint, Vitest and React Playwright remain unverified.
- System Chromium via Playwright returned `net::ERR_BLOCKED_BY_ADMINISTRATOR` on localhost navigation. Actual rendered desktop/mobile layout, visual screenshots, keyboard and accessibility audit, and browser auth flow not verified. Browser test source is included for local execution.
- PostgreSQL, optional local AI models, Docker, benchmark evaluation, and public deployment not run. No production readiness claim.


## Phase 3 incremental validation (v1.3.0)

- `python -m pytest -q`: **27 passed in 7.74s**. Includes real two-document comparison evidence, stored conversation retrieval/deletion, runtime mode and unavailable evaluation checks.
- `npm run test:native` (frontend-next): **22 passed**, dependency-free TypeScript tests. New tests cover source scopes, file limits, evaluation labels, metric null semantics and response validation.
- `node --test tests/*-native.test.cjs`: **8 passed**, HTML generation and selected interaction guards; not browser tests.
- Total executed tests: **57 passed** (27 Python + 22 TS + 8 JS).
- Global TypeScript transpile syntax check: 39 TS/TSX files under src/tests, zero error diagnostics. Standalone strict type check of workspace API/contract and existing read client passed. Not a full React typecheck.
- Real loopback startup on temporary SQLite store: readiness returned connected/extractive; root, workspace CSS, and app.js HTTP 200.
- `npm view react version`: EAI_AGAIN DNS failure; no npm dependency installation, full typecheck, build, or React runtime verification.
- Chromium launched, but localhost navigation failed with ERR_BLOCKED_BY_ADMINISTRATOR. Visual, responsive and accessibility browser checks remain unverified.
- No local LLM, pgvector, full benchmark, public deployment or production security audit performed. See docs/PHASE_03_CORE_APPLICATION.md for scope.

Phase 4 final live startup: HTTP readiness returned connected, version header v1.4.0; homepage and two static assets returned HTTP 200.

## Phase 5 — Actual RAG AI Intelligence (v1.5.0)

- `python -m pytest -q`: **51 passed in 29.64 seconds** (35 previous tests + 16 new tests). New coverage: strict draft structure, baseline labeling, support statuses, fabricated IDs, numeric mismatch and inline citation rejection, targeted recovery, shared retry cap, preservation of useful partials, cancellation, failure versus abstention, conflicting evidence visible to the judge, SQLite scope/version filters with fixture vectors, optional relevance gate, document-level metrics, missing labels, request deduplication and evaluation worker checkpointing. The shared registration rate window was reset only in the test fixture after an initial run hit the unchanged production limiter.
- `npm run test:native` from frontend-next: **22 passed** (dependency-free TypeScript tests).
- `node --test tests/*-native.test.cjs`: **10 passed**, including retry-key reuse and null metric display. These are logic/markup tests, not a rendered browser.
- Total executed automated Python/native Node tests: **83 passed** (51 + 22 + 10).
- Global TypeScript transpile check: 39 TS/TSX files, zero syntax errors. Standalone strict TypeScript typecheck of API client and workspace contracts passed. Python bytecode compilation and legacy JavaScript syntax check passed.
- Real local server smoke: fresh isolated SQLite data directory, version 1.5.0, HTTP 200 for landing, application JS, workspace CSS, liveness and readiness. Prior authentication, ingestion and evidence-only retrieval regression tests passed.
- Real AI smoke command `RAG_MODE=ai python -m backend.ai_smoke` stopped at the configuration gate (approved revisions missing). Ollama, Sentence Transformers model assets, PostgreSQL drivers/pgvector and Docker are unavailable in this environment. **No actual LLM/embedding/reranker inference or live PostgreSQL test was performed.** Tests with fixed vectors and model doubles are explicitly test-only. No benchmark measurements were generated for release.
- `npm ping --fetch-retries=0 --fetch-timeout=5000`: failed with EAI_AGAIN (registry DNS). Full React dependency installation, build, lint and browser E2E/visual checks remain blocked/unverified. Previous Chromium restriction was not retested in this phase.
- Remaining gaps: trained/calibrated ML classifier, approved corpus and held-out research benchmark, source-level/human faithfulness and correctness evaluation, precise model-token context budgets, live inference timeouts/cancellation and model license/hardware validation, full PostgreSQL schema and runtime, actual security and load audit, and public deployment. See `docs/PHASE_05_AI_INTELLIGENCE.md`.
