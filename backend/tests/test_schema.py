import os

import psycopg
import pytest

from app.schema import apply_schema
from app.statuses import DEFAULT_STATUS, STATUSES

TEST_URL = os.environ["TEST_DATABASE_URL"]


def tables():
    with psycopg.connect(TEST_URL) as conn:
        rows = conn.execute("SELECT table_name FROM information_schema.tables WHERE table_schema = 'public'").fetchall()
    return {r[0] for r in rows}


def test_statuses_are_the_seven_from_the_spec():
    assert STATUSES == ("Đã lưu", "Đã nộp", "Đang xét", "Phỏng vấn", "Offer", "Từ chối", "Rút")
    assert DEFAULT_STATUS == "Đã lưu"


def test_apply_schema_creates_tables():
    with psycopg.connect(TEST_URL, autocommit=True) as conn:
        conn.execute("DROP TABLE IF EXISTS application_status_history, applications")
    assert "applications" not in tables()
    apply_schema(TEST_URL)
    assert {"applications", "application_status_history"} <= tables()


def test_apply_schema_is_idempotent():
    apply_schema(TEST_URL)
    apply_schema(TEST_URL)


@pytest.mark.parametrize("status", STATUSES)
def test_every_status_is_accepted_by_the_database(clean_db, status):
    with psycopg.connect(TEST_URL) as conn:
        conn.execute("INSERT INTO applications (title, status) VALUES ('x', %s)", (status,))


def test_unknown_status_rejected_by_the_database(clean_db):
    with psycopg.connect(TEST_URL) as conn, pytest.raises(psycopg.errors.CheckViolation):
        conn.execute("INSERT INTO applications (title, status) VALUES ('x', 'Lạ')")


def test_cascade_deletes_history(clean_db):
    with psycopg.connect(TEST_URL, autocommit=True) as conn:
        app_id = conn.execute("INSERT INTO applications (title) VALUES ('x') RETURNING id").fetchone()[0]
        conn.execute("INSERT INTO application_status_history (application_id, new_status) VALUES (%s, 'Đã lưu')", (app_id,))
        conn.execute("DELETE FROM applications WHERE id = %s", (app_id,))
        assert conn.execute("SELECT count(*) FROM application_status_history").fetchone()[0] == 0


def test_cv_files_table_and_fk_set_null(clean_db):
    with psycopg.connect(TEST_URL, autocommit=True) as conn:
        cv = conn.execute("INSERT INTO cv_files (name, kind, size, stored_name) VALUES ('CV', 'pdf', 1, 'abc') RETURNING id").fetchone()[0]
        app_id = conn.execute("INSERT INTO applications (title, cv_file_id) VALUES ('x', %s) RETURNING id", (cv,)).fetchone()[0]
        conn.execute("DELETE FROM cv_files WHERE id = %s", (cv,))
        assert conn.execute("SELECT cv_file_id FROM applications WHERE id = %s", (app_id,)).fetchone()[0] is None


def test_cv_kind_check(clean_db):
    with psycopg.connect(TEST_URL) as conn, pytest.raises(psycopg.errors.CheckViolation):
        conn.execute("INSERT INTO cv_files (name, kind, size, stored_name) VALUES ('CV', 'exe', 1, 'abc')")


def test_apply_schema_adds_cv_column_to_existing_applications():
    with psycopg.connect(TEST_URL, autocommit=True) as conn:
        conn.execute("ALTER TABLE applications DROP COLUMN IF EXISTS cv_file_id")
    apply_schema(TEST_URL)
    with psycopg.connect(TEST_URL) as conn:
        cols = {r[0] for r in conn.execute("SELECT column_name FROM information_schema.columns WHERE table_name = 'applications'")}
    assert "cv_file_id" in cols
