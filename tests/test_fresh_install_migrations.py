"""Exercise the real startup migration chain rather than metadata.create_all alone."""
import os
from pathlib import Path
import subprocess
import sys

from sqlalchemy import create_engine, inspect, text


def test_empty_database_upgrades_to_head_and_repeated_start_preserves_data(tmp_path):
    url = f"sqlite:///{tmp_path / 'fresh.db'}"
    env = {
        **os.environ,
        "DATABASE_URL": url,
        "ENVIRONMENT": "test",
        "AUTH_PROVIDER": "local",
        "EMAIL_DELIVERY_PROVIDER": "disabled",
    }

    def upgrade():
        result = subprocess.run(
            [sys.executable, "-m", "alembic", "upgrade", "head"],
            cwd=Path(__file__).resolve().parents[1], env=env,
            capture_output=True, text=True,
        )
        assert result.returncode == 0, result.stderr

    upgrade()
    engine = create_engine(url)
    schema = inspect(engine)
    assert {
        "upload_submissions", "ingestion_runs", "extraction_assets",
        "parent_material_shares", "upload_chunks", "parent_student_links",
        "student_assignments", "attempt_submissions",
    } <= set(schema.get_table_names())
    assert "lease_token" in {c["name"] for c in schema.get_columns("background_jobs")}
    assert "team_id" in {c["name"] for c in schema.get_columns("parent_student_links")}
    with engine.begin() as conn:
        revision = conn.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
        conn.execute(text("CREATE TABLE recovery_sentinel (value TEXT NOT NULL)"))
        conn.execute(text("INSERT INTO recovery_sentinel VALUES ('preserve')"))
    assert revision == "0043_cognito_identity"
    assert 'cognito_uid' in {c['name'] for c in schema.get_columns('users')}
    upgrade()
    with engine.connect() as conn:
        assert conn.execute(text("SELECT value FROM recovery_sentinel")).scalar_one() == "preserve"
    engine.dispose()
