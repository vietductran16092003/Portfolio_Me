"""Tạo hash mật khẩu cho ADMIN_PASSWORD_HASH.

Chạy:  docker compose run --rm backend python hash_password.py
"""
import getpass

from werkzeug.security import generate_password_hash

password = getpass.getpass("Mật khẩu chủ trang: ")
if not password:
    raise SystemExit("Mật khẩu không được để trống")
hashed = generate_password_hash(password)
print("\nDán dòng này vào file .env (ký tự $ đã được đổi thành $$ cho docker compose):\n")
print("ADMIN_PASSWORD_HASH=" + hashed.replace("$", "$$"))
