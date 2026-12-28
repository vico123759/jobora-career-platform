# Jobora REST API Reference

Base URL: `/api/v1` (except `GET /health` at root).

## System
- `GET /health` — Service health check.

## Authentication & Account (Local Email/Password)
- `POST /auth/register` — Create account & send 6-digit email verification code.
- `POST /auth/verify-email` — Verify account email with 6-digit code.
- `POST /auth/login` — Authenticate verified user and issue HS256 JWT bearer token.
- `POST /auth/forgot-password` — Send 6-digit password reset code (non-enumerating response).
- `POST /auth/reset-password` — Reset password using valid reset code and clear account lockout.
- `GET /auth/me` — Current authenticated user profile.
- `PATCH /auth/preferences` — Update `marketing_consent`.
- `GET /auth/export` — GDPR/NDPA JSON export of the authenticated user's records.
- `DELETE /auth/account` — Permanently delete account and cascading DB records.

## Applications & Analytics
- `GET /applications` — List applications (optional `status`, `q` filters).
- `POST /applications` — Create application and initial `application_history` entry.
- `PATCH /applications/{application_id}` — Update application; logs status transitions.
- `DELETE /applications/{application_id}` — Delete application.
- `GET /applications/export/csv` — Stream user applications as CSV.
- `GET /applications/{application_id}/history` — Status transition timeline.
- `GET /dashboard` — Real DB metrics, status distribution, and next 5 upcoming events.

## Jobs, Companies, Calendar & Search
- `GET /jobs` — Search DB-backed `job_opportunities` (`q`, `location`, `work_arrangement`).
- `GET /jobs/search` — Live Arbeitnow search (`query`/`q`, `location`, `remote_only`, `visa_sponsorship`, `page`).
- `GET /companies`, `POST /companies`, `DELETE /companies/{company_id}` — User-scoped companies.
- `GET /calendar`, `POST /calendar`, `DELETE /calendar/{event_id}` — User-scoped calendar events.
- `GET /search?q=` — Unified cross-entity search (applications, companies, research reports).

## Documents & Study
- `GET /documents`, `POST /documents/upload`, `GET /documents/{doc_id}/download`, `DELETE /documents/{doc_id}` — Private file storage (currently local disk `UPLOAD_DIR`; PDF/DOCX/TXT ≤ 10 MB).
- `GET /study/progress`, `POST /study/progress` — Save/fetch per-user lesson completion and quiz scores.

## AI, Research, Images & Privacy
- `POST /ai/chat` — Gemini chat (supports SSE streaming when `stream: true`).
- `GET /research`, `POST /research` — List and generate Deep Research reports (supports SSE streaming when `stream: true`).
- `GET /images`, `POST /images/generate` — List and generate images via Gemini.
- `POST /privacy/cookie-consent` — Record cookie consent preferences.

> **Note:** Previously documented endpoints `GET /ai/conversations`, `GET /ai/conversations/{id}/messages`, and `DELETE /images/{id}` are not currently implemented in `backend/app/api/routes/` and were removed from this reference to stay accurate.
