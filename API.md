# Jobora REST API Reference

Base URL: `/api/v1`

- `GET /health` — Service health check.
- `POST /auth/register`, `POST /auth/login`, `GET /auth/me`, `DELETE /auth/account` — Authentication & account lifecycle.
- `GET /auth/export` — Full GDPR/NDPA JSON export of the authenticated user's data.
- `PATCH /auth/preferences` — Update marketing email consent / unsubscribe preferences.
- `GET /applications`, `POST /applications`, `PATCH /applications/{id}`, `DELETE /applications/{id}`, `GET /applications/export/csv` — Job tracker CRUD + CSV export.
- `GET /applications/{id}/history` — Application status transition timeline.
- `GET /dashboard` — Real DB metrics & upcoming events.
- `GET /jobs` — Verified job search.
- `GET /companies`, `POST /companies`, `DELETE /companies/{id}` — Company management.
- `GET /calendar`, `POST /calendar`, `DELETE /calendar/{id}` — Calendar events.
- `GET /documents`, `POST /documents/upload`, `GET /documents/{id}/download`, `DELETE /documents/{id}` — Private file storage.
- `GET /search?q=` — Unified cross-entity search.
- `GET /study/progress`, `POST /study/progress` — Study tracking.
- `POST /ai/chat`, `GET /ai/conversations`, `GET /ai/conversations/{id}/messages` — Persisted Jobora AI chat history.
- `GET /research`, `POST /research` — Deep Research reports.
- `GET /images`, `POST /images/generate`, `DELETE /images/{id}` — Image generation workspace.
- `POST /privacy/cookie-consent` — Cookie consent audit log.
