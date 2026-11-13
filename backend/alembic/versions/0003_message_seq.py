"""messages.seq: insertion order for message history paging (S2 2.1)

A question and its answer can be created within the same microsecond, so `created_at` alone cannot order them.
Existing rows are numbered in (created_at, role) order, questions before answers.

Revision ID: 0003
Revises: 0002
Create Date: 2026-11-13 10:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0003"
down_revision: str | Sequence[str] | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column("messages", sa.Column("seq", sa.BigInteger(), nullable=True))
    op.execute(
        "UPDATE messages m SET seq = o.n FROM (SELECT id, row_number() OVER "
        "(ORDER BY created_at, CASE role WHEN 'user' THEN 0 ELSE 1 END, id) AS n FROM messages) o WHERE m.id = o.id"
    )
    op.alter_column("messages", "seq", nullable=False)
    op.execute("ALTER TABLE messages ALTER COLUMN seq ADD GENERATED ALWAYS AS IDENTITY")
    op.execute(
        "SELECT setval(pg_get_serial_sequence('messages', 'seq'), COALESCE(MAX(seq), 0) + 1, false) FROM messages"
    )
    op.create_unique_constraint(op.f("uq_messages_seq"), "messages", ["seq"])


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint(op.f("uq_messages_seq"), "messages", type_="unique")
    op.drop_column("messages", "seq")
