# Phase 3 — Core application frontend (v1.3.0)

Cumulative update from Phase 2. All 92 previous archive paths retained. The default FastAPI-served website remains runnable without Node. `frontend-next` is the React migration source and requires npm installation/build on the target machine.

| Step | Implementation |
| --- | --- |
| 09 workspace | Navigation to all private core routes, responsive content and evidence panels, server session gate, explicit runtime mode. |
| 10 chat | Ready source selection, validated composer, starter questions, job submission/cancel/status polling, stored conversation restoration, safe text rendering, citation controls. Native frontend retains its SSE client with polling fallback. |
| 11 documents | File picker/drop, per-file validation, real multipart API, library search/status/sort, reindex/delete, extracted passage search, original download. Native adds type filtering. |
| 12 evidence | Real message evidence, claim status, source titles and locators, excerpts, retrieval trace, authorized document links. |
| 13 comparison | Two to five sources, actual comparison API, grouped source excerpts; no invented judgments. |
| 14 evaluation | Labeled JSON submission, configured AI-mode gate, real job status, run history, document recall/latency/failure/abstention table, bars and JSON export. Missing values remain N/A. |
| 15 history and settings | Real saved conversations search/open/delete, current profile, theme preference, read-only model config and privacy information. |

API paths match the existing implementation, not unimplemented future API specifications. CSRF is fetched from the current session and account ID checked before mutations. Private query keys include account ID. No model output is executed as HTML. The backend remains authoritative for access and validation.

## Run

From project root, use `python -m pip install -r requirements.txt` then `python start.py`. Open http://127.0.0.1:8000. For React, leave backend running and execute `cd frontend-next`, `npm install`, `npm run dev`, then open http://127.0.0.1:5173. Run `npm run typecheck`, `npm run lint`, `npm run test`, `npm run build` after installation. No lockfile was generated because registry DNS failed.

## Scope and remaining work

React syntax and dependency-free helpers checked; full React rendering/build and browser E2E not verified. Existing database, model and worker implementation is unchanged apart from version metadata. React uses job status polling rather than durable SSE replay; native SSE is a current snapshot stream. Original downloads and extracted passage previews work through backend endpoints; dedicated inline PDF viewer/highlighting, true cursor pagination and rename/edit account APIs are not implemented. Comparison groups passages, not a guarantee of conflict detection. AI evaluation and actual generative verification require the optional local model configuration and subsequent Phase 4–5 work. No research benchmark results, production certification or public deployment claimed. Optional features remain unavailable when backend support is missing.
