"""Add lease and heartbeat fields for recoverable ingestion workers."""
from alembic import op
import sqlalchemy as sa
from app.core.migration_guards import create_index_if_absent, add_column_if_absent

revision = "0032_background_job_leases"
down_revision = "0031_parent_material_shares"
branch_labels = None
depends_on = None


def upgrade() -> None:
    add_column_if_absent("background_jobs", sa.Column("lease_token", sa.String(length=80), nullable=True))
    add_column_if_absent("background_jobs", sa.Column("leased_at", sa.DateTime(timezone=True), nullable=True))
    add_column_if_absent("background_jobs", sa.Column("heartbeat_at", sa.DateTime(timezone=True), nullable=True))
    create_index_if_absent("ix_background_jobs_lease_token", "background_jobs", ["lease_token"])


def downgrade() -> None:
    op.drop_index("ix_background_jobs_lease_token", table_name="background_jobs")
    op.drop_column("background_jobs", "heartbeat_at")
    op.drop_column("background_jobs", "leased_at")
    op.drop_column("background_jobs", "lease_token")
