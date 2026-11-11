"""user accounts: users table, conversations.client_id -> user_id (PRD 2.1 SA A.6)

Conversations created under client_id are test data only and are deleted (messages and feedback cascade).

Revision ID: 0002
Revises: 0001
Create Date: 2026-11-11 16:45:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0002"
down_revision: str | Sequence[str] | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "users",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("username", sa.Text(), nullable=False),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_users")),
        sa.UniqueConstraint("username", name=op.f("uq_users_username")),
    )
    op.execute("DELETE FROM conversations")
    op.drop_index(op.f("ix_conversations_client_id"), table_name="conversations")
    op.drop_column("conversations", "client_id")
    op.add_column("conversations", sa.Column("user_id", sa.UUID(), nullable=False))
    op.create_index(op.f("ix_conversations_user_id"), "conversations", ["user_id"], unique=False)
    op.create_foreign_key(
        op.f("fk_conversations_user_id_users"), "conversations", "users", ["user_id"], ["id"], ondelete="CASCADE"
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.execute("DELETE FROM conversations")
    op.drop_constraint(op.f("fk_conversations_user_id_users"), "conversations", type_="foreignkey")
    op.drop_index(op.f("ix_conversations_user_id"), table_name="conversations")
    op.drop_column("conversations", "user_id")
    op.add_column("conversations", sa.Column("client_id", sa.UUID(), nullable=False))
    op.create_index(op.f("ix_conversations_client_id"), "conversations", ["client_id"], unique=False)
    op.drop_table("users")
