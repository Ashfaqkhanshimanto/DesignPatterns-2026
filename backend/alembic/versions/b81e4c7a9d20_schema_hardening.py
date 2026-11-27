"""schema hardening indexes

Revision ID: b81e4c7a9d20
Revises: d912e8c2c441
Create Date: 2026-11-26 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = 'b81e4c7a9d20'
down_revision: Union[str, Sequence[str], None] = 'd912e8c2c441'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add composite indexes for the live alert feed."""
    op.create_index(
        'ix_alerts_status_created_at',
        'alerts',
        ['status', 'created_at'],
        unique=False,
    )
    op.create_index(
        'ix_alerts_location_created_at',
        'alerts',
        ['location_id', 'created_at'],
        unique=False,
    )
    op.create_index(
        'ix_alerts_zone_created_at',
        'alerts',
        ['zone_id', 'created_at'],
        unique=False,
    )


def downgrade() -> None:
    """Remove the Phase 12 composite indexes."""
    op.drop_index('ix_alerts_zone_created_at', table_name='alerts')
    op.drop_index('ix_alerts_location_created_at', table_name='alerts')
    op.drop_index('ix_alerts_status_created_at', table_name='alerts')
