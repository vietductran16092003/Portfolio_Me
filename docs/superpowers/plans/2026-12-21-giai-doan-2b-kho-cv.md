# Giai đoạn 2b — Kho CV — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Chủ trang tải lên, tải về, sửa tên/ghi chú và xoá các bản CV, và chọn bản CV đã dùng cho từng lần ứng tuyển.

**Architecture:** File CV nằm trong thư mục `UPLOAD_DIR/cv/` (cùng volume `uploads` với ảnh chân dung), bảng `cv_files` giữ thông tin. Một blueprint `routes/cv.py` (SQL thuần, cần đăng nhập). Bảng `applications` thêm cột `cv_file_id`. Trang JS thuần `/admin/cv.html`, và trang theo dõi thêm ô chọn CV.

**Tech Stack:** Như giai đoạn 1–2a (Flask, psycopg 3, PostgreSQL 16, pytest, nginx, HTML/JS thuần, Docker Compose).

**Spec:** `docs/superpowers/specs/2026-12-21-giai-doan-2b-kho-cv-design.md`

**Thiết lập:** làm trên nhánh mới `giai-doan-2b` cắt từ `main`; commit đầu của nhánh là hai file docs (spec và plan này).

## Global Constraints

- Flask + `psycopg` SQL thuần, không ORM, không công cụ migration; cấu trúc DB trong `database/schema.sql` chỉ dùng `CREATE ... IF NOT EXISTS` / `ADD COLUMN IF NOT EXISTS` (chạy lại nhiều lần được, áp lúc khởi động bởi `apply_schema`).
- Frontend HTML + JS thuần, không npm; dữ liệu vào DOM bằng `textContent`/`.value`. Giao diện tiếng Việt.
- Mọi route CV dưới `/api/admin/cv`, trả 401 khi chưa đăng nhập; **không** có route công khai tới CV.
- Chỉ nhận PDF và `.docx`, nhận diện bằng nội dung file; tối đa **5 MB** mỗi file (5 × 1024 × 1024 byte). `name` bắt buộc không rỗng, tối đa 100 ký tự; `note` tối đa 1000 ký tự.
- `kind` là `"pdf"` hoặc `"docx"`. Tên file thật trên đĩa là `stored_name` ngẫu nhiên, **không bao giờ** lấy từ tên người dùng gửi.
- Thứ tự an toàn: tải lên → ghi file trước, rồi ghi DB (DB lỗi thì xoá file vừa ghi); xoá → xoá dòng DB trước, rồi xoá file.
- Xoá CV không xoá job: `applications.cv_file_id` về `NULL` (`ON DELETE SET NULL`).
- Ngoài phạm vi: xem trước, phiên bản cũ, đọc nội dung CV (giai đoạn 3).
- Chạy test: `docker compose run --rm backend pytest -q`.

## Review Focus

1. Chưa đăng nhập gọi mọi route CV (kể cả tải về một id không tồn tại) → 401 (Task 2).
2. File giả: đuôi `.pdf` nhưng nội dung là chữ thường, file `.xlsx` hay zip bất kỳ đổi đuôi `.docx`, file rỗng, quá 5 MB, không gửi `file` → 400, không bao giờ 500 và không để lại file rác (Task 1, 2).
3. Tên file tải về: `name` chứa `/`, `..`, `"`, xuống dòng, ký tự tiếng Việt, rất dài → header `Content-Disposition` vẫn hợp lệ, không thoát khỏi thư mục, không chèn header (Task 1, 2).
4. `cv_file_id` của job: id không tồn tại, chuỗi, số âm, `true` → 400 chứ không 500; xoá CV thì job về `null`; id trống/`null` là bỏ chọn (Task 3).
5. NUL hoặc surrogate lẻ trong `name`/`note` → 400 (Task 1); hai lần xoá cùng một CV → lần hai 404 và không lỗi dù file đã mất (Task 2).

---

## Cấu trúc file

```
database/schema.sql                    thêm cv_files, thêm cột applications.cv_file_id
backend/app/storage.py                 thêm cv_dir()
backend/app/cvfiles.py                 sniff_cv_kind(), safe_download_name(), validate_cv_meta()
backend/app/routes/cv.py               API kho CV
backend/app/routes/applications.py     cv_file_id (kiểm tra, trả về, lưu)
backend/app/validate.py                validate_application nhận cv_file_id
backend/app/__init__.py                đăng ký blueprint cv
backend/tests/conftest.py              TRUNCATE thêm cv_files; fixture dọn thư mục cv
backend/tests/test_cvfiles.py  test_cv.py  test_applications_cv.py
frontend/nginx.conf                    client_max_body_size 6m cho /api/admin/cv
frontend/admin/cv.html  frontend/js/cv.js
frontend/admin/applications.html  frontend/js/applications.js   ô chọn CV, cột CV
frontend/admin/index.html              liên kết "Kho CV"
frontend/css/admin.css                 kiểu mới nếu cần
README.md                              ghi chú giai đoạn 2b
```

Dữ liệu `cv_files`: `id serial PK`, `name text NOT NULL`, `note text NOT NULL DEFAULT ''`, `kind text NOT NULL CHECK (kind IN ('pdf','docx'))`, `size int NOT NULL`, `stored_name text NOT NULL UNIQUE`, `uploaded_at timestamptz NOT NULL DEFAULT now()`.

Một CV trong JSON: `{id, name, note, kind, size, uploaded_at}` (`uploaded_at` là chuỗi ISO; **không** trả `stored_name`).

---

### Task 1: Bảng, lưu trữ và các hàm kiểm tra file CV

**Files:**
- Modify: `database/schema.sql`, `backend/app/storage.py`, `backend/tests/conftest.py` (`clean_db` TRUNCATE thêm `cv_files`; fixture dọn thư mục `UPLOAD_DIR/cv` trước mỗi test dùng `clean_db`)
- Create: `backend/app/cvfiles.py`
- Test: `backend/tests/test_cvfiles.py`, mở rộng `backend/tests/test_schema.py`

**Interfaces:**
- Produces: `cv_dir() -> pathlib.Path` (`UPLOAD_DIR/cv`); `sniff_cv_kind(data: bytes) -> str | None` (`"pdf"` nếu bắt đầu bằng `%PDF-`; `"docx"` nếu là zip hợp lệ có mục `word/document.xml`; còn lại `None`, kể cả zip hỏng — không bao giờ ném ngoại lệ); `safe_download_name(name: str, kind: str) -> str` (bỏ ký tự điều khiển, `/ \ " ; :` và dấu chấm đầu, gộp khoảng trắng, cắt tối đa 80 ký tự, rỗng thì `"CV"`, thêm `.pdf` hoặc `.docx` đúng `kind`; trả chuỗi Unicode, tầng route mã hoá header); `validate_cv_meta(data: dict, *, creating: bool) -> list[str]` (`name` chuỗi không rỗng sau `strip()` bắt buộc khi `creating`, tối đa 100; `note` chuỗi tối đa 1000; cả hai không chứa NUL hay surrogate lẻ; khoá nào có mặt mới được kiểm tra khi không `creating`).
- `schema.sql`: `CREATE TABLE IF NOT EXISTS cv_files (...)` (theo mục "Dữ liệu") đặt **trước** `ALTER TABLE applications ADD COLUMN IF NOT EXISTS cv_file_id int REFERENCES cv_files(id) ON DELETE SET NULL` (đặt ở cuối file).

- [ ] **Step 1: Viết test**
  `test_cvfiles.py`: `test_sniff_pdf` (`b"%PDF-1.7 ..."` → `pdf`); `test_sniff_real_docx` (dựng một zip bằng `zipfile` trong bộ nhớ có `word/document.xml` → `docx`); `test_sniff_rejects_other_zip` (zip có `xl/workbook.xml` → `None`); `test_sniff_rejects_garbage` (`b""`, `b"hello"`, `b"PK\x03\x04broken"`, nội dung PDF bị cắt còn `%PDF` → `None`); `test_safe_download_name` tham số hoá: `"CV DevOps"`+`pdf` → `"CV DevOps.pdf"`; `"../../etc/passwd"` → không chứa `/`, `..` ở đầu hay `\`; `'a"b\r\nSet-Cookie: x'` → không chứa `"`, `\r`, `\n`; `"   "` → `"CV.docx"` với `docx`; `"Đức"*100` → độ dài không quá 80 + đuôi; `validate_cv_meta`: hợp lệ tối thiểu, `name` thiếu/rỗng/số/NUL/surrogate lẻ/101 ký tự, `note` 1001 ký tự hoặc không phải chuỗi → có lỗi và không ném ngoại lệ; sửa một phần (`creating=False`, `{"note":"x"}`) hợp lệ.
  `test_schema.py` thêm: `test_cv_files_table_and_fk_set_null` (xoá một `cv_files` thì `applications.cv_file_id` của job dùng nó thành NULL) và `test_apply_schema_adds_cv_column_to_existing_applications` (DROP cột `cv_file_id` rồi `apply_schema` → cột có lại).
- [ ] **Step 2:** `docker compose run --rm backend pytest tests/test_cvfiles.py tests/test_schema.py -q` → Expected: FAIL (thiếu module/bảng).
- [ ] **Step 3: Cài đặt** theo Interfaces (`zipfile.ZipFile(io.BytesIO(data))` bọc `try/except (zipfile.BadZipFile, ...)`; dùng lại ý `_storable` của `validate.py` bằng cách import hàm đó thay vì viết lại).
- [ ] **Step 4:** chạy cả bộ test → Expected: PASS (204 test cũ + mới).
- [ ] **Step 5: Commit** — `git commit -m "feat: bảng kho CV, nhận diện và làm sạch file CV"`

---

### Task 2: API kho CV

**Files:**
- Create: `backend/app/routes/cv.py`
- Modify: `backend/app/__init__.py` (đăng ký blueprint), `frontend/nginx.conf`
- Test: `backend/tests/test_cv.py`

**Interfaces:**
- Consumes: `login_required`, `run`, `transaction`, `cv_dir`, `sniff_cv_kind`, `safe_download_name`, `validate_cv_meta`.
- Produces: blueprint `bp` tiền tố `/api/admin/cv`: `GET ""` (danh sách mới tải nhất trước), `POST ""` (multipart: `file` bắt buộc, `name` mặc định là tên file bỏ đuôi, `note`; → `{"id": int}`), `PUT "/<int:id>"` (JSON `name`/`note`, trả CV đã cập nhật; 404 nếu không có), `DELETE "/<int:id>"` (404 nếu không có), `GET "/<int:id>/download"` (`send_file` với `as_attachment=True`, `download_name=safe_download_name(...)`, mimetype đúng `kind`; 404 nếu dòng DB hoặc file không còn). `MAX_BYTES = 5 * 1024 * 1024`. Route POST nâng giới hạn thân request của riêng nó lên 6 MB (`request.max_content_length`) vì cấu hình chung là 3 MB; nginx thêm `location /api/admin/cv { client_max_body_size 6m; proxy_pass ... }` cùng cấu hình proxy như `/api/`. Hàm nội bộ `_serialize(row: dict) -> dict` (không có `stored_name`).

- [ ] **Step 1: Viết test**
  - `test_all_routes_require_login` (GET/POST `…/cv`, PUT/DELETE `…/cv/1`, GET `…/cv/999/download` → 401, kể cả POST không có JSON thì vẫn chấp nhận 401 hoặc 415 như phiên bản hiện tại — ghi rõ trong test rằng multipart POST chưa đăng nhập phải ra 401).
  - `test_upload_pdf_then_list_and_download`: tải PDF nhỏ với `name="CV DevOps"`, `note="bản tiếng Việt"` → 200; `GET` thấy `kind="pdf"`, `size` đúng, không có `stored_name`; tải về có đúng nội dung byte, `Content-Disposition` chứa `attachment` và `CV DevOps.pdf`, mimetype `application/pdf`.
  - `test_upload_docx` (zip hợp lệ) → `kind="docx"`, mimetype `application/vnd.openxmlformats-officedocument.wordprocessingml.document`.
  - `test_default_name_from_filename`: không gửi `name`, file `cv-ban-1.pdf` → `name == "cv-ban-1"`.
  - `test_fake_files_rejected_and_nothing_left_on_disk`: tham số hoá (`.pdf` chứa chữ thường, zip `xlsx` đặt tên `.docx`, file rỗng, zip hỏng) → 400 có `errors`; `GET` rỗng; thư mục `cv` không có file.
  - `test_missing_file_400`, `test_too_big_400` (5 MB + 1 byte PDF → 400 với thông báo tiếng Việt, không có file), `test_exactly_max_size_ok` (đúng 5 MB).
  - `test_bad_meta_400_never_500` (`name` NUL, surrogate `"\ud800"`, 101 ký tự; `note` 1001 ký tự) cho cả POST và PUT.
  - `test_download_name_is_sanitized`: `name='../x"\r\nSet-Cookie: a=b'` → tải về được, header không chứa xuống dòng thừa/`Set-Cookie` mới, không có `/`.
  - `test_put_updates_name_note_only`; `test_put_unknown_404`.
  - `test_delete_removes_row_and_file`; `test_delete_twice_second_is_404`; `test_download_when_file_missing_404` (xoá file tay rồi tải).
  - `test_db_failure_after_write_removes_file`: patch `run`/`transaction` trong `routes.cv` để ném lỗi khi INSERT → thư mục `cv` rỗng.
  - `test_public_cannot_download` (client chưa đăng nhập `GET …/download` → 401; `GET /cv/…`, `/uploads/…` không tồn tại → 404).
- [ ] **Step 2:** chạy → FAIL; **Step 3:** cài blueprint + nginx; **Step 4:** chạy cả bộ test → PASS.
- [ ] **Step 5: Commit** — `git commit -m "feat: API kho CV (tải lên, danh sách, sửa, xoá, tải về)"`

---

### Task 3: Gắn CV vào ứng tuyển

**Files:**
- Modify: `backend/app/validate.py`, `backend/app/routes/applications.py`
- Test: `backend/tests/test_applications_cv.py`; cập nhật tập khoá trong `test_item_shape` của `backend/tests/test_applications.py` (thêm `cv_file_id`)

**Interfaces:**
- Consumes: bảng `cv_files`.
- Produces: application JSON có thêm `cv_file_id: int | null`. `validate_application`/`clean_application` nhận khoá `cv_file_id`: `None` hoặc `""` là bỏ chọn (lưu `None`); còn lại phải là số nguyên dương (`bool`, chuỗi, số thực, số âm, `0` bị từ chối). Route `POST` và `PUT` kiểm tra thêm CV có tồn tại, không thì 400 `{"errors": ["CV không tồn tại"]}` (không để lỗi khoá ngoại thành 500).

- [ ] **Step 1: Viết test** — `test_create_with_cv`; `test_update_sets_and_clears_cv` (`PUT {"cv_file_id": id}` rồi `""` và `null` → `None`); `test_bad_cv_id_400` tham số hoá (`999999`, `"abc"`, `-1`, `0`, `True`, `1.5`, `[1]`) cho POST và PUT, không đổi dữ liệu; `test_delete_cv_nulls_job_reference_but_keeps_job` (xoá CV qua API, job còn, `cv_file_id` là `None`); `test_partial_put_without_cv_key_keeps_cv`; `test_cv_status_change_keeps_cv` (đổi tình trạng không động tới `cv_file_id`).
- [ ] **Step 2:** chạy → FAIL; **Step 3:** cài (thêm `cv_file_id` vào `COLUMNS`, `clean_application`, kiểm tra tồn tại trước INSERT/UPDATE); **Step 4:** chạy cả bộ test → PASS.
- [ ] **Step 5: Commit** — `git commit -m "feat: chọn CV cho từng lần ứng tuyển"`

---

### Task 4: Giao diện kho CV và ô chọn CV

**Files:**
- Create: `frontend/admin/cv.html`, `frontend/js/cv.js`
- Modify: `frontend/admin/applications.html`, `frontend/js/applications.js`, `frontend/admin/index.html` (liên kết `Kho CV`), `frontend/css/admin.css`

**Interfaces:**
- Consumes: `api(method, path, body)` từ `js/api.js` cho JSON; **upload dùng `fetch` với `FormData`** (không đặt `Content-Type`, như `admin.js` đang làm cho ảnh; 401 chuyển về `/login.html`), các route Task 2–3.
- Trang `cv.html`: thanh trên (`← Quản lý nội dung`, `Theo dõi ứng tuyển`, Đăng xuất); khung tải lên (chọn file, ô Tên, ô Ghi chú, nút `Tải lên`); bảng cột `Tên, Ghi chú, Loại, Dung lượng, Ngày tải`, mỗi dòng có nút `Tải về` (liên kết tới `/api/admin/cv/<id>/download`), `Sửa` (đổi tên/ghi chú tại chỗ rồi `Lưu`), `Xoá` (hỏi xác nhận, nêu rằng các job đang dùng CV này sẽ về "chưa chọn").
- Hàm: `fmtSize(bytes: number): string` (`"1,2 MB"`, `"340 KB"`), `fmtDate(iso)` như trang theo dõi.
- Trang theo dõi: form sửa job có ô chọn `CV đã dùng` (`— chưa chọn —` + các CV theo tên), nạp từ `GET /api/admin/cv`; `save()` gửi `cv_file_id` (`""` khi bỏ chọn); bảng có thêm cột `CV` hiện tên CV (hoặc `—`); nếu danh sách CV không tải được thì ô chọn chỉ còn "chưa chọn" và hiện thông báo, trang vẫn dùng được.

- [ ] **Step 1: Dựng trang và JS** (mọi dữ liệu vào DOM bằng `textContent`/`.value`).
- [ ] **Step 2: Đặt mật khẩu thử tạm** như Task 5 của giai đoạn 2a (hash cho mật khẩu ngẫu nhiên trong `.env`, `docker compose up -d --force-recreate backend`); **cuối task phải xoá mật khẩu thử và đặt lại `ADMIN_PASSWORD_HASH=` rỗng**.
- [ ] **Step 3: Kiểm tra bằng trình duyệt** — Expected: chưa đăng nhập mở `/admin/cv.html` → về `/login.html`; tải lên một PDF thật nhỏ và một `.docx` thật → hiện trong bảng đúng loại và dung lượng; tải về nhận được file đúng nội dung; file `.txt` đổi đuôi `.pdf` bị báo lỗi, không vào danh sách; chọn CV cho một job và bảng theo dõi hiện tên CV; sửa tên CV thì bảng theo dõi hiện tên mới sau khi tải lại; xoá CV (xác nhận) → job còn và cột CV là `—`; tên CV `<script>…` hiện thành chữ; console không lỗi ngoài các lỗi 400/401 cố ý; dọn dữ liệu thử.
- [ ] **Step 4: Commit** — `git commit -m "feat: trang kho CV và chọn CV khi theo dõi ứng tuyển"`

---

### Task 5: README và kiểm tra cuối

**Files:** Modify: `README.md`

- [ ] **Step 1:** thêm mục "Kho CV": đường dẫn `/admin/cv.html`, chỉ nhận PDF và `.docx` tối đa 5 MB, file nằm trong volume `uploads` (thư mục `cv/`) nên **sao lưu volume `uploads` cùng DB**, xoá CV thì job về chưa chọn, không có phiên bản cũ, không công khai. Sửa dòng cũ nhắc "thêm cột" cho khớp (cột `cv_file_id` đã thêm bằng `ADD COLUMN IF NOT EXISTS`), và bỏ "theo dõi ứng tuyển" khỏi danh sách giai đoạn sau nếu còn.
- [ ] **Step 2:** `docker compose run --rm backend pytest -q` → Expected: tất cả PASS.
- [ ] **Step 3: Khởi động sạch** — `docker compose down -v && docker compose up -d --build`, nạp seed, `\dt` có `cv_files`, `/api/health` ok. Rồi trên DB **đã có dữ liệu cũ** (không `down -v`): `docker compose up -d --build backend` và kiểm tra `\d applications` có cột `cv_file_id`.
- [ ] **Step 4: Rà bí mật** — `.env` không nằm trong `git ls-files`, `ADMIN_PASSWORD_HASH` rỗng; không có file CV nào trong `git status`.
- [ ] **Step 5: Commit** — `git commit -m "docs: README giai đoạn 2b"`
