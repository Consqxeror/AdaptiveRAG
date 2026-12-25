# AdaptiveRAG Cloud

[Open the workspace](https://adaptiverag.pandeyabhi941.workers.dev/)

Sign up, confirm the email, return to this URL and sign in. Add a text-based PDF, DOCX or TXT (5 MB, 150 PDF pages, 300k characters). Choose up to eight documents and ask a question. Check answers against the cited passages. Scans require OCR first.

Supabase Auth and row-level security isolate accounts. Extracted text and conversations are stored in Postgres. Delete chats separately to remove historical excerpts. Browser parsers load from jsDelivr. Cloudflare Workers AI receives questions and excerpts selected by keyword overlap. Do not upload confidential files. Sessions expire and require sign-in again.

The Python project at the repository root supports additional research and evaluation features. This Worker is a separate deployment. For a fork use your own Supabase URL and publishable key throughout worker.mjs, apply schema.sql once, configure confirmation URLs and deploy from this directory with npx wrangler deploy. Keep free quotas in mind. Set up abuse controls before wider rollout.