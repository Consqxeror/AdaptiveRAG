# Phase 6 — final cumulative local release (v1.6.0)

This is the final cumulative source-code delivery for the six implementation phases. It is a **local research MVP release candidate**, not an externally deployed, production-certified system. All prior source files remain in the package. The canonical runnable UI is `frontend/` served by FastAPI. `frontend-next/` is a separate React/Vite/TypeScript migration preview. The default mode performs evidence search, not LLM-generated answers. Optional AI and PostgreSQL profiles are included as code and configuration; they have not been run in this environment.

## What changed

- Security: limit upload bodies and non-upload mutation bodies (2 MiB) before decoding; sanitize request-validation errors so passwords and private questions are not echoed; enforce exact production Host and Origin; consistent security/no-store headers; return Retry-After for rate limits without wholesale clearing active counters; redact stored job events for deleted conversations. Existing Argon2id, CSRF and owner scoping retained. Rate limits are still process-local; hosted use needs shared durable enforcement. No OS-level sandbox or malware scanner claimed.
- Performance: additive schema revision 3 creates indexes for owner/date list queries, session expiry and owner/kind job lookup; lexical scoring evaluated once per passage; idle SSE waits use asyncio with database reads in threadpool. No ANN or model changes, no claim of an AI latency improvement.
- UI: focus/cursor and chat scroll preservation during re-renders, avoid redundant list re-renders, dialog accessible name, mobile target sizes, text wrapping, reduced motion, contrast/focus refinements. Both source frontends retain existing design. Rendered accessibility and visual inspection are blocked here.
- Release: cross-platform launch and check scripts, optional security scan commands, offline SQLite backup/restore utility, CI template, standalone TLS staging Compose candidate, operational instructions, measured local smoke report. No hosting credentials, model weights, data, installed dependencies, or private documents are bundled.

## Start locally

Windows: double-click `START-WINDOWS.cmd` (requires Python on PATH; first run downloads Python dependencies), or run `scripts/setup.ps1`, then `.venv\Scripts\python.exe start.py` in PowerShell. macOS/Linux: `sh START-MAC-LINUX.sh`. Open http://127.0.0.1:8000 after startup. Keep terminal open; Ctrl+C stops it. If a previous data directory exists, stop every application/worker first and back up before upgrading. The local default is intentionally loopback-only.

Optional React preview: start backend, then `cd frontend-next`, `npm install`, `npm run dev`, open http://127.0.0.1:5173. Run build/typecheck/lint/test locally before changing the default frontend. Registry unavailable here; no lockfile or verified dependency-aware build. Optional AI setup: see Phase 5 documentation and `python -m backend.ai_smoke`. Optional PostgreSQL: see Phase 4 docs. Reindex when the embedding revision changes. Do not treat evidence-search mode as LLM inference.

## Validation commands

`python -m pip install -r requirements-dev.txt` then `python -m pytest -q tests`; for all local code checks run `sh scripts/release-check.sh` (or Windows `scripts/release-check.ps1`). Requires Node 22 for native TypeScript tests. Run `python scripts/smoke-release.py --browser` for a disposable SQLite HTTP workflow, performance probe, restore and optional landing browser test. Install Playwright and Chromium first for browser checks. Existing `tests/browser_public.py` and `tests/browser_smoke.py` provide fuller browser journeys against a disposable running server. Never point them at a live user database. For optional audit tooling install `requirements-security.txt` and run `sh scripts/security-check.sh`; use a reviewed dependency lock and run scans in an authorized staging environment. CI workflow is a template, not executed here; pin action SHAs and resolved dependencies before hosted use.

## Offline backup/restore — local SQLite only

Stop ALL application and worker processes. Put backups on an encrypted, access-controlled disk; the utility does **not** encrypt them. Use default SQLite database name `adaptive.db` under the data directory. No PostgreSQL support in this utility. The database snapshot uses SQLite backup API and validates FK/integrity plus original-file checksums. Sessions are removed in the snapshot; original credentials are not exported as plaintext. Restore refuses an existing destination and verifies manifest and file digests; checksums detect accidental corruption, not deliberate tampering by someone who controls both data and manifest.

```bash
python -m backend.backup backup data /path/to/secure-volume/adaptive-2026-12-10 --offline-confirmed
python -m backend.backup restore /path/to/secure-volume/adaptive-2026-12-10 /path/to/isolated-restore --offline-confirmed
python start.py --data-dir /path/to/isolated-restore --port 8080
```

The restore is for an isolated environment only. Before returning restored content to users, manually review and reapply deletions made after snapshot, revoke sessions, reconcile active/queued jobs, validate workspace ownership and test source integrity. A durable deletion ledger across backups is not implemented. Never restore on top of a live data directory. PostgreSQL requires a separately tested consistent database + protected-files backup procedure. Set owner-approved retention and encryption.

## TLS staging candidate (not public launch)

`compose.production.yaml` is standalone, **not an override**. It runs extractive SQLite with Secure cookies, exact HTTPS origin checks, private app port, and Nginx TLS on loopback `127.0.0.1:8443`. Supply owner-approved TLS certificate directory containing `fullchain.pem` and `privkey.pem`, with secure permissions. Example (change the host to match your certificate): `APP_ORIGIN=https://localhost:8443`, `TLS_CERT_DIR=/absolute/path/to/certs`. Validate both via `docker compose -f compose.production.yaml config --quiet` then `docker compose -f compose.production.yaml up -d --build` on an authorized test machine. Docker/Nginx integrated startup, certificates, proxy routing and health behavior remain unverified here. Do not combine this file with the loopback development Compose profile. Do not change bind address to public until release gates pass. Review image digests, trusted proxy/network policy, distributed quotas, rate limiting, storage encryption, parser sandboxing, monitoring, backups and incident response. No public domain or server was provisioned.

## Operational runbook

- Outage: use `/api/v1/health/live` and `/api/v1/health/ready`; readiness checks database only, not AI assets or worker health. Confirm worker and model separately. Use request ID for log correlation. Do not expose diagnostic internals publicly.
- Worker crash: existing lease recovery handles stale jobs after its configured window. Inspect job state before retry; don't issue duplicate jobs. Delete cleanup must not be cancelled.
- Disk full: stop uploads, protect existing files, expand storage, restore tested backups only if needed. Check remaining space before indexing.
- Security incident: restrict traffic, revoke sessions, isolate services, preserve authorized redacted logs, patch and retest. Do not publish private content. Review retention.
- Upgrade/rollback: stop writes, create verified offline snapshot, keep previous source ZIP, apply additive migration in staging, run smoke test. Roll back to a compatible version or isolated reviewed restore; no destructive downgrade. Restored data may include later-deleted content until reconciled.

## Release gates

| Area | Status in this environment |
|---|---|
| Local SQLite startup, auth, scoped document indexing, evidence search, saved chat, deletion, restore | Tested |
| AI verification/recovery and research metric code | Controlled test doubles only; not model accuracy |
| PostgreSQL + pgvector, Ollama/BGE/MiniLM | Runtime not available; unverified |
| React install/build, UI browser E2E, accessibility and Lighthouse | Registry and Chromium restrictions; unverified |
| Security scanning, full adversarial review, distributed resource limits, parser sandbox | Pending |
| Full research held-out benchmark, human annotation and calibrated classifier | Pending |
| Docker/CI/TLS staging and public deployment | Templates only, unverified |

Do not claim all AC-01–AC-14 gates passed. Local tests provide partial evidence for access isolation, ingestion, deletion, citations, policy recovery, abstention, SSE and comparison. URL import/OCR are disabled/not implemented. Actual held-out metrics, browser accessibility, target hardware profiling and public release checks are not complete. See VALIDATION.md and RELEASE_SMOKE_RESULTS.json. Negative/inconclusive research results are valid; no thesis findings are invented.
