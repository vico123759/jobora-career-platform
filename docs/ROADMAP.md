# Jobora Engineering Roadmap

This document tracks the phased evolution of Jobora from its current local-auth + tracker + AI prototype into a production-hardened career platform and learning workspace.

## Architecture Decisions & Guardrails

- **Database Target:** Neon Free PostgreSQL (1 GB storage, 100 CU-hrs/month, scale-to-zero).
  - Keep connection pools small (`DB_POOL_SIZE=3`, `DB_MAX_OVERFLOW=5`, `DB_POOL_RECYCLE_SECONDS=300`, `DB_CONNECT_TIMEOUT_SECONDS=15`).
  - Normalize `postgres://` and `postgresql://` URLs to `postgresql+psycopg://` for `psycopg` v3, enforce `sslmode=require` on remote hosts, and disable prepared statements on `-pooler` hosts (`prepare_threshold=None`).
  - Enforce bounded TTL pruning on cached external jobs and avoid storing raw binary uploads in Postgres or on ephemeral Render disks.
- **Auth Policy:** Preserve local email/password auth with email verification, bcrypt hashing, account lockout, and HS256 JWT bearer tokens. Google OAuth was intentionally reverted (`4eeb1a6`) and will not be reintroduced.
- **UI Design System:** Charcoal (`#0A0F0D`) + Mint (`#3DFFB0`) glassmorphism theme tokens. All new UI slices follow these tokens rather than legacy Tailwind purple utility names.
- **Migrations Policy:** Production disables `Base.metadata.create_all()` by default (`AUTO_CREATE_TABLES=false`). Schema changes must ship as Alembic revisions.
  - Existing databases originally created by `create_all()` should run `alembic stamp 0001_initial_baseline` once before running future `alembic upgrade head` migrations.

---

## Phases

### Phase 0 — Read-Only Audit (Completed)
- Mapped `backend/app` and `frontend/src` trees, API client (`VITE_API_BASE_URL`), auth flows, theme tokens, and Academy reuse assets.
- Identified silent production SQLite fallback, empty `alembic/versions/`, missing frontend `RouteGuard` / TanStack Query, local disk uploads, client-side quiz grading, and stale docs.
- Confirmed zero leftover Google OAuth remnants.

### Phase 1 — Production DB Hardening, Alembic Baseline & Docs Alignment (Current)
- Fail-fast `DATABASE_URL` validation in production (rejects missing/empty or SQLite URLs without logging secrets).
- Neon-ready SQLAlchemy engine options (URL normalization, remote SSL enforcement, `-pooler` compatibility, conservative pool/recycle/timeout defaults).
- Initial Alembic baseline revision (`0001_initial_baseline`) matching the 13 existing ORM tables.
- Disable implicit `create_all()` in production (`AUTO_CREATE_TABLES` opt-in).
- Align `README.md`, `API.md`, `DEPLOY.md`, and add this roadmap + CV/portfolio framing notes.

### Phase 2 — Multi-Source Job Adapter Layer & Neon Caching
- Unified job adapter interface for Arbeitnow + keyless Jobicy & RemoteOK with mandatory source attribution & outbound links.
- Backend deduplication (normalized URL / source+external ID / title+company hash).
- Cached persistence in `job_opportunities` with TTL expiration and bounded pruning for the 1 GB Neon budget.
- Update Discover Jobs UI to display source badges and attribution links cleanly.

### Phase 3 — In-Memory Resumes & Application Outreach Fields
- Add `resumes` table (`structured_json`, `work_mode_preference`: `remote|hybrid|onsite|both|any`, `preferred_locations`, `is_default`).
- Parse PDF/DOCX strictly in memory (zero Render disk writes) with strict magic-byte & size validation.
- Extend `applications` table (`match_score`, `recruiter_email`, `email_subject`, `email_draft`, optional `resume_id` / job link).
- Update GDPR/NDPA `/auth/export` to include new user-scoped records.

### Phase 4 — Gated Cold-Email & Matching Agent
- Hard work-mode/location filter before AI scoring.
- Extract reusable Gemini service (`app/services/gemini.py`) and clean dead helpers in `modules.py`.
- Gemini fit scoring + draft generation supporting Draft-only, 1-click approve, and capped auto-send.
- Postgres-backed idempotency keys, daily send caps, suppression list, unsubscribe/reply headers, webhook status ingestion, and external-link draft queue.

### Phase 5 — Jobora Academy & Platform Frontend Upgrades
- Add frontend `RouteGuard` and TanStack Query (`@tanstack/react-query`) caching layer with centralized query keys (and deduplicate file upload/download helpers in `api.ts`).
- Database-backed Academy curriculum (50 courses, 8 stages, ≥20 lessons/course).
- Server-graded quizzes & exams (answer keys never exposed to clients) + unique constraint on `study_progress`.
- Certificates with public verification IDs, portfolio links, career-path mapping, and Socratic Tutor mode in `/ai/chat`.
- RBAC Admin CMS (building on `User.is_admin`) with immutable audit logs.

---

## CV / Portfolio Framing Notes

Use factual, implemented scope when describing Jobora:

- **Summary:** Full-stack career workflow platform built with FastAPI, SQLAlchemy 2.0, Alembic, PostgreSQL (Neon), React 18, TypeScript, Vite, Tailwind CSS, and Framer Motion, integrating Gemini REST APIs and HTTPS transactional email (Brevo/SendGrid).
- **What to highlight as shipped:**
  - Hardened local auth with email verification codes (HMAC-SHA256 hashed), bcrypt password hashing, account lockout, sliding-window rate limiting, strict `user_id` isolation, GDPR/NDPA JSON export, and cascading account deletion.
  - Application pipeline tracker with status transition history (`application_history`), CSV export, real DB-computed dashboard metrics, and unified cross-entity search.
  - Production-safe database configuration with fail-fast PostgreSQL enforcement, SSL/pooler tuning for Neon serverless Postgres, and Alembic baseline migrations.
  - Streaming SSE integration with Gemini (retry/backoff + fallback model configuration) and a 25-course / 500-lesson interactive Study Workspace.
- **Avoid claiming until shipped in Phases 2–5:** Multi-source job aggregation/deduplication, automated cold-email outreach agent, server-graded 50-course Academy CMS, certificates, RBAC audit logs, or TanStack Query caching.
