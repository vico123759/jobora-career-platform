# Jobora — Your career. Your control.

**Creator/Brand:** DarkVicoNox  
**AI Assistant:** Jobora AI  
**Mascot:** Jobi  

Jobora is a full-stack, responsive AI-powered job search, career management, learning, and professional development platform built with **React 18 + TypeScript + Vite + Tailwind CSS + Framer Motion** on the frontend and **Python + FastAPI + SQLAlchemy 2.0 + Alembic + PostgreSQL** on the backend.

## Features Implemented Today
- **Authentication & Security:** Local email/password registration, 6-digit email verification (HMAC-SHA256 hashed), login, HS256 JWT bearer auth, bcrypt password hashing, password reset codes, account lockout, sliding-window rate limiting, strict per-user data isolation, GDPR/NDPA JSON export, and cascading account deletion. *(Google OAuth was intentionally reverted on `origin/main` and is not enabled.)*
- **Database Hardening & Migrations:** Fail-fast `DATABASE_URL` validation in production (no SQLite fallback), automatic `postgres://` / `postgresql://` normalization for `psycopg` v3, remote SSL enforcement, Neon `-pooler` compatibility, conservative pool/recycle settings, and Alembic baseline revision `0001_initial_baseline`.
- **Dashboard & Analytics:** Computed strictly from actual database records with empty states for new users.
- **My Applications (Job Tracker):** Full CRUD, status pipeline (`interested`, `saved`, `applied`, `assessment`, `interviewing`, `offer`, `rejected`, `withdrawn`), Kanban/list views, status transition history (`application_history`), and CSV export.
- **Discover Jobs:** Live search against the Arbeitnow public API (`GET /api/v1/jobs/search`) plus DB-backed `GET /api/v1/jobs` endpoint (multi-source adapter & Neon caching planned for Phase 2).
- **Jobora AI / Deep Research / Create Image:** Streaming & non-streaming Gemini REST endpoints with retry/backoff and optional fallback model configuration.
- **Study Workspace:** 5-stage, 25-course, 500-lesson interactive Software Engineering curriculum (client-side content with DB-synced progress and inline AI Q&A).
- **Calendar, Companies, Documents, Unified Search:** Authenticated CRUD and cross-entity search scoped to the current user.
- **UI System:** Dark charcoal (`#0A0F0D`) + mint (`#3DFFB0`) glassmorphism theme, interactive Jobi mascot, cookie consent banner, printable study view, responsive mobile drawer, and reduced-motion support.

See [docs/ROADMAP.md](docs/ROADMAP.md) for the phased roadmap (Phases 2–5) and accurate CV/portfolio framing notes.

## Quick Start (Windows + VS Code)

### 1. Prerequisites
- Python 3.11+
- Node.js 20+
- PostgreSQL 15+ (Docker Desktop or Neon Free Postgres)

### 2. Environment Setup
Configure `DATABASE_URL`, `JWT_SECRET_KEY`, `GEMINI_API_KEY`, and email settings in your environment or local `.env` (never commit `.env` files).

### 3. Run PostgreSQL (Optional via Docker)
```powershell
docker compose up -d db
```

### 4. Backend Setup
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```
API docs are available in non-production environments at `http://localhost:8000/docs`.

### 5. Frontend Setup
```powershell
cd frontend
npm ci
npm run dev
```
Set `VITE_API_BASE_URL` (for example `http://localhost:8000/api/v1`) before building or running Vite.

Open `http://localhost:5173`.

## Running Tests
```powershell
cd backend
pytest
```

## Key Environment Variables
| Variable | Purpose | Behavior When Unset |
|---|---|---|
| `ENVIRONMENT` | `development` or `production` | Defaults to `development` |
| `DATABASE_URL` | PostgreSQL connection string (Neon/Render/local) | **Production:** raises `RuntimeError` on startup (no SQLite fallback). **Development:** falls back to `sqlite:///./jobora_dev.db`. |
| `AUTO_CREATE_TABLES` | Allow `Base.metadata.create_all()` in production | Defaults to `false` (use `alembic upgrade head`). |
| `DB_POOL_SIZE` / `DB_MAX_OVERFLOW` | SQLAlchemy pool limits | Defaults to `3` / `5` (tuned for Neon Free Postgres) |
| `DB_POOL_RECYCLE_SECONDS` / `DB_CONNECT_TIMEOUT_SECONDS` | Scale-to-zero resilience | Defaults to `300` / `15` |
| `JWT_SECRET_KEY` | Signs HS256 JWTs & hashes auth codes | **Production:** raises `RuntimeError` if left at default |
| `GEMINI_API_KEY` | Powers Jobora AI, Deep Research, and Create Image | Requests return provider error status |
| `BREVO_API_KEY` / `SENDGRID_API_KEY` | HTTPS transactional email delivery | Skipped with warning in dev; `503` in production |

## Current Known Limitations
- Frontend routes do not yet enforce a `RouteGuard` redirect, and `@tanstack/react-query` is not installed yet (planned for a later frontend slice).
- `POST /api/v1/documents/upload` currently writes to local disk (`UPLOAD_DIR`); in-memory PDF/DOCX resume parsing is planned for Phase 3.
- Study quizzes are currently graded client-side; server-side grading and the 50-course DB-backed Academy CMS are planned for Phase 5.
- Legal policy pages are templates and require legal review before commercial launch.
