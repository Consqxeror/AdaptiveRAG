# Step 02 — Technology Stack Installation (v1.0.2)

## Implementation decision

This cumulative package starts from Step 01. The working HTML/CSS/JS frontend remains under `frontend/` and is served by FastAPI; `frontend-next/` is an isolated React migration workspace and is not part of the backend static mount or Docker runtime. This prevents the existing app from breaking while the new stack is being installed. The new UI includes a real health endpoint adapter, navigation, theme switch, responsive foundation and error states. It is not the completed React migration. No fake login, chat or research features are added.

## Local setup — working website

Use the root README. For Windows:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe start.py
```

Open http://127.0.0.1:8000/. Keep the backend running for the development preview. On macOS/Linux use `.venv/bin/python` after creating the virtual environment.

## Local setup — React development preview

Install Node 22 LTS (22.12 or newer) and npm 10 or newer, and ensure access to the npm registry. In another terminal:

```sh
cd frontend-next
npm install
npm run typecheck
npm run lint
npm run test
npm run build
npm run dev
```

Open http://127.0.0.1:5173/. The preview reads `/api/v1/health/ready` through a local Vite proxy to port 8000. If the backend is not running, the preview reports that readiness is unavailable. It only confirms the database and configured runtime profile, not AI readiness. The “Open working website” link opens the original app on port 8000.

Alternatively, run `scripts/setup-frontend.ps1` on Windows or `sh scripts/setup-frontend.sh` on macOS/Linux from project root, then `cd frontend-next` and `npm run dev`. Scripts exit on failure. The first successful `npm install` generates package-lock.json; review and preserve it in version control, then use `npm ci` on later installs. Do not manufacture a lockfile or claim dependency security based on the manifest. Versions are proposed compatible ranges, not an installed dependency inventory. Review npm audit findings before release. Browser tests require `npx playwright install chromium` and `npm run test:e2e`.

## Dependency scope

React, TypeScript, Vite, Tailwind 4 (Vite plugin), React Router, TanStack Query, Lucide, Motion, clsx and tailwind-merge are declared and used in starter sources. ESLint, Prettier, Vitest, Testing Library and Playwright are configured. Python and AI dependency profiles are unchanged from Step 01. SQLite remains the default; PostgreSQL and local model runtime are optional and not verified here. Python requirements use the existing pinned versions, not newly resolved packages.

## Validation and blockers

See root `VALIDATION.md` for actual executed results. The npm registry DNS failed and the npm cache lacked packages. React full dependency installation, lockfile, dependency-aware typecheck, lint, Vite build and browser rendering are not verified. The dependency-free adapter was typechecked and its native Node tests passed (use `npm run test:native` on Node 22.16+). The original app and backend tests passed. No public deployment, security certification or research metrics are claimed.

## Next step

Continue from this cumulative archive. The global design system and full React UI migration are future implementation steps. Do not remove the original frontend until replacement workflows are tested. Original 29-file specification pack was not materializable in Step 01 and is not bundled; existing incremental docs are preserved.
