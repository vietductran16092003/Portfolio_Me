-- Cấu trúc cơ sở dữ liệu (toàn bộ nằm trong file này, không dùng công cụ migration).
-- Muốn thêm bảng/cột: sửa file này; với DB đã chạy, chạy tay lệnh ALTER tương ứng.

-- Thông tin chung của trang (một dòng duy nhất, id = 1).
CREATE TABLE IF NOT EXISTS site_info (
    id   int PRIMARY KEY CHECK (id = 1),
    data jsonb NOT NULL DEFAULT '{}'
);

-- Mọi mục nội dung: vị trí ứng tuyển, dự án, kinh nghiệm, học vấn.
-- Mỗi ô chữ trong data có dạng {"vi": "...", "en": "..."}.
CREATE TABLE IF NOT EXISTS items (
    id       serial PRIMARY KEY,
    kind     text NOT NULL CHECK (kind IN ('direction', 'intern_project', 'project', 'experience', 'education')),
    position int  NOT NULL,
    data     jsonb NOT NULL
);

CREATE INDEX IF NOT EXISTS items_kind_position ON items (kind, position);
