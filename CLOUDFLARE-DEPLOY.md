# AdaptiveRAG | Cloudflare deployment edition

**Start here.** This package preserves Final v1.6.0 and adds an origin deployment using Cloudflare Tunnel. It is not a Cloudflare Pages drag-and-drop package: static hosting cannot run this application's FastAPI, native PDF parser, persistent database, background jobs or Ollama runtime unchanged. No code rewrite is needed for the tunnel deployment. Cloudflare provides the public HTTPS address; an always-on Windows computer or Linux server/VPS runs the actual application. No incoming origin port is published. A laptop must stay powered on with Docker and Internet running; a VPS is recommended for continuous availability.

## 1. Prepare your account and origin

- Add your domain to your own Cloudflare account and complete DNS setup. Choose a hostname, e.g. `rag.example.com`. This is an example, not an available live address. You need a domain for a stable published hostname. Do not use a temporary Quick Tunnel for this production configuration.
- Install and start Docker Desktop (Windows) or Docker Engine with Compose v2 (Linux server). Allow outbound Cloudflare Tunnel connections; do not port-forward the app, PostgreSQL, or Ollama.
- Extract this ZIP and open the `AdaptiveRAG` folder. The supplied files include the original working frontend (`frontend/`), backend, optional React frontend, and new standalone Compose profiles. The Cloudflare edition serves the original frontend, not an unverified React build.
- Before enabling access for everyone, protect the hostname with a Cloudflare Access allowlist for yourself and authorized testers. This application is a release candidate; public uploads and registrations need quotas, abuse controls, operational monitoring and security review before unrestricted use.

## 2. Create the named tunnel

1. Log in at https://dash.cloudflare.com/ and open Cloudflare Zero Trust / Cloudflare One, then Networks > Connectors > Cloudflare Tunnels (navigation can vary).
2. Create a remotely managed Cloudflared tunnel called `adaptiverag`.
3. Copy the **tunnel token** from the installation instructions. It is a secret; do not paste it into chat, Git, screenshots, or a public ZIP.
4. Configure the tunnel's published application/public hostname: subdomain `rag` (or your chosen label), your domain, service type HTTP, URL `app:8000`. In the Docker network the backend is named `app`; do not use `localhost` in the tunnel service field. Leave HTTP Host Header unset so the public hostname is preserved. If explicitly overriding it, use your exact public hostname. The tunnel and Cloudflare edge provide HTTPS to visitors; the internal service is HTTP on a private Docker network.
5. Set an Access policy for initial testing, enable HTTPS redirects, and add a Cache Rule for the hostname to **Bypass cache** for all `/api/*` paths and `/`. Never override origin `no-store` on private API responses or downloads. Disable Rocket Loader and other script rewriting on this hostname if they interfere with the CSP. Do not apply edge transformations to `Origin` or `Host`.

Official references:
- https://developers.cloudflare.com/tunnel/get-started/
- https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/routing-to-tunnel/
- https://developers.cloudflare.com/cache/how-to/cache-rules/settings/
- https://developers.cloudflare.com/pages/get-started/direct-upload/

## 3. Configure and start (SQLite evidence-search mode)

PowerShell, in the extracted project root:

```powershell
Copy-Item .env.cloudflare.example .env.cloudflare
notepad .env.cloudflare
```

Set `APP_ORIGIN=https://rag.YOUR-DOMAIN` to the real exact origin (no path); set `TUNNEL_TOKEN` to your own token. Leave other values at defaults for initial SQLite deployment. Restrict access to this file. Do not upload it to Cloudflare Pages or GitHub. If Docker reports subnet overlap, choose an unused private subnet and a matching static proxy IP. Do not expose port 8000 to other networks or attach untrusted containers to either Compose network. Only the configured tunnel peer can supply the visitor IP used for login/register rate limits; leave Cloudflare Pseudo IPv4 header overwriting and untrusted same-zone Workers disabled for this hostname.

Run:

```powershell
docker compose --env-file .env.cloudflare -p adaptiverag-cf -f compose.cloudflare.yaml config --quiet
docker compose --env-file .env.cloudflare -p adaptiverag-cf -f compose.cloudflare.yaml up -d --build
docker compose --env-file .env.cloudflare -p adaptiverag-cf -f compose.cloudflare.yaml ps
```

Or double-click `START-CLOUDFLARE.cmd`. On Linux use `cp .env.cloudflare.example .env.cloudflare`, edit the file and `sh START-CLOUDFLARE.sh`. The scripts start the **SQLite extractive** mode, not AI inference. Check the tunnel status in Cloudflare and open your actual HTTPS hostname. Cloudflare requires your account/domain/token, and the first Docker build needs Internet.

The app uses named persistent storage. Do not run `docker compose down -v` unless you intend to delete all stored documents/accounts. A fresh deployment starts with an empty database; existing local data is not automatically imported. Back up existing data and use the offline SQLite backup utility or an explicitly tested PostgreSQL migration. Cloudflare does not store the application database or original documents in this configuration.

## 4. Optional PostgreSQL and actual RAG AI

Only enable after the basic deployment works. Use a separate project name and fresh data volumes; changing database or embedding revisions is not an automatic migration. Stop the first tunnel connector before starting a second one with the same token/hostname (otherwise Cloudflare may route requests to different origins and split sessions/data). The same tunnel can be reused sequentially.

Generate two different strong random hexadecimal passwords (e.g. `python -c "import secrets; print(secrets.token_hex(32)); print(secrets.token_hex(32))"`), set `POSTGRES_PASSWORD` and `APP_DB_PASSWORD` in the private environment file. For PostgreSQL without AI, use the base and postgres files:

```powershell
docker compose --env-file .env.cloudflare -p adaptiverag-cf -f compose.cloudflare.yaml stop cloudflared
docker compose --env-file .env.cloudflare -p adaptiverag-cf-pg -f compose.cloudflare.yaml -f compose.cloudflare.postgres.yaml up -d --build
```

For full LLM mode, stop any previous connector. Use a machine with enough RAM, disk, and model compute; CPU inference may be slow. Review model licenses and pin exact 40-character approved Hugging Face model revisions in `.env.cloudflare`. Do not invent the SHAs. `docs/PHASE_05_AI_INTELLIGENCE.md` has the underlying model requirements. The AI profile below also uses PostgreSQL/pgvector, Ollama, and persistent model volumes. Keep the site Access-protected during setup. The default connector is deliberately started only AFTER real model smoke passes. PowerShell commands:

```powershell
$cf = @('--env-file','.env.cloudflare','-p','adaptiverag-cf-ai','-f','compose.cloudflare.yaml','-f','compose.cloudflare.postgres.yaml','-f','compose.cloudflare.ai.yaml')
docker compose @cf config --quiet
docker compose @cf up -d postgres ollama
docker compose @cf build app
docker compose @cf exec ollama ollama pull llama3.1:8b
docker compose @cf run --rm --no-deps app python infra/download_models.py
docker compose @cf run --rm --no-deps app python -m backend.ai_smoke
```

If you configured another `GENERATOR_MODEL`, pull that model instead. If a command fails, stop and resolve the issue before continuing. The real-model smoke is required; database health alone does not mean AI works. After smoke success:

```powershell
docker compose @cf up -d app
docker compose @cf up -d cloudflared
docker compose @cf ps
```

For Bash use `cf=(--env-file .env.cloudflare -p adaptiverag-cf-ai -f compose.cloudflare.yaml -f compose.cloudflare.postgres.yaml -f compose.cloudflare.ai.yaml)` and `docker compose "${cf[@]}" ...` in place of `docker compose @cf ...`. If existing documents were indexed using extractive mode or another embedding model, reindex them before using AI mode; this profile starts with fresh volumes. No public ports are published for the model server or DB. Pin reviewed container image digests before a permanent production rollout.

## 5. Verify the live deployment

- Confirm the hostname is reachable via HTTPS and the certificate is valid. Visit `/api/v1/health/ready`: expect `database: connected`; verify correct mode/engine. With Access enabled, authenticate first.
- Create a disposable test account. Upload a small non-sensitive TXT, PDF, DOCX. Wait for indexing. Ask a question with a known answer; inspect citations, compare two documents, test history, logout, and verify account isolation with another test account.
- In AI mode, confirm the actual model smoke and real document answer work, with no fabricated citations. In extractive mode expect source passages and unverified answers, not LLM output.
- Check DevTools network: cookies must be Secure and HttpOnly; `/api/*` must be `Cache-Control: no-store` and never a Cloudflare cache HIT. Check SSE/job polling and responsive design in a real browser. Delete test data.
- Optional read-only public smoke (without Access authentication): `python -m pip install httpx` then `python scripts/cloudflare-smoke.py https://YOUR-HOSTNAME`. An Access redirect is expected when unauthenticated; the script intentionally does not bypass Access.
- Run the included vulnerability/dependency and backup checks. Configure server disk monitoring, backups, Cloudflare rate limits/WAF and quotas. The current application is not certified for anonymous public production traffic. Do not publish sensitive documents until reviewed. A hosted origin may incur charges; Cloudflare Tunnel does not provide free backend compute or model storage.

## 6. Operate and troubleshoot

- `docker compose --env-file .env.cloudflare -p adaptiverag-cf -f compose.cloudflare.yaml logs --tail=100 app cloudflared` (keep logs private).
- 502: verify app health, tunnel service `http://app:8000`, and same Docker network. 1033: connector offline. 400 invalid host: public Host mismatch. 403 invalid origin: exact `APP_ORIGIN` mismatch. Login issues: confirm HTTPS, cookies, Origin header and API cache bypass. Connection errors: check Docker/host network and outbound Tunnel connectivity.
- Stop basic deployment: `docker compose --env-file .env.cloudflare -p adaptiverag-cf -f compose.cloudflare.yaml down` (no `-v`). For other profiles include the corresponding `-p` and all Compose files.
- Rotate the tunnel token if leaked. Store database credentials privately. For backups stop all app/worker processes and use the included SQLite utility; PostgreSQL requires separate coordinated DB and file backup/restore. Treat backups as confidential.

## Verification boundary

The archive includes real implementation files and regression tests. Cloudflare account operations, Docker builds, PostgreSQL, model execution and the public hostname are not tested in the current environment. See `CLOUDFLARE-VALIDATION.md` and original `VALIDATION.md`. This is a deployment-configured local release candidate, not an already published website.
