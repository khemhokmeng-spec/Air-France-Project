"""Add PostgreSQL storage for normalized collector records."""
from alembic import op
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "offers",
        sa.Column("id", sa.Integer(), primary_key=True),
        *(sa.Column(name, sa.Text(), nullable=False) for name in (
            "titre", "financeur", "type_aide", "date_limite", "resume",
            "eligibilite", "lien", "source", "date_maj")),
        sa.Column("pieces_requises", sa.JSON(), nullable=False),
        sa.Column("mots_cles", sa.JSON(), nullable=False),
        sa.UniqueConstraint("source", "titre", "financeur", "lien", name="uq_collected_offer"),
    )


def downgrade():
    op.drop_table("offers")
