"""Keep what a reviewer decided without changing a line. An edit also keeps which line it is about
and, if the line was added, how it was added.

Adds a table and two columns, so no table is rebuilt and all keep their triggers. The new table
gets the same triggers as a version's other content: once the version is published, it is frozen.
"""

import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"


def upgrade() -> None:
    # Written out, because Alembic can't add a column with a foreign key to a SQLite table.
    op.execute("ALTER TABLE statement_edits ADD COLUMN statement_id INTEGER REFERENCES statements")
    op.add_column("statement_edits", sa.Column("added_as", sa.JSON()))
    op.create_table(
        "review_decisions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("version_id", sa.Integer(), sa.ForeignKey("guide_versions.id"), nullable=False),
        sa.Column("key", sa.Text(), nullable=False),
        sa.Column("choice", sa.String(40), nullable=False),
        sa.Column("about", sa.Text(), nullable=False),
        sa.Column("decided_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("version_id", "key"),
    )
    op.create_index("ix_review_decisions_version_id", "review_decisions", ["version_id"])
    _freeze_when_published("review_decisions")


def _freeze_when_published(table: str) -> None:
    old, new = _is_published("OLD"), _is_published("NEW")
    for change, is_refused in {"INSERT": new, "DELETE": old, "UPDATE": f"{old} OR {new}"}.items():
        op.execute(
            f"CREATE TRIGGER {table}_{change.lower()} BEFORE {change} ON {table} WHEN {is_refused}"
            f" BEGIN SELECT RAISE(ABORT, 'A published version cannot be edited: {table}'); END"
        )


def _is_published(row: str) -> str:
    return f"EXISTS (SELECT 1 FROM guide_versions WHERE id = {row}.version_id AND state != 'draft')"
