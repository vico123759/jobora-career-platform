# Jobora Architecture

- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, React Router, Lucide Icons, PWA manifest.
- **Backend:** FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, JWT (`python-jose`), bcrypt (`passlib`).
- **Database:** PostgreSQL 16 (normalized relational schema with per-user data isolation).
- **AI Layer:** Modular Gemini REST integration inside `backend/app/api/routes/modules.py`, using `GEMINI_API_KEY` and Gemini text/image models.
- **Security:** Environment-based secrets, strict `user_id` scoping on all private queries, file type/size validation for uploads, and full account deletion cascading across user records.
