from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from app.core.config import build_engine_options, settings

DATABASE_URL = settings.resolved_database_url()
engine = create_engine(DATABASE_URL, **build_engine_options(DATABASE_URL, settings))
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
