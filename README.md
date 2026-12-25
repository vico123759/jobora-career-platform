# Jobora — Your career. Your control.

**Creator/Brand:** DarkVicoNox  
**AI Assistant:** Jobora AI  
**Mascot:** Jobi  

Jobora is a full-stack, responsive, PWA-ready AI-powered job search, career management, learning, and professional development platform built with **React + TypeScript + Vite + Tailwind CSS + Framer Motion** on the frontend and **Python + FastAPI + SQLAlchemy + PostgreSQL** on the backend.

## Features Implemented in This Repository
- **Authentication & Security:** User registration, login, JWT session auth, bcrypt password hashing, protected routes, strict user-level data isolation, and real account deletion.
- **Dashboard & Analytics:** Computed strictly from actual PostgreSQL records (zero fabricated stats) with empty states for new users.
- **My Applications (Job Tracker):** Full CRUD, status pipeline (`interested`, `saved`, `applied`, `assessment`, `interviewing`, `offer`, `rejected`, `withdrawn`), Kanban board, notes, history log, and CSV export.
- **Discover Jobs:** Searchable/filterable job board backed by the database. Does **not** invent listings or salaries; returns clean empty states until external job-source APIs or real listings are connected.
- **Jobora AI / Deep Research / Create Image:** Modular Gemini-powered backend endpoints using the Gemini API.
- **Study Workspace:** Guided learning paths (SQL, PostgreSQL, React, Python, FastAPI, Git, etc.), lessons, and progress tracking.
- **Calendar, Companies, Documents, Unified Search:** Authenticated CRUD and cross-entity search scoped to the current user.
- **Jobi Mascot & UX:** Interactive SVG Jobi mascot on the landing page (wave, eye tracking on desktop, expressions), dark/light theme toggle, cookie consent banner, skip-to-content link, copy buttons, print stylesheet, responsive mobile drawer, back-to-top button, and password visibility toggle.
- **Legal & Privacy:** Privacy Policy, Terms of Service, Cookie Policy, and Refund Policy drafts with clear configuration placeholders.

## Quick Start (Windows + VS Code)

### 1. Prerequisites
- Python 3.11+
- Node.js 20+
- PostgreSQL 15+ (or Docker Desktop)

### 2. Environment Setup
Copy `.env.example` to `.env` and fill in your values:
```powershell
Copy-Item .env.example .env
```

### 3. Run PostgreSQL (Optional via Docker)
```powershell
docker compose up -d db
```

### 4. Backend Setup
```powershell
# Run this from the repository root.
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
API docs will be available at `http://localhost:8000/docs`.

### 5. Frontend Setup
From the repository root, open a second terminal:
```powershell
# Run this from the repository root.
cd frontend
npm ci
npm run dev
```

Set `VITE_API_BASE_URL` to the frontend-visible base URL for the backend API (for example, `http://localhost:8000/api/v1`) before starting Vite. `npm ci` uses `frontend/package-lock.json` for a reproducible install.

Open `http://localhost:5173`.

## Running Tests
```powershell
cd backend
pytest
```

## External API Keys
| Variable | Purpose | Behavior When Unset |
|---|---|---|
| `DATABASE_URL` | PostgreSQL connection string | Falls back to error on startup unless set to SQLite/Postgres |
| `JWT_SECRET_KEY` | Signs JWT access tokens | Required in production |
| `GEMINI_API_KEY` | Powers Jobora AI, Deep Research, and Create Image | Provider requests are forwarded to Gemini and return provider errors if authentication/configuration fails |

### Google OAuth configuration

Configure the backend Render service with:

| Variable | Purpose |
|---|---|
| `GOOGLE_CLIENT_ID` | Google OAuth web application client ID |
| `GOOGLE_CLIENT_SECRET` | Google OAuth web application secret; backend-only |
| `GOOGLE_REDIRECT_URI` | Backend callback, for example `https://<jobora-api>.onrender.com/api/v1/auth/google/callback` |
| `FRONTEND_URL` | Deployed frontend origin, for example `https://jobora-frontend.onrender.com` |

Configure `VITE_API_BASE_URL` in the frontend Render build environment (for example `https://<jobora-api>.onrender.com/api/v1`). Vite reads this value at build time, so rebuilding/redeploying the frontend is required after changes.

In Google Cloud Console, configure the OAuth 2.0 Web application with:
- Authorized JavaScript origins: frontend origin(s), such as `https://jobora-frontend.onrender.com`
- Authorized redirect URIs: the exact backend callback configured in `GOOGLE_REDIRECT_URI`

After schema changes, run the Alembic migration that adds `google_sub`, `auth_provider`, and nullable `hashed_password` support (the repository includes `alembic/versions/20261224_google_oauth.py`). Do not put `GOOGLE_CLIENT_SECRET` in a `VITE_*` variable.

## Current Limitations
- External live job-board scrapers/APIs are intentionally not mocked; configure a licensed provider inside `backend/app/api/routes/modules.py`.
- Legal policy pages are templates and require legal review before commercial launch.
- Voice interviewing and sandboxed code execution are architectural placeholders for future phases.
