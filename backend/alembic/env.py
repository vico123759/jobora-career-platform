from logging.config import fileConfig
from sqlalchemy import create_engine, inspect, pool, text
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
        version_table="alembic_version",
        version_table_num_length=128,
    )
    with context.begin_transaction():
        context.run_migrations()


def _ensure_postgresql_version_column_length(connection) -> None:
    if connection.dialect.name != "postgresql":
        return

    if not inspect(connection).has_table("alembic_version"):
        # Fresh database: Alembic would create this as VARCHAR(32), too short
        # for our revision ids, so create it first.
        connection.execute(
            text(
                "CREATE TABLE alembic_version ("
                "version_num VARCHAR(128) NOT NULL, "
                "CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num))"
            )
        )
    else:
        connection.execute(
            text(
                "ALTER TABLE alembic_version "
                "ALTER COLUMN version_num TYPE VARCHAR(128)"
            )
        )
    connection.commit()


def run_migrations_online():
    db_url = _get_url()
    opts = build_engine_options(db_url, settings)
    connectable = create_engine(
        db_url,
        poolclass=pool.NullPool,
        connect_args=opts["connect_args"],
    )
    with connectable.connect() as connection:
        _ensure_postgresql_version_column_length(connection)
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
            version_table="alembic_version",
            version_table_num_length=128,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
