"""add booking payment proof

Revision ID: 7c1f9a2b4d10
Revises: 91f128989fed
Create Date: 2026-12-03 10:12:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '7c1f9a2b4d10'
down_revision: Union[str, Sequence[str], None] = '91f128989fed'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('bookings', sa.Column('payment_proof_filename', sa.String(length=64), nullable=True))
    op.add_column('bookings', sa.Column('payment_proof_content_type', sa.String(length=64), nullable=True))
    op.add_column('bookings', sa.Column('payment_proof_uploaded_at', sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('bookings', 'payment_proof_uploaded_at')
    op.drop_column('bookings', 'payment_proof_content_type')
    op.drop_column('bookings', 'payment_proof_filename')
