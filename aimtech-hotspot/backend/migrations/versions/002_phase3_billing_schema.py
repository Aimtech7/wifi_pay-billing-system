"""phase3_billing_schema

Revision ID: 002_phase3_billing_schema
Revises: 001_initial_schema
Create Date: 2026-08-14 13:55:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = '002_phase3_billing_schema'
down_revision: Union[str, None] = '001_initial_schema'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    # 1. Add fields to payments
    op.add_column('payments', sa.Column('merchant_request_id', sa.String(100), nullable=True))
    op.add_column('payments', sa.Column('idempotency_key', sa.String(100), nullable=True, unique=True))
    op.add_column('payments', sa.Column('provisioning_status', sa.String(30), nullable=False, server_default='NOT_PROVISIONED'))
    op.create_index('idx_payments_merchant_req', 'payments', ['merchant_request_id'])

    # 2. Add fields to subscriptions
    op.add_column('subscriptions', sa.Column('provisioning_status', sa.String(30), nullable=False, server_default='PROVISIONED'))

    # 3. Add fields to vouchers
    op.add_column('vouchers', sa.Column('batch_id', sa.String(50), nullable=True))
    op.add_column('vouchers', sa.Column('created_by_admin_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('admin_users.id', ondelete='SET NULL'), nullable=True))
    op.create_index('idx_vouchers_batch_id', 'vouchers', ['batch_id'])

    # 4. Add router_id to packages
    op.add_column('packages', sa.Column('router_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('routers.id', ondelete='SET NULL'), nullable=True))

    # 5. Create revenue_entries table
    op.create_table(
        'revenue_entries',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('payment_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('payments.id', ondelete='CASCADE'), nullable=False, unique=True),
        sa.Column('customer_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('customers.id', ondelete='SET NULL'), nullable=True),
        sa.Column('package_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('packages.id'), nullable=False),
        sa.Column('router_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('routers.id', ondelete='SET NULL'), nullable=True),
        sa.Column('amount', sa.Numeric(10, 2), nullable=False),
        sa.Column('currency', sa.String(10), nullable=False, server_default='KES'),
        sa.Column('source', sa.String(50), nullable=False, server_default='HOTSPOT_PACKAGE'),
        sa.Column('recognized_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False)
    )
    op.create_index('idx_revenue_recognized_at', 'revenue_entries', ['recognized_at'])
    op.create_index('idx_revenue_router_date', 'revenue_entries', ['router_id', 'recognized_at'])
    op.create_index('idx_revenue_package_date', 'revenue_entries', ['package_id', 'recognized_at'])

def downgrade() -> None:
    op.drop_table('revenue_entries')
    op.drop_column('packages', 'router_id')
    op.drop_index('idx_vouchers_batch_id', 'vouchers')
    op.drop_column('vouchers', 'created_by_admin_id')
    op.drop_column('vouchers', 'batch_id')
    op.drop_column('subscriptions', 'provisioning_status')
    op.drop_index('idx_payments_merchant_req', 'payments')
    op.drop_column('payments', 'provisioning_status')
    op.drop_column('payments', 'idempotency_key')
    op.drop_column('payments', 'merchant_request_id')
