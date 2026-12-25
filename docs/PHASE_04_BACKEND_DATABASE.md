# Phase 4 — Backend & Database Development (v1.4.0)

This cumulative release extends Phase 3. Both the Python-served frontend and React migration frontend remain present. The default remains local SQLite/extractive evidence search, not generative AI. PostgreSQL and AI execution are explicit optional profiles.

## Steps 16–20

- **16 Backend:** Existing FastAPI REST endpoints remain compatible. Added request correlation/version headers, safe database-outage errors, upload-body cap, isolated parser module, and versioned schema migration command.
- **17 Database:** SQLAlchemy-backed additive revision 2 (SQLite and PostgreSQL dialect implementations). Adds `workspaces`, `document_versions`, `job_events`, `schema_revisions`, `documents.current_version_id`, `document_chunks.version_id`, and version/replay indexes. Old ready documents and chunks migrate in place without replacing their IDs. PostgreSQL uses pgvector(384) and the existing GIN text index. Explicit local PostgreSQL Docker profile includes database, migration job, API, and separate worker. No Alembic migration history or full planned 19-table normalized schema is implemented yet; the earlier owner-scoped schema is retained to protect existing API/data compatibility. The runtime role is non-superuser but schema-owning, not fully separated from the migration role.
- **18 Auth:** Existing Argon2id, hashed opaque sessions, CSRF and origin checks retained; personal workspace created transactionally; dummy password verification on missing accounts and rehash on successful login. Session expiry and cross-owner version/preview authorization tested. Distributed rate limits, full database-level tenant constraints/RLS and production security audit remain future work.
- **19 Ingestion:** Streaming file byte limits, MIME/signature checks, UTF-8 validation, DOCX structural/expansion/path/macro checks, private file permissions, checksum validation, separate parser subprocess with wall-clock/output bounds and Unix CPU/address-space/file-size limits. Native PDF/DOCX/TXT extraction. No malware scanner or OS network/filesystem sandbox; OCR and URL import remain off. A file with no extractable content fails; extraction coverage for mixed scans is not fully measured. Deletion revokes DB access and creates a durable cleanup job in the same transaction. On a physical unlink failure the job records a failure; operational retry/reconciliation is still required.
- **20 Embedding/indexing:** Retained real Sentence Transformers BGE adapter and tokenizer-aware AI chunking, validates 384-dimensional finite nonzero vectors; only ready/current index is searchable. Reindex writes a new version and preserves old chunks, with a 10-version cap per document. This records index versions of the same original file, not a full replacement/versioned object-storage system. New jobs record the selected current index IDs and refuse publication if scope changed. PostgreSQL vector lookup remains exact. Local extractive mode deliberately uses no fabricated vectors.

## Run local (recommended)

Use `python start.py`; see root README. Back up the old data directory before upgrading. Stop all existing API/worker processes before migration. Migration is additive and runs on startup; it can also be invoked explicitly with `python -m backend.migrations` using the same environment variables and data directory. Never run `docker compose down -v` on data you want to keep.

## Optional PostgreSQL mode (no AI model required)

Docker Compose required. Copy `.env.example` to `.env` and fill in unique random hex `POSTGRES_PASSWORD` and `APP_DB_PASSWORD` values (hex avoids URL encoding issues in the example DSN). Use a new dedicated volume for first run; the bootstrap script only runs on initial database creation. The bootstrap account enables pgvector and creates a non-superuser role. Do not expose database ports. This configuration is for local evaluation, not public production.

```sh
docker compose -f compose.postgres.yaml up -d --build
docker compose -f compose.postgres.yaml ps
docker compose -f compose.postgres.yaml logs migrate app worker
```

Browse http://127.0.0.1:8000/. PostgreSQL is a separate database; this does not copy data automatically from SQLite. Stop previous local server or Compose profile to avoid port conflicts. Existing PostgreSQL instances need a reviewed backup and privileged pgvector bootstrap first.

To exercise the **disposable** PostgreSQL profile (never a production database):

```sh
docker compose -f compose.postgres.yaml exec -e ALLOW_POSTGRES_SMOKE=1 app python -m backend.postgres_smoke
```

This uses the separate running worker, checks pgvector operators, synthetic registration, ingestion, version metadata and SSE, then removes synthetic records. It has not been executed in the current environment. If running the smoke test outside Docker with no separate worker, set `RUN_WORKER=1`.

## Optional real embeddings

Follow existing `infra/download_models.py` and AI setup instructions in the README; explicitly pin model revisions, install `requirements-ai.txt`, provision approved local assets, then use `RAG_MODE=ai` with approved model configuration. `python -m backend.embedding_smoke` validates real document/query vector outputs without downloading assets. For a full ingestion test upload a permitted test document in AI mode and verify indexing reaches `ready`. No BGE weights, model runtime, PostgreSQL driver wheels or credentials are bundled. Reindex documents after changing incompatible embedding revisions. Phase 5 will address remaining RAG integration and evaluation gates.

## API additions

`GET /api/v1/documents/{id}/versions` and `GET /api/v1/documents/{id}/versions/{version_id}/content` are owner-authorized. Existing document metadata now has `current_version_id`; source objects include `version_id`. Old endpoints and list shapes remain compatible. Delete returns `cleanup_job_id` in addition to `ok`. Job SSE now persists numbered events on database inserts/updates, honors `Last-Event-ID`, and retains the existing default `message` event shape for clients. Legacy terminal jobs without history return a current snapshot. This is not yet the full named-event canonical specification. No external deployment was performed.

## Testing

See `VALIDATION.md`. SQLite integration and dependency-free frontend tests were executed; PostgreSQL, Docker, real embeddings and browser/React builds were not executed here.
