# Phase 5 — Actual RAG AI Intelligence (v1.5.0)

This cumulative release retains the Phase 4 website. It extends all six Phase 5 implementation areas. The default local site is a working extractive evidence search application. Full AI mode has executable source and a real-model smoke command, but actual Ollama/BGE/MiniLM inference and PostgreSQL were not available for verification here. Automated model tests use explicit doubles and test-only vectors in isolated databases; no fake model fallback is provided to users.

## 1. Run the existing website

Windows PowerShell, in the extracted project root:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe start.py
```

Open http://127.0.0.1:8000. Register, upload a synthetic test TXT/PDF/DOCX, wait for indexing, select it and ask a question. Evidence-search results are labeled `unverified`; no model generation occurs. Existing data stays in `data/` by default; back it up before changing versions. Use `--data-dir` for a separate trial.

## 2. Enable real AI mode (local Windows setup)

Install Ollama separately from its official distribution and confirm it runs on loopback. Verify the chosen model's license, hardware compatibility, quantization and tag before downloading. In the Ollama terminal, use `ollama pull llama3.1:8b` and `ollama list` only after approval. In another PowerShell terminal in the project root:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-ai.txt
$env:RAG_MODE = 'ai'
$env:OLLAMA_BASE_URL = 'http://127.0.0.1:11434'
$env:GENERATOR_MODEL = 'llama3.1:8b'
$env:EMBEDDING_MODEL = 'BAAI/bge-small-en-v1.5'
$env:RERANKER_MODEL = 'cross-encoder/ms-marco-MiniLM-L-6-v2'
# Set these to the reviewed full 40-character commit SHAs from the corresponding model repositories.
$env:EMBEDDING_REVISION = 'REPLACE_WITH_APPROVED_EMBEDDING_COMMIT_SHA'
$env:RERANKER_REVISION = 'REPLACE_WITH_APPROVED_RERANKER_COMMIT_SHA'
# Explicit one-time model download. Placeholder SHAs are rejected.
.\.venv\Scripts\python.exe infra/download_models.py
# Check the actual installed models BEFORE starting a real AI trial.
.\.venv\Scripts\python.exe -m backend.ai_smoke
.\.venv\Scripts\python.exe start.py --data-dir ./data-ai
```

On Linux/macOS export the same environment variables, use `.venv/bin/python`, and use the corresponding Ollama host setup. `start.py` does not read `.env`; set shell variables explicitly. In Docker the `.env` file is used for Compose interpolation. The optional PostgreSQL/Ollama profile is in `compose.ai.yaml`; follow Phase 4 and README setup for database passwords, model cache and explicit downloads. No model weights, Docker images or credentials are bundled. The model smoke test must pass before claiming real inference. Model weight licenses and dependency compatibility must be reviewed by the operator.

Use a separate data directory or reindex existing documents when switching to AI mode. Extractive-only chunks do not have real vectors. Reindex when the embedding revision changes. Do not reuse a model tag as an immutable identity in an evaluation. The smoke command checks actual model generation and a synthetic citation fixture, not general correctness or security.

## 3. Retrieval and answer policy

| Variant | Retrieval | Verification | Recovery |
|---|---|---|---|
| A | Exact cosine/vector | None; unverified | Fixed |
| B | Vector + lexical, RRF and cross-encoder | None; unverified | Fixed |
| C | B | Structured claim checks | Fixed |
| D | Query-aware hybrid; balanced source selection | Structured claim checks | Initial attempt plus up to two retries |

- Candidate counts begin at 20 per retriever, grow by 10 per retry; RRF uses k=60. Up to six passages are packed with a conservative 6,500-byte serialized evidence budget. This is **not exact generator-token accounting**. Embedding query length is checked against the actual encoder when available.
- Retrieval restricts owner, ready document and current version, and filters the job's version snapshot. Final publication rechecks the snapshot and job lease. Separate source IDs and titles are database-authoritative; model citation IDs are validated and model-authored numeric citation labels rejected.
- The deterministic query classifier handles factual, comparison, multi-document, summary, ambiguous and exact-identifier strategies. A trained/calibrated supervised classifier and conversation-aware query rewriting are not included. Claim-targeted recovery expands search terms within the same authorization scope. There is no unrestricted internet search.
- D's default evidence gate is experimental: candidate presence and source coverage. `RAG_MIN_RERANK_SCORE` optionally applies a finite raw cross-encoder score threshold to D. Leave it unset until calibrated on development labels for the actual model revision; raw scores are not probabilities. The setting and actual diagnostic scores are recorded in the manifest/trace. There is no fabricated default threshold.
- C/D assess each claim against all packed evidence, validate support IDs and apply a conservative literal-number guard. Rejected claims never enter final answer text. A useful supported partial is retained across later empty retries. If none exists, abstain. Verifier and generator may share a model; its decisions are not independent truth or proof of correctness. Attributed source conflicts must be tested with real models; structured conflict findings remain a future improvement.
- Model HTTP failures and malformed drafts are processing failures, not evidence-based abstention. Cancellation is cooperative between calls; hard interruption of CPU/GPU inference is not guaranteed. 180-second request budget and 90-second model call target remain experimental; blocking operations may overrun. Stage timings are measured wall-clock durations.
- No unverified draft tokens are sent to the user as verified final text. Both frontends use existing job status/stream endpoints. Chat submission uses an in-memory idempotency key retained for identical manual retry; the API resolves it against owner-scoped stored jobs. Reusing a key for a different request returns 409. Deleting the associated record clears its payload and therefore its key. The current implementation scans the account's chat jobs for replay; a dedicated indexed idempotency table and retention policy are later production work.

## 4. Pilot evaluation

The existing authenticated evaluation endpoint runs A/B/C/D across labeled questions. Upload the two included synthetic policy fixtures, copy their actual document IDs from the library, then replace placeholders in `research/pilot_questions.template.json`. Submit the resulting JSON array in the Evaluation screen, in AI mode only. The fixture is not a research dataset or benchmark result.

Run manifests include frozen version IDs, content hashes, question hash, observed Ollama model digest, embedding/reranker revisions, source code hash, installed software versions, configuration and policy version. The runner rechecks the manifest and document scope before and after each item and saves a checkpoint after every question/variant. Stale worker recovery can skip already checkpointed items if the manifest matches. Runs use rotated variant order across questions. Partial, cancelled and failed runs must not be called completed experiments.

The document-level metrics include recall, precision, MRR and nDCG for the last packed context in each item, with union-of-attempts recall separately named recovery coverage. This is not chunk-level or gold-passage Recall@k. Aggregate latency includes failures; absent labels produce null/N/A. Abstention precision is measured only on labeled abstentions; failures are counted separately, and answerable coverage includes partial outputs with partial counts separately reported. Faithfulness and correctness remain null without independent human-scored labels. Raw outputs, claims, citations and retrieval traces are retained within the authorized evaluation record and removed by document deletion policy.

Do not publish pilot outputs as a thesis result. Still needed: approved lawful corpus, frozen grouped dev/held-out questions, human-reviewed source locator labels, independent correctness and faithfulness/citation audit, calibrated thresholds, Ragas or equivalent validated metrics, paired uncertainty analysis and actual measured benchmark runs. Checkpointing uses JSON in the existing run record; for larger runs a normalized evaluation-item table is recommended.

## 5. Tests and limitations

See `VALIDATION.md` for executed results. Model doubles are isolated to tests; the production runtime requires actual installed assets. Full React dependency resolution/build/browser validation, real PostgreSQL/pgvector, actual model execution, OS-level parser sandboxing, security/load/backup audits and production deployment remain unverified. Preserve all Phase 1–4 setup and test files. No user documents, real credentials, model files or test databases are included in the release archive.
