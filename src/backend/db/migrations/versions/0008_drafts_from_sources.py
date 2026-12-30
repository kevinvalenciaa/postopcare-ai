"""Keep how a guide was drafted from published pages, and which of its lines a reviewer confirmed.

Only adds columns, so the tables keep their triggers. The ones on review_decisions cover every
column. The one that freezes a published version compares the columns it knew when it was made, so
the new column gets its own.
"""

import sqlalchemy as sa
from alembic import op

revision = "0008"
down_revision = "0007"


def upgrade() -> None:
    op.add_column("guide_versions", sa.Column("drafting", sa.JSON()))
    op.execute(
        "CREATE TRIGGER published_drafting_is_frozen BEFORE UPDATE OF drafting"
        " ON guide_versions WHEN OLD.state != 'draft' AND NEW.drafting IS NOT OLD.drafting"
        " BEGIN SELECT RAISE(ABORT, 'A published version cannot be edited'); END"
    )
    op.add_column("review_decisions", sa.Column("confirmed_lines", sa.JSON()))
