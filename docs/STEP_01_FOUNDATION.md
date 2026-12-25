# Step 01 — Project Foundation

Release: 1.0.1 (incremental update to the existing local MVP).

## Implemented

- Existing runnable website, API, worker, local retrieval and optional AI source preserved.
- Centralized validated runtime configuration in `backend/config.py`, consumed by storage, API and AI adapter.
- Cross-platform launcher: `python start.py`, `--check`, `--port`, `--data-dir`. Local loopback only; preflight never initializes storage or downloads models.
- Windows and POSIX setup scripts, development requirements and expanded Git exclusions.
- Foundation regression tests for invalid config, production origin, preflight side effects and launcher validation.

## Step boundaries

No redesign, stack migration, new AI model or public deployment performed. The current source retains the existing dependency-free browser frontend and SQLite local profile. Optional AI/PostgreSQL/Docker remain unverified. The original combined Markdown specification was located but its raw file could not be exported into this workspace; do not treat this incremental package as containing the full original 29-file specification. Keep the earlier documentation pack alongside this project.

## Next step

Use this ZIP as the base for the next requested implementation step. Preserve functionality and test results; make small changes and provide an updated ZIP after each step.
