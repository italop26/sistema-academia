"""Convites de acesso ao portal do aluno."""

import sqlalchemy as sa
from alembic import op

revision = "20261130_01"
down_revision = "20261116_01"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "student_access_invitations",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "student_id",
            sa.String(36),
            sa.ForeignKey("students.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("token_hash", sa.String(64), nullable=False, unique=True),
        sa.Column(
            "created_by",
            sa.String(36),
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True)),
        sa.Column("revoked_at", sa.DateTime(timezone=True)),
    )
    op.create_index(
        "ix_student_access_invitations_student_id",
        "student_access_invitations",
        ["student_id"],
    )


def downgrade():
    op.drop_index(
        "ix_student_access_invitations_student_id", table_name="student_access_invitations"
    )
    op.drop_table("student_access_invitations")
