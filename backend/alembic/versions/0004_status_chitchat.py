"""messages.status accepts 'chitchat' (contract v2.1.0, PRD appendix D)

Downgrade fails (constraint check) while chitchat answers exist, instead of deleting them.

Revision ID: 0004
Revises: 0003
Create Date: 2026-11-18 10:00:00.000000

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0004"
down_revision: str | Sequence[str] | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _status_check(values: str) -> None:
    op.drop_constraint(op.f("ck_messages_status"), "messages", type_="check")
    op.create_check_constraint(op.f("ck_messages_status"), "messages", f"status IN ({values})")


def upgrade() -> None:
    """Upgrade schema."""
    _status_check("'answered', 'fallback', 'refused', 'chitchat'")


def downgrade() -> None:
    """Downgrade schema."""
    _status_check("'answered', 'fallback', 'refused'")
