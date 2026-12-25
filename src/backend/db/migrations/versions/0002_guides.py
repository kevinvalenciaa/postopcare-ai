"""Guides, their versions, and the rules on changing them.

The rules live in the database, as checks and triggers, so they hold for every
caller, bulk updates and raw SQL included.

Rebuilding one of these tables drops its triggers without a warning. SQLite needs
a rebuild for most changes other than adding a column, so a migration that does
one has to create the triggers again. tests/test_guide_versions.py catches it.
"""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"

CHANGED_BY_WITHDRAWAL = {"state", "withdrawn_by", "withdrawn_at"}

STATE_CHECKS = {
    "only_drafts_have_no_link": "(state = 'draft') = (patient_slug IS NULL)",
    "only_drafts_are_unsigned": (
        "(state = 'draft') = (signed_by_name IS NULL) AND (state = 'draft') = (signed_at IS NULL)"
    ),
    "approved_needs_an_approver": (
        "state = 'withdrawn' OR (state = 'approved') = (approver_id IS NOT NULL)"
    ),
    "approver_has_a_role": "approver_id IS NULL OR signed_by_role IS NOT NULL",
    "published_needs_phone_numbers": (
        "state = 'draft'"
        " OR (coalesce(daytime_phone, '') != '' AND coalesce(after_hours_phone, '') != '')"
    ),
    "withdrawal_is_recorded": (
        "(state = 'withdrawn') = (withdrawn_by IS NOT NULL)"
        " AND (state = 'withdrawn') = (withdrawn_at IS NOT NULL)"
    ),
}

ALLOWED_STATE_CHANGE = (
    "NEW.state = OLD.state"
    " OR (OLD.state = 'draft' AND NEW.state IN ('demo', 'approved'))"
    " OR (OLD.state IN ('demo', 'approved') AND NEW.state = 'withdrawn')"
)


def upgrade() -> None:
    if op.get_bind().dialect.name != "sqlite":
        raise NotImplementedError("Rewrite the guide triggers before using another database.")
    versions = _create_tables()
    _create_version_triggers(versions)
    for table in ("sources", "statements", "statement_edits"):
        _create_content_triggers(table)


def _create_tables() -> sa.Table:
    op.create_table(
        "approvers",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("role", sa.String(200), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_table(
        "guides",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("operation_name", sa.String(200), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    versions = op.create_table(
        "guide_versions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("guide_id", sa.Integer(), sa.ForeignKey("guides.id"), nullable=False),
        sa.Column("number", sa.Integer(), nullable=False),
        sa.Column(
            "state",
            _one_of("version_state", "draft", "demo", "approved", "withdrawn"),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("model_version", sa.String(80)),
        sa.Column("prompt_version", sa.String(80)),
        sa.Column("daytime_phone", sa.String(40)),
        sa.Column("after_hours_phone", sa.String(40)),
        sa.Column("patient_slug", sa.String(16), unique=True),
        sa.Column("approver_id", sa.Integer(), sa.ForeignKey("approvers.id")),
        sa.Column("signed_by_name", sa.String(200)),
        sa.Column("signed_by_role", sa.String(200)),
        sa.Column("signed_at", sa.DateTime()),
        sa.Column("withdrawn_by", sa.String(200)),
        sa.Column("withdrawn_at", sa.DateTime()),
        sa.UniqueConstraint("guide_id", "number"),
        *(sa.CheckConstraint(rule, name=name) for name, rule in STATE_CHECKS.items()),
    )
    op.create_table(
        "sources",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("version_id", sa.Integer(), sa.ForeignKey("guide_versions.id"), nullable=False),
        sa.Column("publisher", sa.String(200), nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("url", sa.Text()),
        sa.Column("licence", sa.String(80), nullable=False),
        sa.Column("credit", sa.Text(), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("fetched_on", sa.Date(), nullable=False),
        sa.Column("last_reviewed_on", sa.Date()),
        sa.Column("review_due_on", sa.Date()),
        sa.UniqueConstraint("id", "version_id"),
    )
    op.create_index("ix_sources_version_id", "sources", ["version_id"])
    op.create_table(
        "statements",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("version_id", sa.Integer(), sa.ForeignKey("guide_versions.id"), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("section", sa.String(80), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column(
            "action_level",
            _one_of("action_level", "call_911", "call_clinic", "normal", "none"),
            nullable=False,
        ),
        sa.Column("first_day", sa.Integer()),
        sa.Column("last_day", sa.Integer()),
        sa.Column(
            "origin",
            _one_of("origin", "clinic", "source", "clinician", "fixed_list"),
            nullable=False,
        ),
        sa.Column("source_id", sa.Integer()),
        sa.Column("quote", sa.Text()),
        sa.Column("numbers", sa.JSON(), nullable=False),
        sa.Column("option", sa.String(40)),
        sa.ForeignKeyConstraint(["source_id", "version_id"], ["sources.id", "sources.version_id"]),
    )
    op.create_index("ix_statements_version_id", "statements", ["version_id"])
    op.create_table(
        "statement_edits",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("version_id", sa.Integer(), sa.ForeignKey("guide_versions.id"), nullable=False),
        sa.Column("before", sa.JSON()),
        sa.Column("after", sa.JSON()),
        sa.Column("edited_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_statement_edits_version_id", "statement_edits", ["version_id"])
    return versions


def _one_of(name: str, *values: str) -> sa.Enum:
    return sa.Enum(*values, name=name, native_enum=False, create_constraint=True)


def _create_version_triggers(versions: sa.Table) -> None:
    frozen = [
        column.name for column in versions.columns if column.name not in CHANGED_BY_WITHDRAWAL
    ]
    old_values = ", ".join(f"OLD.{name}" for name in frozen)
    new_values = ", ".join(f"NEW.{name}" for name in frozen)
    only_the_state_changes = f"(NEW.state != OLD.state AND ({new_values}) IS ({old_values}))"
    _refuse(
        "new_version_is_a_draft",
        "INSERT ON guide_versions",
        when="NEW.state != 'draft'",
        because="A new version must start as a draft",
    )
    _refuse(
        "version_state_order",
        "UPDATE ON guide_versions",
        when=f"NOT ({ALLOWED_STATE_CHANGE})",
        because="A version cannot make this change of state",
    )
    _refuse(
        "published_version_is_frozen",
        "UPDATE ON guide_versions",
        when=f"OLD.state != 'draft' AND NOT {only_the_state_changes}",
        because="A published version cannot be edited",
    )
    _refuse(
        "published_version_is_kept",
        "DELETE ON guide_versions",
        when="OLD.state != 'draft'",
        because="A published version cannot be deleted",
    )
    _refuse(
        "published_operation_is_frozen",
        "UPDATE OF operation_name ON guides",
        when="EXISTS (SELECT 1 FROM guide_versions WHERE guide_id = OLD.id AND state != 'draft')",
        because="The operation of a published guide cannot be edited",
    )


def _create_content_triggers(table: str) -> None:
    because = f"A published version cannot be edited: {table}"
    _refuse(f"{table}_insert", f"INSERT ON {table}", _is_published("NEW"), because)
    _refuse(f"{table}_delete", f"DELETE ON {table}", _is_published("OLD"), because)
    _refuse(
        f"{table}_update",
        f"UPDATE ON {table}",
        f"{_is_published('OLD')} OR {_is_published('NEW')}",
        because,
    )


def _is_published(row: str) -> str:
    return f"EXISTS (SELECT 1 FROM guide_versions WHERE id = {row}.version_id AND state != 'draft')"


def _refuse(name: str, change: str, when: str, because: str) -> None:
    op.execute(
        f"CREATE TRIGGER {name} BEFORE {change} WHEN {when}"
        f" BEGIN SELECT RAISE(ABORT, '{because}'); END"
    )
