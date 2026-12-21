"""Áp database/schema.sql lên DB đang chạy. File chỉ dùng CREATE ... IF NOT EXISTS nên chạy lại nhiều lần được."""
import os
import pathlib

import psycopg


def apply_schema(url: str | None = None, path: str | None = None) -> None:
    url = url or os.environ["DATABASE_URL"]
    sql = pathlib.Path(path or os.environ.get("SCHEMA_PATH", "/database/schema.sql")).read_text(encoding="utf-8")
    with psycopg.connect(url, autocommit=True) as conn:
        conn.execute(sql)
