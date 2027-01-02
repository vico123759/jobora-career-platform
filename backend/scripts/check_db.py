"""Validate DATABASE_URL, optionally run Alembic migrations, and check if `users` exists."""
import argparse
import subprocess
import sys
from pathlib import Path

from sqlalchemy import inspect

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.db.session import engine  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify Jobora DB connection and schema.")
    parser.add_argument("--migrate", action="store_true", help="Run `alembic upgrade head` before checking.")
    args = parser.parse_args()

    if args.migrate:
        res = subprocess.run(["alembic", "upgrade", "head"], cwd=str(BACKEND_DIR), check=False)
        if res.returncode != 0:
            return res.returncode

    exists = inspect(engine).has_table("users")
    print(exists)
    return 0 if exists else 1


if __name__ == "__main__":
    raise SystemExit(main())
