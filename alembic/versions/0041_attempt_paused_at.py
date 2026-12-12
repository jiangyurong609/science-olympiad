"""Let a student pause a practice attempt's clock.

An attempt's deadline was `started_at + duration`, a wall clock that kept running after
"Save & Exit". A student who worked 10-25 minutes of a 50-minute test and came back the next
day found the old attempt graded as `deadline_expired` and a blank one in its place — saved
answers that could never be resumed. `paused_at` records when the clock stopped; resuming moves
the deadline forward by the time spent paused, so the student gets back exactly the time left.

Nullable with no backfill: NULL means "running", which is what every existing attempt is.
"""
from alembic import op
import sqlalchemy as sa

from app.core.migration_guards import add_column_if_absent

revision = "0041_attempt_paused_at"
down_revision = "0040_lesson_disposition_version"
branch_labels = None
depends_on = None


def upgrade() -> None:
    add_column_if_absent("attempts", sa.Column("paused_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("attempts") as batch:
        batch.drop_column("paused_at")
