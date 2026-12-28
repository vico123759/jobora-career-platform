from logging.config import fileConfig
from sqlalchemy import create_engine, pool
from alembic import context
from app.core.config import build_engine_options, settings
from app.db.session import Base
import app.models.models  # noqa: F401

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def _get_url() -> str:
    return settings.resolved_database_url()


def run_migrations_offline():
    context.configure(
        url=_get_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():
    db_url = _get_url()
    opts = build_engine_options(db_url, settings)
    connectable = create_engine(
        db_url,
        poolclass=pool.NullPool,
        connect_args=opts["connect_args"],
    )
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
