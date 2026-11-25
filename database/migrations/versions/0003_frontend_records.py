"""Persist project uploads, analysis snapshots and offer discovery dates."""
from alembic import op
import sqlalchemy as sa

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade():
    # Historical discovery dates are unavailable; existing rows use migration day.
    op.add_column("offers", sa.Column("date_ajout", sa.Date(), nullable=False,
                                     server_default=sa.func.current_date()))
    op.create_table(
        "project_documents",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id"), nullable=False),
        sa.Column("filename", sa.Text(), nullable=False),
        sa.Column("content_type", sa.String(255)),
        sa.Column("content", sa.LargeBinary(), nullable=False),
        sa.Column("extracted_text", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.current_timestamp()),
    )
    op.create_index("ix_project_documents_project_id", "project_documents", ["project_id"])
    op.create_table(
        "project_analyses",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("document_id", sa.Integer(), sa.ForeignKey("project_documents.id"), nullable=False),
        sa.Column("method", sa.String(100), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.current_timestamp()),
    )
    op.create_index("ix_project_analyses_document_id", "project_analyses", ["document_id"])
    op.create_table(
        "analysis_results",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("analysis_id", sa.Integer(), sa.ForeignKey("project_analyses.id"), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("funder", sa.Text(), nullable=False),
        sa.Column("source_url", sa.Text(), nullable=False),
        sa.Column("deadline", sa.Date()),
        sa.Column("matched_keywords", sa.JSON(), nullable=False),
        sa.Column("missing_keywords", sa.JSON(), nullable=False),
        sa.UniqueConstraint("analysis_id", "position", name="uq_analysis_result_position"),
        sa.CheckConstraint("position >= 0", name="ck_analysis_result_position"),
    )
    op.create_index("ix_analysis_results_analysis_id", "analysis_results", ["analysis_id"])


def downgrade():
    op.drop_table("analysis_results")
    op.drop_table("project_analyses")
    op.drop_table("project_documents")
    op.drop_column("offers", "date_ajout")
