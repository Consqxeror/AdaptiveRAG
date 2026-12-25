# Phase 1 — Website Foundation (1.1.0)

Cumulative release derived from Step 02; reconciles the two previous step numbering schemes by including project setup, technology tooling, modular architecture, design tokens, reusable UI primitives, and responsive layout/navigation in one package.

## Implemented source
- Existing Python-served website remains at http://127.0.0.1:8000 and retains all previous application functionality. A new foundation stylesheet improves token consistency, focus and motion preferences; the existing landing page and workspace are not replaced.
- `frontend-next`: separate React/TypeScript/Vite frontend preview, with query provider, theme provider, error boundary, typed data contracts, public overview/stack/design routes and responsive sidebar/footer.
- Components: Button, Card, Field, Status, EmptyState, Dialog; design gallery demonstrates actual interactions. This is a starter component library, not the full Phase 2/3 application.
- Session checks use `/api/v1/auth/me`; private document and history reads are scoped by real backend authorization. No fake auth, mock content, CSRF persistence or local-storage private records. Account and write actions remain in original website. The preview uses the local Vite proxy at port 5173 and expects the backend at port 8000. Private reads are read-only UI, not a new authorization boundary.
- `styles/tokens.css`: light/dark palettes, semantic spacing, radius, focus, transitions, typography. System preference and local preference persistence. The legacy site has its own compatible stylesheet and remains separate.

## Run
Install Python dependencies and run `python start.py` from root; open port 8000. See README for Windows commands. With Node supported LTS and working npm registry, `cd frontend-next`, `npm install`, `npm run dev`; open port 5173. Use `npm run typecheck`, `npm run lint`, `npm run test`, `npm run build`, `npm run test:e2e` after dependency installation; `npm run test:native` runs independent adapter tests with Node 22 type stripping. Sign in to legacy website first using the same hostname 127.0.0.1 for the read-only preview.

## Release boundary
The original application still uses the SQLite evidence-search default. Full React production build, full UI browser/accessibility tests, PostgreSQL/pgvector, optional AI mode and public deployment are not verified here. Original research specification pack is not embedded because authorized raw export was unavailable earlier; retain it separately. No model weights, virtual environments, private databases, or npm modules included. Phase 2 will cover premium public pages and auth UI migration, not pretend these are fully migrated now.
