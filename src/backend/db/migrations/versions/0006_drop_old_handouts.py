"""Drop the tables of the handouts that an AI model wrote from general knowledge.

The app can no longer write one, and no link opened them any more. No guide refers to these tables.
"""

from alembic import op

revision = "0006"
down_revision = "0005"

# A table comes before the ones it refers to, or SQLite refuses to drop those.
OLD_TABLES = ("citations", "handout_sections", "handouts", "chunks", "documents")


def upgrade() -> None:
    for table in OLD_TABLES:
        op.drop_table(table)
