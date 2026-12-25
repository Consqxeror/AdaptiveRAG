# Phase 2 — Premium Website Design (v1.2.0)

Cumulative implementation from AdaptiveRAG-Phase01-WebsiteFoundation.zip. Scope is the actual website-building roadmap Steps 05–08: landing, motion, authentication UI, and responsive public design.

## Public design
- New editorial hero and original code-built product preview, explicitly illustrative.
- Indigo/Cyan design identity, capability bento grid, workflow, research variants, FAQ, final CTA, privacy information and footer.
- Native details disclosure for mobile navigation and FAQs, reduced-motion support, keyboard focus, responsive breakpoints, light/dark theme and retained system preference in settings.
- Sign-in and registration use the real existing FastAPI auth endpoints, not mock success. Password visibility controls and browser validation; local server handles password policy and session management.
- The Python-served site remains the default at port 8000. No npm needed. Existing document, chat, evidence, comparison, evaluation, history, and settings modules are preserved, not redesigned in this phase.

## React migration
- `frontend-next/src/features/landing/` and `features/auth/` supply actual public pages and auth actions; `/#/foundation` preserves the earlier overview.
- Matching marketing CSS is mirrored at `frontend/marketing.css` and `frontend-next/src/styles/marketing.css`. A test detects drift. `public.css` bridges the two theme token systems.
- Auth requests use same-origin credentials. Sign-out fetches the CSRF token from the session and clears query cache on success. No persistent client auth tokens.
- Local Vite proxy rewrites only its own exact loopback Origin to the backend's loopback origin. Leave the backend development origin unset or set to `http://127.0.0.1:8000`. Do not expose this proxy publicly.
- React private routes remain session-checked read-only document/history previews until Phase 3. Existing working website is the full local UI.

## Acceptance status
- Source implementation for all four steps: present.
- Native tests, backend regression and HTTP delivery: executed successfully (see VALIDATION.md).
- Actual rendered responsive behavior, keyboard flow, contrast audit and browser testing: pending (browser policy blocked localhost).
- npm installation, dependency resolution, full React typecheck, build, Vitest and React Playwright execution: pending (registry DNS error).
- AI model runtime, PostgreSQL, research benchmarks and public deployment retain previous limitations.

The original project documentation pack remains separate; no fabricated research results or credentials included.
