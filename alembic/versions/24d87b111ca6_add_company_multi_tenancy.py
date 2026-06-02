"""add_company_multi_tenancy

Revision ID: 24d87b111ca6
Revises: 2c22db4493f9
Create Date: 2026-05-28 11:45:08.865981

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '24d87b111ca6'
down_revision: Union[str, Sequence[str], None] = '2c22db4493f9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Drop constraints/indexes from the half-baked migration
    op.drop_constraint('user_tenant_id_fkey', 'user', type_='foreignkey')
    op.drop_index('ix_user_tenant_id', table_name='user')
    
    # 2. Drop the unused columns from user
    op.drop_column('user', 'tenant_id')
    op.drop_column('user', 'is_tenant_admin')
    op.drop_column('user', 'system_role')
    
    # 3. Drop all the half-baked tables
    op.drop_table('user_role')
    op.drop_table('role_permission')
    op.drop_table('role')
    op.drop_table('permission')
    op.drop_table('tenant')
    
    # 4. Create the new company table
    op.create_table('company',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('email', sa.String(), nullable=False),
        sa.Column('hashed_password', sa.String(), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_company_email'), 'company', ['email'], unique=True)
    
    # 5. Add company_id to user as nullable first
    op.add_column('user', sa.Column('company_id', sa.String(length=36), nullable=True))
    
    # 6. Insert a default company for existing users so we don't break non-null constraint
    import uuid
    default_company_id = str(uuid.uuid4())
    op.execute(
        f"INSERT INTO company (id, name, email, hashed_password, is_active, created_at) "
        f"VALUES ('{default_company_id}', 'Default Company', 'admin@defaultcompany.com', "
        f"'dummy_hash', True, now())"
    )
    op.execute(f"UPDATE \"user\" SET company_id = '{default_company_id}' WHERE company_id IS NULL")
    
    # 7. Make company_id non-nullable now that all rows have it
    op.alter_column('user', 'company_id', nullable=False)
    op.create_index(op.f('ix_user_company_id'), 'user', ['company_id'], unique=False)
    op.create_foreign_key('user_company_id_fkey', 'user', 'company', ['company_id'], ['id'], ondelete='CASCADE')


def downgrade() -> None:
    # 1. Revert new additions
    op.drop_constraint('user_company_id_fkey', 'user', type_='foreignkey')
    op.drop_index(op.f('ix_user_company_id'), table_name='user')
    op.drop_column('user', 'company_id')
    op.drop_index(op.f('ix_company_email'), table_name='company')
    op.drop_table('company')
    
    # 2. Re-create the half-baked tables
    op.create_table('tenant',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('domain', sa.String(length=255), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('domain')
    )
    op.create_table('permission',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('description', sa.String(length=255), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('name')
    )
    op.create_table('role',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('description', sa.String(length=255), nullable=True),
        sa.Column('tenant_id', sa.String(length=36), nullable=True),
        sa.ForeignKeyConstraint(['tenant_id'], ['tenant.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_table('role_permission',
        sa.Column('role_id', sa.String(length=36), nullable=False),
        sa.Column('permission_id', sa.String(length=36), nullable=False),
        sa.ForeignKeyConstraint(['permission_id'], ['permission.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['role_id'], ['role.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('role_id', 'permission_id')
    )
    op.create_table('user_role',
        sa.Column('user_id', sa.String(length=36), nullable=False),
        sa.Column('role_id', sa.String(length=36), nullable=False),
        sa.ForeignKeyConstraint(['role_id'], ['role.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('user_id', 'role_id')
    )
    
    # 3. Add back the old columns to user
    op.add_column('user', sa.Column('tenant_id', sa.String(length=36), nullable=True))
    op.add_column('user', sa.Column('is_tenant_admin', sa.Boolean(), nullable=False, server_default=sa.text('false')))
    op.add_column('user', sa.Column('system_role', sa.String(length=50), nullable=False, server_default='user'))
    op.create_index(op.f('ix_user_tenant_id'), 'user', ['tenant_id'], unique=False)
    op.create_foreign_key('user_tenant_id_fkey', 'user', 'tenant', ['tenant_id'], ['id'], ondelete='SET NULL')

