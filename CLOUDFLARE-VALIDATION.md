# Cloudflare deployment edition — actual validation

Base: AdaptiveRAG-Final-v1.6.0.zip. Original files preserved; deployment additions do not replace either frontend.

| Check | Result |
|---|---|
| Python regression suite including three new Cloudflare origin tests | 63 passed (30.63 s) |
| Native frontend logic suite (TypeScript/JavaScript) | 32 passed |
| Python compilation and legacy JS syntax check | Passed |
| Compose YAML parse, service contracts, no published origin ports | Passed (static inspection only) |
| TestClient HTTPS session cookie, strict host/origin, API no-store, exact trusted proxy IP | Passed |
| Shell syntax check and public smoke CLI help | Passed |
| Docker Compose merge, container build and network runtime | Not run; Docker unavailable |
| Actual Cloudflare Tunnel, DNS, HTTPS and public browser | Not run; cloudflared and account/domain/token unavailable |
| PostgreSQL/pgvector, actual Ollama/BGE/reranker | Not run; infrastructure and models unavailable |
| React dependency installation/production build | Not run; existing React source retained |
| Production penetration test, quotas, load testing | Not run; required before unrestricted production traffic |

95 total automated tests passed. HTTPS tests simulate the public origin contract using TestClient; they do not verify the Cloudflare network. No actual public deployment was performed. Default mode is extractive evidence search, not LLM inference. The deployment guide provides separate AI smoke and HTTPS checks for the user's environment. No credentials, database contents or model weights are included. Container tags are not digest-pinned. See original VALIDATION.md for prior release checks.
