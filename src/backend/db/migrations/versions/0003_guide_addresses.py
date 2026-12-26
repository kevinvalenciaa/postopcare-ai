"""Give each guide an id for its web address, and keep what stayed out of a pasted sheet.

Both only add a column, so the tables keep their triggers. The triggers on sources cover every
column, so what stayed out is frozen with the version too.
"""

import sqlalchemy as sa
from alembic import op

from db.random_ids import random_id

revision = "0003"
down_revision = "0002"


def upgrade() -> None:
    op.add_column("guides", sa.Column("public_id", sa.String(16)))
    op.add_column("sources", sa.Column("left_out", sa.JSON()))
    _give_older_guides_an_id()
    op.create_index("ix_guides_public_id", "guides", ["public_id"], unique=True)


def _give_older_guides_an_id() -> None:
    guides = sa.table("guides", sa.column("id"), sa.column("public_id"))
    connection = op.get_bind()
    for guide_id in connection.scalars(sa.select(guides.c.id)).all():
        connection.execute(
            guides.update().where(guides.c.id == guide_id).values(public_id=random_id())
        )
