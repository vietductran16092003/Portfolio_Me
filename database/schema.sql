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

-- Theo dõi ứng tuyển (giai đoạn 2a). Chỉ chủ trang truy cập, không có route công khai.
CREATE TABLE IF NOT EXISTS applications (
    id           serial PRIMARY KEY,
    title        text NOT NULL,
    company      text NOT NULL DEFAULT '',
    link         text NOT NULL DEFAULT '',
    posted_date  date,
    deadline     date,
    applied_date date,
    status       text NOT NULL DEFAULT 'Đã lưu'
                 CHECK (status IN ('Đã lưu', 'Đã nộp', 'Đang xét', 'Phỏng vấn', 'Offer', 'Từ chối', 'Rút')),
    notes        text NOT NULL DEFAULT '',
    created_at   timestamptz NOT NULL DEFAULT now()
);

-- Mỗi lần đổi tình trạng ghi một dòng; old_status NULL nghĩa là lúc tạo.
CREATE TABLE IF NOT EXISTS application_status_history (
    id             serial PRIMARY KEY,
    application_id int NOT NULL REFERENCES applications(id) ON DELETE CASCADE,
    old_status     text,
    new_status     text NOT NULL,
    changed_at     timestamptz NOT NULL DEFAULT now(),
    source         text NOT NULL DEFAULT 'manual'
);

CREATE INDEX IF NOT EXISTS application_history_app_time ON application_status_history (application_id, changed_at);

-- Kho CV (giai đoạn 2b). File thật nằm trong UPLOAD_DIR/cv/<stored_name>; bảng này chỉ giữ thông tin.
CREATE TABLE IF NOT EXISTS cv_files (
    id          serial PRIMARY KEY,
    name        text NOT NULL,
    note        text NOT NULL DEFAULT '',
    kind        text NOT NULL CHECK (kind IN ('pdf', 'docx')),
    size        int NOT NULL,
    stored_name text NOT NULL UNIQUE,
    uploaded_at timestamptz NOT NULL DEFAULT now()
);

-- Xoá một CV thì job đang dùng nó về "chưa chọn", không xoá job.
ALTER TABLE applications ADD COLUMN IF NOT EXISTS cv_file_id int REFERENCES cv_files(id) ON DELETE SET NULL;
