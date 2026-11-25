"""Aulas experimentais e confirmações simuladas persistentes."""

import sqlalchemy as sa
from alembic import op

revision = "20261116_01"
down_revision = "20261112_03"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "trial_classes",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "student_id",
            sa.String(36),
            sa.ForeignKey("students.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ends_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("schedule_version", sa.Integer(), nullable=False),
        sa.Column("request_key", sa.String(36), nullable=False, unique=True),
        sa.Column("request_fingerprint", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("ends_at > starts_at", name="interval"),
        sa.CheckConstraint("version >= 1 AND schedule_version >= 1", name="versions"),
        sa.CheckConstraint(
            "status IN ('agendada', 'confirmada', 'realizada', 'cancelada', 'faltou')",
            name="status",
        ),
    )
    op.create_index(
        "ix_trial_classes_schedule", "trial_classes", ["starts_at", "ends_at", "status"]
    )
    op.create_table(
        "trial_messages",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "trial_id",
            sa.String(36),
            sa.ForeignKey("trial_classes.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("schedule_version", sa.Integer(), nullable=False),
        sa.Column("due_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("sent_at", sa.DateTime(timezone=True)),
        sa.Column("receipt", sa.String(80)),
        sa.Column("message", sa.String(500)),
        sa.UniqueConstraint("trial_id", "schedule_version", name="uq_trial_message_schedule"),
        sa.CheckConstraint("status IN ('pending', 'sent', 'suppressed', 'failed')", name="status"),
        sa.CheckConstraint("attempts >= 0 AND attempts <= 3", name="attempts"),
    )
    op.create_index("ix_trial_messages_due", "trial_messages", ["status", "due_at"])


def downgrade():
    if op.get_bind().scalar(sa.text("SELECT count(*) FROM trial_classes")):
        raise RuntimeError("Downgrade bloqueado: preserve o histórico de aulas experimentais.")
    op.drop_table("trial_messages")
    op.drop_table("trial_classes")
