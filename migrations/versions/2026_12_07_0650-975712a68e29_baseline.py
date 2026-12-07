"""baseline

Revision ID: 975712a68e29
Revises:
Create Date: 2026-12-07 06:50:04.914442

"""

from collections.abc import Sequence

# revision identifiers, used by Alembic.
revision: str = "975712a68e29"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
