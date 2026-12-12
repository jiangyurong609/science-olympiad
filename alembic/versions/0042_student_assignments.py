"""Add private individual assignments without altering any existing work.

App rollback is safe with this additive table left in place. Downgrade refuses to discard
assignments; retire their exams instead. An empty test installation may drop the table.
"""
from alembic import op
import sqlalchemy as sa

revision = "0042_student_assignments"
down_revision = "0041_attempt_paused_at"
branch_labels = None
depends_on = None


def upgrade():
    if sa.inspect(op.get_bind()).has_table('student_assignments'):
        return
    op.create_table('student_assignments',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('student_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('exam_id', sa.Integer(), sa.ForeignKey('exams.id'), nullable=False, unique=True),
        sa.Column('event_id', sa.Integer(), sa.ForeignKey('events.id'), nullable=False),
        sa.Column('created_by_user_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('request_key', sa.String(80), nullable=False, unique=True),
        sa.Column('instructions', sa.Text(), nullable=False),
        sa.Column('due_at', sa.DateTime(timezone=True)),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False))
    op.create_index('ix_student_assignments_student_id', 'student_assignments', ['student_id'])
    op.create_index('ix_student_assignments_event_id', 'student_assignments', ['event_id'])


def downgrade():
    if op.get_bind().execute(sa.text('SELECT count(*) FROM student_assignments')).scalar():
        raise RuntimeError('Preserve student assignments: roll back the app without dropping this additive table.')
    op.drop_table('student_assignments')
