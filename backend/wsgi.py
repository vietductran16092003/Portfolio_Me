from app import create_app
from app.schema import apply_schema

app = create_app()
apply_schema(app.config["DATABASE_URL"])  # tạo bảng mới nếu DB đã có từ trước
