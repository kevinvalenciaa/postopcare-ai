"""Link each guide to the list of surgeries, and drop the table that held an older list.

The list is now in core/surgeries/surgeries.json. A guide is linked only if its name is on that
list exactly as it is spelled, and every other guide stays as it was. Only a column is added to
guides, so it keeps its trigger. That one covers the operation's name, so the link gets its own.
"""

import sqlalchemy as sa
from alembic import op

from core.surgeries import surely_named

revision = "0007"
down_revision = "0006"


def upgrade() -> None:
    op.add_column("guides", sa.Column("surgery_id", sa.String(80)))
    _link_guides_by_name()
    op.execute(
        "CREATE TRIGGER published_surgery_is_frozen BEFORE UPDATE OF surgery_id ON guides"
        " WHEN NEW.surgery_id IS NOT OLD.surgery_id AND EXISTS"
        " (SELECT 1 FROM guide_versions WHERE guide_id = OLD.id AND state != 'draft')"
        " BEGIN SELECT RAISE(ABORT, 'The surgery of a published guide cannot be edited'); END"
    )
    op.drop_table("procedures")


def _link_guides_by_name() -> None:
    guides = sa.table(
        "guides", sa.column("id"), sa.column("operation_name"), sa.column("surgery_id")
    )
    connection = op.get_bind()
    for guide in connection.execute(sa.select(guides.c.id, guides.c.operation_name)).all():
        surgery = surely_named(guide.operation_name)
        if surgery:
            connection.execute(
                guides.update().where(guides.c.id == guide.id).values(surgery_id=surgery.id)
            )
