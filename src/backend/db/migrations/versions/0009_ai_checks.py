"""Keep what an AI model found when it checked a guide, and which model and prompt did.

Only adds a column, so the table keeps its triggers. The one that freezes a published version
compares the columns it knew when it was made, so the new column gets its own.
"""

import sqlalchemy as sa
from alembic import op

revision = "0009"
down_revision = "0008"


def upgrade() -> None:
    op.add_column("guide_versions", sa.Column("ai_check", sa.JSON()))
    op.execute(
        "CREATE TRIGGER published_ai_check_is_frozen BEFORE UPDATE OF ai_check"
        " ON guide_versions WHEN OLD.state != 'draft' AND NEW.ai_check IS NOT OLD.ai_check"
        " BEGIN SELECT RAISE(ABORT, 'A published version cannot be edited'); END"
    )
