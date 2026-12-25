"""The tables the app created before it had migrations."""

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None


def upgrade() -> None:
    made_before_migrations = sa.inspect(op.get_bind()).has_table("procedures")
    if made_before_migrations:
        return

    op.create_table(
        "procedures",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("slug", sa.String(80), nullable=False),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("specialty", sa.String(80), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("common_aliases", sa.JSON()),
    )
    op.create_index("ix_procedures_slug", "procedures", ["slug"], unique=True)
    op.create_index("ix_procedures_specialty", "procedures", ["specialty"])

    op.create_table(
        "documents",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("source_type", sa.String(20), nullable=False),
        sa.Column("source_id", sa.String(255), nullable=False),
        sa.Column("title", sa.Text()),
        sa.Column("authors", sa.JSON()),
        sa.Column("journal", sa.String(255)),
        sa.Column("pub_date", sa.String(40)),
        sa.Column("raw_text", sa.Text()),
        sa.Column("fetched_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_documents_source_id", "documents", ["source_id"])
    op.create_index("ix_documents_source_type", "documents", ["source_type"])

    op.create_table(
        "chunks",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("document_id", sa.Integer(), sa.ForeignKey("documents.id"), nullable=False),
        sa.Column("chunk_index", sa.Integer(), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("char_start", sa.Integer(), nullable=False),
        sa.Column("char_end", sa.Integer(), nullable=False),
        sa.Column("embedding_id", sa.String(120)),
    )
    op.create_index("ix_chunks_document_id", "chunks", ["document_id"])
    op.create_index("idx_chunk_document_index", "chunks", ["document_id", "chunk_index"])

    op.create_table(
        "handouts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("procedure_id", sa.Integer(), sa.ForeignKey("procedures.id"), nullable=False),
        sa.Column("slug", sa.String(16), nullable=False),
        sa.Column("generated_at", sa.DateTime(), nullable=False),
        sa.Column("model_version", sa.String(80)),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("published", sa.Boolean(), nullable=False),
    )
    op.create_index("ix_handouts_procedure_id", "handouts", ["procedure_id"])
    op.create_index("ix_handouts_slug", "handouts", ["slug"], unique=True)

    op.create_table(
        "handout_sections",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("handout_id", sa.Integer(), sa.ForeignKey("handouts.id"), nullable=False),
        sa.Column("section_name", sa.String(80), nullable=False),
        sa.Column("body_md", sa.Text(), nullable=False),
        sa.Column("body_html", sa.Text()),
        sa.Column("readability_grade", sa.Float()),
        sa.Column("readability_ease", sa.Float()),
    )
    op.create_index("ix_handout_sections_handout_id", "handout_sections", ["handout_id"])

    op.create_table(
        "citations",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("section_id", sa.Integer(), sa.ForeignKey("handout_sections.id"), nullable=False),
        sa.Column("document_id", sa.Integer(), sa.ForeignKey("documents.id"), nullable=False),
        sa.Column("inline_number", sa.Integer(), nullable=False),
        sa.Column("snippet", sa.Text()),
        sa.Column("verification_score", sa.Float()),
        sa.Column("verified_at", sa.DateTime()),
    )
    op.create_index("ix_citations_document_id", "citations", ["document_id"])
    op.create_index("ix_citations_section_id", "citations", ["section_id"])
