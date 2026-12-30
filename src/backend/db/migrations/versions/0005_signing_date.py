"""Keep the day a version was signed on where the reviewer is, since signed_at is in UTC.

Only adds a column. The trigger that freezes a published version compares the columns it knew when
it was made, so the new one gets its own. Versions signed before this have no day here.
"""

import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"


def upgrade() -> None:
    op.add_column("guide_versions", sa.Column("signed_on", sa.Date()))
    op.execute(
        "CREATE TRIGGER published_signing_date_is_frozen BEFORE UPDATE OF signed_on"
        " ON guide_versions WHEN OLD.state != 'draft' AND NEW.signed_on IS NOT OLD.signed_on"
        " BEGIN SELECT RAISE(ABORT, 'A published version cannot be edited'); END"
    )
