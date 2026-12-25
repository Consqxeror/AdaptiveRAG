# AdaptiveRAG Cloud

[Open the workspace](https://adaptiverag.pandeyabhi941.workers.dev/)

Sign up, confirm the email, return to this URL and sign in. Add a text-based PDF, DOCX or TXT (5 MB, 150 PDF pages, 300k characters). Choose up to eight documents and ask a question. Check answers against the cited passages. Scans require OCR first.

Supabase Auth and row-level security isolate accounts. Extracted text and conversations are stored in Postgres. Delete chats separately to remove historical excerpts. Browser parsers load from jsDelivr. Cloudflare Workers AI receives questions and excerpts selected by keyword overlap. Do not upload confidential files. Sessions expire and require sign-in again.

The Python project at the repository root supports additional research and evaluation features. This Worker is a separate deployment. For a fork use your own Supabase URL and publishable key throughout worker.mjs, apply schema.sql once, configure confirmation URLs and deploy from this directory with npx wrangler deploy. Keep free quotas in mind. Set up abuse controls before wider rollout.

## Production validation (25 December 2026)

- Correct production Site URL and exact redirect: `https://adaptiverag.pandeyabhi941.workers.dev/` (no wildcard).
- Verified Supabase returns the production domain for an invalid-token redirect rather than localhost. Expired links require a fresh confirmation email.
- Browser smoke test: isolated auto-confirmed QA account signed in, uploaded and indexed a synthetic TXT document, received an accurate cited AI answer, reopened saved history, and logged out. The temporary account and test data were removed.
- A real signup confirmation resend returned HTTP 200. Delivery and click-through in the recipient's mailbox remain unverified. The cloud edition is not a full production-security certification or equivalent to the Python research stack.
