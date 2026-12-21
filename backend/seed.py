"""Nạp nội dung ban đầu vào DB.

Chạy tay:  docker compose run --rm backend python seed.py [--reset]
  (không có --reset: chỉ nạp khi DB còn trống; có --reset: xoá hết nội dung rồi nạp lại)
"""
import argparse
import json

from app.db import run

DEFAULT_PATH = "/database/seed_content.json"


def load(path: str, reset: bool = False) -> int:
    """Trả về số mục đã chèn (0 nếu DB đã có dữ liệu và không reset)."""
    has_data = run("SELECT (SELECT count(*) FROM items) + (SELECT count(*) FROM site_info) AS n", fetch="one")["n"]
    if has_data and not reset:
        return 0
    with open(path, encoding="utf-8") as f:
        seed = json.load(f)
    run("DELETE FROM items", fetch="none")
    run("DELETE FROM site_info", fetch="none")
    run("INSERT INTO site_info (id, data) VALUES (1, %s::jsonb)", (json.dumps(seed["info"]),), fetch="none")
    count = 0
    for kind, items in seed["items"].items():
        for position, data in enumerate(items):
            run("INSERT INTO items (kind, position, data) VALUES (%s, %s, %s::jsonb)",
                (kind, position, json.dumps(data)), fetch="none")
            count += 1
    return count


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--reset", action="store_true")
    parser.add_argument("--path", default=DEFAULT_PATH)
    args = parser.parse_args()
    print("Đã nạp", load(args.path, args.reset), "mục")
