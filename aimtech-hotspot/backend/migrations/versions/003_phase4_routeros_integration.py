"""phase4_routeros_integration

Revision ID: 003_phase4_routeros_integration
Revises: 002_phase3_billing_schema
Create Date: 2026-08-14 15:45:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = '003_phase4_routeros_integration'
down_revision: Union[str, None] = '002_phase3_billing_schema'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    # Add RouterOS integration columns to routers table
    op.add_column('routers', sa.Column('management_ip', sa.String(100), nullable=True))
    op.add_column('routers', sa.Column('management_port', sa.Integer(), nullable=False, server_default='8728'))
    op.add_column('routers', sa.Column('api_protocol', sa.String(20), nullable=False, server_default='REST'))
    op.add_column('routers', sa.Column('api_username', sa.String(100), nullable=True))
    op.add_column('routers', sa.Column('encrypted_api_password', sa.String(500), nullable=True))
    op.add_column('routers', sa.Column('wireguard_ip', sa.String(50), nullable=True))
    op.add_column('routers', sa.Column('api_secret', sa.String(255), nullable=True))
    op.add_column('routers', sa.Column('last_seen', sa.DateTime(timezone=True), nullable=True))
    op.add_column('routers', sa.Column('ros_version', sa.String(50), nullable=True))
    op.add_column('routers', sa.Column('cpu_load', sa.Integer(), nullable=True))
    op.add_column('routers', sa.Column('memory_usage', sa.Integer(), nullable=True))
    op.add_column('routers', sa.Column('uptime', sa.String(50), nullable=True))
    op.add_column('routers', sa.Column('total_hotspot_users', sa.Integer(), nullable=False, server_default='0'))

def downgrade() -> None:
    op.drop_column('routers', 'total_hotspot_users')
    op.drop_column('routers', 'uptime')
    op.drop_column('routers', 'memory_usage')
    op.drop_column('routers', 'cpu_load')
    op.drop_column('routers', 'ros_version')
    op.drop_column('routers', 'last_seen')
    op.drop_column('routers', 'api_secret')
    op.drop_column('routers', 'wireguard_ip')
    op.drop_column('routers', 'encrypted_api_password')
    op.drop_column('routers', 'api_username')
    op.drop_column('routers', 'api_protocol')
    op.drop_column('routers', 'management_port')
    op.drop_column('routers', 'management_ip')
