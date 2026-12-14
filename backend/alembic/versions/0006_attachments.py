"""attachments, attachment_chunks; messages.attachment_ids, messages.doc_check, mode 'doc_check'
(PRD appendix E.8, contract v2.3.0, DK1.3)

Existing messages get `attachment_ids = '{}'` and `doc_check = NULL`, as the API already returned them.

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-14 18:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0006"
down_revision: str | Sequence[str] | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "attachments",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("conversation_id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("idx", sa.SmallInteger(), nullable=False),
        sa.Column("filename", sa.Text(), nullable=False),
        sa.Column("media_type", sa.Text(), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column("pages", sa.SmallInteger(), nullable=True),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("confidence", sa.REAL(), nullable=True),
        sa.Column(
            "warnings", postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'::jsonb"), nullable=False
        ),
        sa.Column("error", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("sha256", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("status IN ('processing', 'ready', 'failed')", name=op.f("ck_attachments_status")),
        sa.ForeignKeyConstraint(
            ["conversation_id"],
            ["conversations.id"],
            name=op.f("fk_attachments_conversation_id_conversations"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name=op.f("fk_attachments_user_id_users"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_attachments")),
    )
    op.create_index(op.f("ix_attachments_conversation_id"), "attachments", ["conversation_id"], unique=False)
    op.create_index(op.f("ix_attachments_user_id"), "attachments", ["user_id"], unique=False)
    op.create_index(op.f("ix_attachments_expires_at"), "attachments", ["expires_at"], unique=False)
    op.create_table(
        "attachment_chunks",
        sa.Column("attachment_id", sa.UUID(), nullable=False),
        sa.Column("chunk_id", sa.Text(), nullable=False),
        sa.Column("page", sa.SmallInteger(), nullable=False),
        sa.Column("ord", sa.SmallInteger(), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("edited", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("confidence", sa.REAL(), nullable=True),
        sa.Column("bbox", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.ForeignKeyConstraint(
            ["attachment_id"],
            ["attachments.id"],
            name=op.f("fk_attachment_chunks_attachment_id_attachments"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("attachment_id", "chunk_id", name=op.f("pk_attachment_chunks")),
    )
    op.add_column(
        "messages",
        sa.Column(
            "attachment_ids", postgresql.ARRAY(sa.UUID()), server_default=sa.text("'{}'::uuid[]"), nullable=False
        ),
    )
    op.add_column("messages", sa.Column("doc_check", postgresql.JSONB(astext_type=sa.Text()), nullable=True))
    op.drop_constraint(op.f("ck_messages_mode"), "messages", type_="check")
    op.create_check_constraint(op.f("ck_messages_mode"), "messages", "mode IN ('lookup', 'case_analysis', 'doc_check')")


def downgrade() -> None:
    """Downgrade schema. doc_check answers are removed with their question (the old constraint rejects them)."""
    op.execute(
        "DELETE FROM messages WHERE id IN (SELECT reply_to FROM messages WHERE mode = 'doc_check') "
        "OR mode = 'doc_check'"
    )
    op.drop_constraint(op.f("ck_messages_mode"), "messages", type_="check")
    op.create_check_constraint(op.f("ck_messages_mode"), "messages", "mode IN ('lookup', 'case_analysis')")
    op.drop_column("messages", "doc_check")
    op.drop_column("messages", "attachment_ids")
    op.drop_table("attachment_chunks")
    op.drop_index(op.f("ix_attachments_expires_at"), table_name="attachments")
    op.drop_index(op.f("ix_attachments_user_id"), table_name="attachments")
    op.drop_index(op.f("ix_attachments_conversation_id"), table_name="attachments")
    op.drop_table("attachments")
