# Restore the original AdaptiveRAG application

This archive preserves the original v1.6.0 frontend and Python backend. The previously published `cloud-preview/worker.mjs` is a separate text-only prototype, not the original site. Do not deploy that prototype as the full application.

## 1. Publish the source

Install Git for Windows and Python 3.11+; extract this archive. Double-click `PUBLISH-GITHUB.cmd`, review the staged file list and type `PUBLISH`. Git must already be authenticated as a collaborator on `Consqxeror/AdaptiveRAG` (use Git Credential Manager or GitHub Desktop, not a token in a command). The script clones `main`, checks the SHA-256 release manifest, preserves SQL migration history and the old preview source, replaces the README, and refuses conflicting source files or non-fast-forward pushes. It does not store or transmit database passwords. Alternatively, clone the repo in Antigravity, copy these source files after reviewing conflicts, commit, and push without force. Never include `.env`, personal documents, model caches, or DB files.

## 2. Run the original UI and API

Run `START-WINDOWS.cmd` and open `http://127.0.0.1:8000`. Default mode is SQLite extractive evidence search. Registration, files and API run locally. Follow `README.local.md` and `docs/PHASE_05_AI_INTELLIGENCE.md` for optional Ollama/model setup, including pinned model revisions and smoke testing.

## 3. Connect the existing Supabase project

Project: `gcvklqaysxqinalpckle` (Githubbu / Mumbai). Its private schema, pgvector, 12 application tables and restricted NOLOGIN role were configured previously. Verify the schema in the dashboard; do not reapply migrations to an already provisioned project. The application's custom cookie authentication is distinct from Supabase Auth. Store the app data privately; do not grant API roles access. A trusted server must enforce per-user ownership. Documents remain on the origin's persistent private volume, not automatically in Supabase Storage.

Create a dedicated PostgreSQL LOGIN role `adaptiverag_app` as an administrator, with a unique securely generated password. Do this in your own trusted database client, not in chat or the repository. Grant membership of the existing `adaptiverag_runtime` role and no admin rights. Review the following template privately (replace the placeholder before executing; avoid storing real passwords in SQL history, prefer a secure client password prompt):

```sql
CREATE ROLE adaptiverag_app LOGIN INHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;
GRANT adaptiverag_runtime TO adaptiverag_app;
```

In psql, use `\password adaptiverag_app` to set the password privately. If the role exists, inspect it rather than replacing it. Use the Supabase direct database connection where IPv6 is available or the session pooler (port 5432). Do not use transaction-mode pooling. Download the CA certificate from the database dashboard. For the Docker profile the certificate mounts at `/app/supabase-ca.crt`. Set these values in an ignored `.env.cloudflare` copied from the example:

```dotenv
APP_ORIGIN=https://YOUR-ACTUAL-PUBLIC-HOSTNAME
TUNNEL_TOKEN=YOUR_PRIVATE_TUNNEL_TOKEN
SUPABASE_CA_FILE=/absolute/path/to/your/supabase-ca.crt
DATABASE_URL=postgresql+psycopg://adaptiverag_app:URL_ENCODED_PASSWORD@db.gcvklqaysxqinalpckle.supabase.co:5432/postgres?sslmode=verify-full&sslrootcert=/app/supabase-ca.crt
```

For a session pooler use the actual host and custom role username shown or supported by Supabase (typically `adaptiverag_app.gcvklqaysxqinalpckle`). Keep the complete URI secret. The managed-schema startup now checks login role, TLS configuration, expected table columns, RLS, schema revision and vector operation rather than trying to apply DDL under the runtime role. Runtime PostgreSQL verification remains pending. For local testing without Docker, export `DB_MANAGED_SCHEMA=adaptiverag` and the database URL with the actual local CA path, install requirements-db.txt, then run `start.py`. The admin role is never used by the application.

## 4. Publish the full application (no paid subscription activation)

Cloudflare Tunnel requires an actual running origin and a Cloudflare-managed hostname for a stable named public route. The existing personal account did not have a verified custom domain. A free quick tunnel is temporary and unsuitable as a permanent production link. Cloudflare Pages/Workers static hosting cannot run this Python/Ollama process unchanged. Cloudflare Containers required a paid plan in the previous account check. Use an always-on existing machine/compatible host, and only free services within confirmed limits. A domain, machine electricity or external hosting may cost money; do not subscribe automatically.

After configuring a named tunnel on the intended account with origin service `http://app:8000`, run:

```sh
docker compose --env-file .env.cloudflare -f compose.cloudflare.yaml -f compose.cloudflare.supabase.yaml up -d --build
```

Use the optional `compose.cloudflare.ai.yaml` in addition only after the AI model preparation and real model smoke test are complete. Do not combine the local PostgreSQL override with the Supabase override. Do not expose unverified private user-data functionality publicly. Use restricted staging access first, then validate auth, two-user isolation, PDF/DOCX/TXT ingestion, retrieval and citations, data persistence, backup/recovery, model generation, and browser workflows. See original deployment guide for detailed options.

## 5. Verification

`python scripts/cloudflare-smoke.py https://YOUR-ACTUAL-PUBLIC-HOSTNAME` checks HTTPS readiness, assets and unauthorized API response. This is not a full end-to-end test. Real public browser/AI and database tests are still required. Only after passing those checks add a verified full-application URL to GitHub's README and About section. The old TXT-only preview URL must not be represented as the full site.

## Current validation

24 targeted configuration and security tests passed locally, including mock checks of the managed database verifier. The larger regression run was interrupted by execution timeout; it did not produce a final pass count. No live PostgreSQL application connection, Git push, Ollama/model inference, Docker launch or public end-to-end test was performed for this restore. The original source archive has not been replaced on GitHub by this package. No new paid services were activated.
