"""Count the live guides of the public demo, by day and by visitor.

A visitor is a hash of their address with the salt of the day. Deleting a day deletes both.
"""

import sqlalchemy as sa
from alembic import op

revision = "0010"
down_revision = "0009"


def upgrade() -> None:
    op.create_table(
        "demo_days",
        sa.Column("day", sa.Date(), primary_key=True),
        sa.Column("salt", sa.String(32), nullable=False),
    )
    op.create_table(
        "live_guides",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "day", sa.Date(), sa.ForeignKey("demo_days.day", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("visitor", sa.String(64), nullable=False),
        sa.Column("state", sa.String(40), nullable=False),
    )
    op.create_index("ix_live_guides_day", "live_guides", ["day"])
