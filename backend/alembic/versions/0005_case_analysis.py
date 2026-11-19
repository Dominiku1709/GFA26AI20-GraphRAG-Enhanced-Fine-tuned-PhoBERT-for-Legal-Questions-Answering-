"""messages: mode, case_analysis, ms_facts (PRD 9.1, contract v2.2.0, C3.1)

Existing assistant rows are lookup answers: mode = 'lookup'. User rows keep mode NULL.

Revision ID: 0005
Revises: 0004
Create Date: 2026-11-19 16:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0005"
down_revision: str | Sequence[str] | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column("messages", sa.Column("mode", sa.Text(), nullable=True))
    op.add_column("messages", sa.Column("case_analysis", postgresql.JSONB(astext_type=sa.Text()), nullable=True))
    op.add_column("messages", sa.Column("ms_facts", sa.REAL(), nullable=True))
    op.execute("UPDATE messages SET mode = 'lookup' WHERE role = 'assistant'")
    op.create_check_constraint(op.f("ck_messages_mode"), "messages", "mode IN ('lookup', 'case_analysis')")


def downgrade() -> None:
    """Downgrade schema. Case answers lose their structured part (the text stays in `content`)."""
    op.drop_constraint(op.f("ck_messages_mode"), "messages", type_="check")
    op.drop_column("messages", "ms_facts")
    op.drop_column("messages", "case_analysis")
    op.drop_column("messages", "mode")
