"""Add an independent AWS managed identity binding; preserve existing identities."""
from alembic import op
import sqlalchemy as sa
revision = '0043_cognito_identity'
down_revision = '0042_student_assignments'
branch_labels = None
depends_on = None


def upgrade():
    from app.core.migration_guards import add_column_if_absent
    add_column_if_absent('users', sa.Column('cognito_uid', sa.String(128), nullable=True))
    if 'ix_users_cognito_uid' not in {i['name'] for i in sa.inspect(op.get_bind()).get_indexes('users')}:
        op.create_index('ix_users_cognito_uid', 'users', ['cognito_uid'], unique=True)


def downgrade():
    if op.get_bind().execute(sa.text('SELECT count(*) FROM users WHERE cognito_uid IS NOT NULL')).scalar():
        raise RuntimeError('Preserve AWS identity bindings; roll back the app and retain this additive column.')
    op.drop_index('ix_users_cognito_uid', table_name='users')
    op.drop_column('users', 'cognito_uid')
