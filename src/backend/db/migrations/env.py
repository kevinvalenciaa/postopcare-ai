"""Run by Alembic for every migration command."""

from alembic import context

from db.models import Base, get_engine

# db.models.migrate passes an engine. The alembic command line does not.
engine = context.config.attributes.get("engine") or get_engine()

with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata, transactional_ddl=True)
    with context.begin_transaction():
        # Python's SQLite driver doesn't open a transaction for CREATE or DROP by
        # itself, so without this a failed migration would be left half applied.
        connection.exec_driver_sql("BEGIN IMMEDIATE")
        context.run_migrations()
