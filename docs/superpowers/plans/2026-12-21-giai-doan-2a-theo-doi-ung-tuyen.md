# Giai đoạn 2a — Theo dõi ứng tuyển — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Chủ trang ghi lại các nơi đã ứng tuyển (tên job, ngày đăng, hạn nộp, ngày nộp, tình trạng), đổi tình trạng có lưu lịch sử, và xem danh sách có lọc, sắp xếp, cảnh báo hạn nộp.

**Architecture:** Hai bảng SQL thật (`applications`, `application_status_history`) vì cần lọc và sắp xếp theo ngày. Một blueprint Flask `routes/applications.py` (SQL thuần, mọi route cần đăng nhập) và một trang JS thuần `/admin/applications.html`. Server tính trạng thái hạn nộp theo giờ Việt Nam. Bảng mới được áp cho DB đang chạy bằng `apply_schema()` mỗi lần backend khởi động (`CREATE TABLE IF NOT EXISTS`).

**Tech Stack:** Như giai đoạn 1: Python 3.12, Flask, psycopg 3, pytest, PostgreSQL 16, nginx, HTML/JS thuần, Docker Compose. Thêm gói `tzdata` (cho `zoneinfo` trong image slim).

**Spec:** `docs/superpowers/specs/2026-12-21-giai-doan-2a-theo-doi-ung-tuyen-design.md` (nằm trong `docs/superpowers/specs/2026-12-21-portfolio-design.md`, mục 5–6).

**Thiết lập:** làm trên nhánh mới `giai-doan-2a` cắt từ `main`; commit đầu tiên của nhánh là hai file docs (spec 2a và plan này).

## Global Constraints

- Flask + `psycopg` SQL thuần; **không** SQLAlchemy, **không** công cụ migration. Cấu trúc DB nằm trong `database/schema.sql`.
- Frontend: HTML + JS thuần, **không** npm, không build. Dùng `textContent`/`.value`, không `innerHTML` với dữ liệu.
- Mọi route theo dõi ứng tuyển nằm dưới `/api/admin/applications` và trả 401 khi chưa đăng nhập. Không route công khai nào đụng tới dữ liệu này. Giao diện tiếng Việt.
- Tình trạng hợp lệ, đúng chữ này: `Đã lưu`, `Đã nộp`, `Đang xét`, `Phỏng vấn`, `Offer`, `Từ chối`, `Rút`. Mặc định khi tạo: `Đã lưu`.
- Ngày dạng `YYYY-MM-DD`, được để trống. `link` rỗng hoặc bắt đầu `http://` hoặc `https://`. `title` không rỗng.
- Đổi tình trạng luôn ghi lịch sử (`source = 'manual'`). Đổi sang `Đã nộp` mà ngày nộp trống thì tự điền ngày hôm nay (múi giờ `Asia/Ho_Chi_Minh`), không ghi đè ngày nộp đã có.
- Hạn nộp trong vòng 3 ngày (kể cả hôm nay) và tình trạng `Đã lưu` → cảnh báo `soon`; hạn đã qua và `Đã lưu` → `overdue`; còn lại không cảnh báo.
- Ngoài phạm vi: kho CV và cột bản CV (2b), jobfit (3), email (4).
- Chạy test: `docker compose run --rm backend pytest -q`.

## Review Focus

1. Chưa đăng nhập gọi bất kỳ route nào (kể cả `history` của id không tồn tại) → 401 (Task 3, 4).
2. Dữ liệu sai kiểu hoặc sai giá trị: tiêu đề/công ty không phải chuỗi, ngày `2026-02-30` hoặc `31/12/2026`, link `javascript:`, tình trạng lạ → luôn 400, không bao giờ 500 (Task 2, 3).
3. Đổi tình trạng ghi đúng một dòng lịch sử; đặt lại đúng tình trạng hiện tại không ghi gì; tự điền ngày nộp không ghi đè ngày nộp có sẵn (Task 4).
4. Cảnh báo hạn: hôm nay và +3 ngày là `soon`, +4 ngày không, hôm qua là `overdue`, không có hạn thì không; chỉ khi `Đã lưu`; ngày hôm nay tính theo giờ Việt Nam (17:30 UTC ngày 31/12 đã là 01/01) (Task 1, 3).
5. Xoá một job xoá luôn lịch sử; sắp xếp theo hạn nộp đặt job không có hạn xuống cuối; tiêu đề chứa `<script>` hiện thành chữ chứ không chạy (Task 3, 5).

---

## Cấu trúc file

```
database/schema.sql                       thêm 2 bảng (CREATE TABLE IF NOT EXISTS)
backend/requirements.txt                  thêm tzdata
backend/wsgi.py                           gọi apply_schema khi khởi động
backend/app/schema.py                     apply_schema()
backend/app/statuses.py                   STATUSES, DEFAULT_STATUS
backend/app/dates.py                      today_vn(), deadline_state()
backend/app/validate.py                   thêm validate_application()
backend/app/routes/applications.py        toàn bộ API theo dõi ứng tuyển
backend/app/__init__.py                   đăng ký blueprint
backend/tests/conftest.py                 TRUNCATE thêm 2 bảng
backend/tests/test_schema.py  test_dates.py  test_validate_application.py
backend/tests/test_applications.py  test_application_status.py
frontend/admin/applications.html          trang theo dõi
frontend/js/applications.js               logic trang
frontend/css/admin.css                    kiểu bảng, cảnh báo
frontend/admin/index.html                 thêm liên kết sang trang theo dõi
README.md                                 ghi chú giai đoạn 2a
```

Dữ liệu:
- `applications`: `id serial PK`, `title text NOT NULL`, `company text NOT NULL DEFAULT ''`, `link text NOT NULL DEFAULT ''`, `posted_date date`, `deadline date`, `applied_date date`, `status text NOT NULL DEFAULT 'Đã lưu'` (có `CHECK` đúng 7 giá trị), `notes text NOT NULL DEFAULT ''`, `created_at timestamptz NOT NULL DEFAULT now()`.
- `application_status_history`: `id serial PK`, `application_id int NOT NULL REFERENCES applications(id) ON DELETE CASCADE`, `old_status text` (NULL khi tạo), `new_status text NOT NULL`, `changed_at timestamptz NOT NULL DEFAULT now()`, `source text NOT NULL DEFAULT 'manual'`; chỉ mục `(application_id, changed_at)`.

Một "application" trong JSON: `{id, title, company, link, posted_date, deadline, applied_date, status, notes, created_at, deadline_state}`; ngày là chuỗi `YYYY-MM-DD` hoặc `null`; `created_at` là chuỗi ISO; `deadline_state` là `"soon" | "overdue" | null`.

---

### Task 1: Bảng mới, áp schema khi khởi động, ngày giờ Việt Nam

**Files:**
- Create: `backend/app/schema.py`, `backend/app/statuses.py`, `backend/app/dates.py`
- Modify: `database/schema.sql`, `backend/requirements.txt` (thêm `tzdata`), `backend/wsgi.py`, `backend/tests/conftest.py` (`clean_db` TRUNCATE thêm `applications, application_status_history`, dùng `CASCADE`)
- Test: `backend/tests/test_schema.py`, `backend/tests/test_dates.py`

**Interfaces:**
- Produces: `STATUSES: tuple[str, ...]` (7 giá trị đúng thứ tự trong Global Constraints), `DEFAULT_STATUS = "Đã lưu"`; `apply_schema(url: str | None = None, path: str | None = None) -> None` (mặc định `DATABASE_URL` và `SCHEMA_PATH` hoặc `/database/schema.sql`; chạy nguyên file bằng một kết nối `autocommit=True`, như `conftest` đang làm; chạy lại nhiều lần không lỗi); `today_vn(now: datetime | None = None) -> date` (`now` là datetime có múi giờ, mặc định giờ hiện tại UTC); `deadline_state(deadline: date | None, status: str, today: date) -> str | None`.
- `wsgi.py`: sau `create_app()` gọi `apply_schema(app.config["DATABASE_URL"])`.

- [ ] **Step 1: Viết test**
  `test_schema.py`: `test_apply_schema_creates_tables`: DROP hai bảng mới rồi `apply_schema(TEST_URL)` → cả hai có trong `information_schema.tables`; `test_apply_schema_is_idempotent`: gọi hai lần không lỗi; `test_status_check_constraint_matches_statuses`: chèn `status='Lạ'` vào `applications` bị DB từ chối, mỗi giá trị trong `STATUSES` được chấp nhận; `test_cascade_deletes_history`: xoá một application thì dòng lịch sử của nó cũng mất.
  `test_dates.py`: `test_today_vn_uses_vietnam_timezone`: `today_vn(datetime(2026,12,31,17,30,tzinfo=timezone.utc)) == date(2027,1,1)` và `today_vn(datetime(2026,12,31,16,59,tzinfo=timezone.utc)) == date(2026,12,31)`; `test_deadline_state` tham số hoá với `today = date(2026,12,20)`, status `Đã lưu`: hạn 20/12 → `soon`, 23/12 → `soon`, 24/12 → `None`, 19/12 → `overdue`, `None` → `None`; cùng hạn 20/12 nhưng status `Đã nộp`, `Từ chối` → `None`.
- [ ] **Step 2:** `docker compose run --rm backend pytest tests/test_schema.py tests/test_dates.py -q` → Expected: FAIL (thiếu module).
- [ ] **Step 3: Cài đặt** thêm hai bảng vào `schema.sql` theo mục "Dữ liệu" (`CREATE ... IF NOT EXISTS`); cài `statuses.py`, `schema.py`, `dates.py` theo chữ ký (`zoneinfo.ZoneInfo("Asia/Ho_Chi_Minh")`; `deadline_state` trả `"overdue"` khi `deadline < today`, `"soon"` khi `0 <= (deadline - today).days <= 3`, chỉ khi `status == DEFAULT_STATUS`); sửa `wsgi.py`, `requirements.txt`, `conftest.py`.
- [ ] **Step 4:** chạy cả bộ test → Expected: PASS (75 test cũ + test mới).
- [ ] **Step 5: Áp cho DB đang chạy** — `docker compose up -d --build`, rồi `docker compose exec -T db psql -U portfolio -d portfolio -c "\dt"` → Expected: có `applications` và `application_status_history` dù DB được tạo từ trước.
- [ ] **Step 6: Commit** — `git commit -m "feat: bảng theo dõi ứng tuyển, áp schema khi khởi động, ngày giờ Việt Nam"`

---

### Task 2: Kiểm tra dữ liệu ứng tuyển

**Files:**
- Modify: `backend/app/validate.py`
- Test: `backend/tests/test_validate_application.py`

**Interfaces:**
- Consumes: `STATUSES`.
- Produces: `validate_application(data, *, creating: bool = False) -> list[str]` (danh sách lỗi tiếng Việt, rỗng = hợp lệ) và `clean_application(data: dict) -> dict` (trả bản đã chuẩn hoá: chuỗi được `strip()`, ngày rỗng `""` thành `None`, chỉ giữ các khoá `title, company, link, posted_date, deadline, applied_date, notes` và, khi có, `status`). Quy tắc: `data` phải là dict; `title`, `company`, `link`, `notes` nếu có phải là chuỗi (kể cả `None` không được cho `title`); `title` sau `strip()` không rỗng khi `creating=True` hoặc khi khoá có mặt; độ dài tối đa `title` 200, `company` 200, `link` 2000, `notes` 5000; `link` rỗng hoặc bắt đầu `http://`/`https://`; ba ngày nếu có phải là `None`, `""` hoặc chuỗi đúng `YYYY-MM-DD` là ngày thật; `status` nếu có phải thuộc `STATUSES`.

- [ ] **Step 1: Viết test** — `test_valid_minimal_application` (`{"title":"DevOps"}` với `creating=True` → `[]`); `test_title_required_on_create`; `test_non_string_fields_rejected` (`title=5`, `company=["x"]`, `notes={}` → mỗi cái có lỗi, không ném ngoại lệ); `test_bad_dates_rejected` (`"2026-02-30"`, `"31/12/2026"`, `"2026-1-5"`, `20261231`); `test_empty_and_null_dates_ok`; `test_link_rules` (`javascript:alert(1)`, `data:x`, `ftp://x` bị từ chối; `https://a.b` và `""` được); `test_unknown_status_rejected`; `test_length_limits`; `test_non_dict_rejected`; `test_clean_application_normalizes` (khoảng trắng bị cắt, `""` thành `None` cho ngày, khoá lạ như `id` và `created_at` bị bỏ).
- [ ] **Step 2:** chạy → FAIL (chưa có hàm).
- [ ] **Step 3: Cài `validate_application` và `clean_application`** trong `validate.py`, dùng `datetime.date.fromisoformat` kèm kiểm tra độ dài 10 ký tự.
- [ ] **Step 4:** chạy cả bộ test → PASS.
- [ ] **Step 5: Commit** — `git commit -m "feat: kiểm tra dữ liệu ứng tuyển"`

---

### Task 3: API danh sách, thêm, sửa, xoá

**Files:**
- Create: `backend/app/routes/applications.py`
- Modify: `backend/app/__init__.py` (đăng ký blueprint)
- Test: `backend/tests/test_applications.py`

**Interfaces:**
- Consumes: `login_required`, `run`, `validate_application`, `clean_application`, `STATUSES`, `DEFAULT_STATUS`, `deadline_state`, `today_vn` (import ở đầu file là `from ..dates import deadline_state, today_vn` để test patch `app.routes.applications.today_vn`).
- Produces: blueprint `bp` với tiền tố `/api/admin/applications`: `GET /` (tham số `status` ∈ `STATUSES`, `sort` ∈ `deadline|created`, mặc định `deadline`; sai giá trị → 400 `{"errors":[…]}`), `POST /` (→ `{"id": int}`, tình trạng mặc định `Đã lưu`, ghi một dòng lịch sử `old_status = NULL`), `PUT /<int:id>` (cập nhật các trường trong `clean_application` trừ `status`, bỏ qua khoá `status` nếu có; trả application đã cập nhật; 404 nếu không có), `DELETE /<int:id>` (404 nếu không có). Hàm nội bộ `_serialize(row: dict) -> dict` (theo mục "Dữ liệu") và `_apply_status(application_id: int, old: str | None, new: str) -> None` (đổi cột `status`, chèn dòng lịch sử `source='manual'`, và nếu `new == "Đã nộp"` thì `applied_date = COALESCE(applied_date, today_vn())`); Task 4 dùng lại `_apply_status` và `_serialize`. Sắp xếp `deadline`: hạn tăng dần, `NULL` cuối, rồi `created_at` giảm dần; `created`: `created_at` giảm dần.

- [ ] **Step 1: Viết test**
  - `test_all_routes_require_login` (tham số hoá `get/post` trên `/api/admin/applications`, `put/delete` trên `/…/1`; chưa đăng nhập → 401, với `json={}` cho `post/put`).
  - `test_create_defaults_and_history_row`: `POST {"title":"DevOps"}` → 200; `GET` thấy `status == "Đã lưu"`; bảng lịch sử có đúng 1 dòng với `old_status IS NULL`, `new_status='Đã lưu'`, `source='manual'`.
  - `test_create_with_applied_status_fills_today`: patch `today_vn` thành `date(2026,12,20)`; `POST {"title":"A","status":"Đã nộp"}` → `applied_date == "2026-12-20"`; nếu body có `applied_date` riêng thì giữ nguyên.
  - `test_invalid_input_is_400_never_500`: tham số hoá các body xấu (title số, ngày `2026-02-30`, link `javascript:alert(1)`, status `Lạ`, body không phải dict) cho cả `POST` và `PUT` → 400 và danh sách `errors` không rỗng.
  - `test_put_updates_fields_but_not_status`: `PUT` với `"status":"Offer"` không đổi tình trạng và không thêm lịch sử; các trường khác được cập nhật; trả application có `title` mới.
  - `test_delete_removes_application_and_history`.
  - `test_unknown_id_404` (PUT, DELETE).
  - `test_list_filter_by_status` và `test_list_bad_filter_or_sort_400`.
  - `test_sort_by_deadline_puts_null_last`: ba job hạn `2026-12-25`, `2026-12-21`, không hạn → thứ tự `12-21`, `12-25`, không hạn.
  - `test_deadline_state_in_list`: patch `today_vn`; job `Đã lưu` hạn hôm nay → `soon`; hạn hôm qua → `overdue`; job `Đã nộp` hạn hôm qua → `None`.
  - `test_public_api_has_no_applications`: sau khi tạo job, `GET /api/portfolio` không có khoá liên quan và không chứa tên job.
- [ ] **Step 2:** chạy → FAIL (route chưa có, 404).
- [ ] **Step 3: Cài blueprint và `_serialize`, `_apply_status`**; thêm đăng ký vào `create_app`.
- [ ] **Step 4:** chạy cả bộ test → PASS.
- [ ] **Step 5: Commit** — `git commit -m "feat: API danh sách, thêm, sửa, xoá ứng tuyển"`

---

### Task 4: Đổi tình trạng và lịch sử

**Files:**
- Modify: `backend/app/routes/applications.py`
- Test: `backend/tests/test_application_status.py`

**Interfaces:**
- Consumes: `_apply_status`, `_serialize`, `STATUSES`, `login_required`.
- Produces: `POST /api/admin/applications/<int:id>/status` với body `{"status": "<một trong STATUSES>"}` → trả application đã cập nhật (cùng dạng `_serialize`); nếu tình trạng mới trùng tình trạng hiện tại thì không đổi và không ghi lịch sử, vẫn 200. `GET /api/admin/applications/<int:id>/history` → danh sách `[{old_status, new_status, changed_at, source}]`, mới nhất trước (kèm `id` giảm dần để phá hoà khi cùng thời điểm). Sai tình trạng → 400; id không tồn tại → 404 (sau khi kiểm tra đăng nhập).

- [ ] **Step 1: Viết test**
  - `test_status_routes_require_login` (kể cả với id không tồn tại → 401 chứ không phải 404).
  - `test_change_status_writes_one_history_row`: tạo job (1 dòng lịch sử), đổi sang `Đang xét` → `history` có 2 dòng, dòng mới nhất `old_status='Đã lưu'`, `new_status='Đang xét'`, `source='manual'`.
  - `test_same_status_writes_nothing`: đặt lại `Đã lưu` → vẫn 1 dòng.
  - `test_applied_status_fills_date_once`: patch `today_vn` = `2026-12-20`; đổi sang `Đã nộp` → `applied_date == "2026-12-20"`; đổi sang `Phỏng vấn` rồi lại `Đã nộp` sau khi patch `today_vn` = `2026-12-25` → `applied_date` vẫn `"2026-12-20"` (không ghi đè).
  - `test_applied_status_keeps_existing_date`: job đã có `applied_date="2026-12-10"`, đổi sang `Đã nộp` → giữ `2026-12-10`.
  - `test_invalid_status_400` và `test_unknown_id_404`.
  - `test_history_newest_first`: đổi tình trạng ba lần liên tiếp → thứ tự `new_status` từ mới đến cũ đúng.
- [ ] **Step 2:** chạy → FAIL; **Step 3:** cài hai route (dùng `_apply_status`); **Step 4:** chạy cả bộ test → PASS.
- [ ] **Step 5: Commit** — `git commit -m "feat: đổi tình trạng ứng tuyển và lịch sử"`

---

### Task 5: Trang theo dõi ứng tuyển

**Files:**
- Create: `frontend/admin/applications.html`, `frontend/js/applications.js`
- Modify: `frontend/css/admin.css`, `frontend/admin/index.html` (thêm liên kết `Theo dõi ứng tuyển` trên thanh trên)

**Interfaces:**
- Consumes: `api(method, path, body)` từ `js/api.js` (401 tự chuyển về `/login.html`; lỗi 400 ném `Error` có `.errors`), các route Task 3–4.
- Trang gồm: thanh trên (liên kết `← Quản lý nội dung`, nút Đăng xuất); thanh công cụ: chọn `Lọc` (`Tất cả` + 7 tình trạng), chọn `Sắp xếp` (`Hạn nộp` → `deadline`, `Mới thêm` → `created`), nút `+ Thêm`; bảng cột `Tên job, Công ty, Đăng, Hạn nộp, Đã nộp, Tình trạng`; bấm một dòng mở khung chỉnh sửa gồm: tên, công ty, link (kèm liên kết "Mở tin" chỉ khi link bắt đầu `http`), ngày đăng, hạn nộp, ngày nộp (ba ô `type="date"`), tình trạng (chọn), ghi chú, nút `Lưu`, `Xoá`, `Đóng`, và danh sách lịch sử.
- Hàm: `fmtDate(iso: string | null): string` (`"2026-12-31"` → `"31/12/2026"`, `null` → `"—"`); `STATUSES` (mảng 7 chữ, đúng như Global Constraints); `loadList()`; `openEditor(app | null)`.
- Hạn nộp hiện `⚠` khi `deadline_state === "soon"` (thêm class `soon`) và chữ `Quá hạn` khi `overdue` (class `overdue`).
- Lưu: tạo mới → `POST` kèm tình trạng đã chọn; sửa → `PUT` các trường, rồi nếu tình trạng đổi thì `POST …/status`; sau đó tải lại danh sách và làm mới khung (ngày nộp tự điền hiện ngay) và lịch sử. Lỗi hiện qua thông báo như `admin.js` (dải `#msg`).

- [ ] **Step 1: Dựng trang và JS** theo mô tả (mọi dữ liệu đưa vào DOM bằng `textContent`/`.value`).
- [ ] **Step 2: Đặt mật khẩu thử tạm** — tạo hash cho một mật khẩu ngẫu nhiên bằng `docker compose run --rm -T -e PW=… backend python -c "..."` như README, đặt vào `.env` (ký tự `$` thành `$$`), `docker compose up -d --force-recreate backend`; **cuối task phải đặt lại `ADMIN_PASSWORD_HASH=` rỗng và xoá mật khẩu thử**.
- [ ] **Step 3: Kiểm tra bằng trình duyệt** — Expected:
  - Chưa đăng nhập, mở `/admin/applications.html` → chuyển về `/login.html`.
  - Thêm một job (có hạn nộp = hôm nay theo giờ VN) → hiện ở bảng với `⚠`; thêm job hạn hôm qua → `Quá hạn`; job không hạn nằm cuối khi sắp xếp theo hạn nộp.
  - Đổi tình trạng sang `Đã nộp` rồi Lưu → ngày nộp tự điền hôm nay, cảnh báo biến mất, lịch sử có thêm một dòng `Đã lưu → Đã nộp`.
  - Lọc `Đã nộp` chỉ còn job đó; `Tất cả` hiện đủ.
  - Tiêu đề `<script>alert(1)</script>` hiện nguyên chữ, không chạy; link `javascript:alert(1)` bị báo lỗi 400 và không lưu; link `https://…` có liên kết "Mở tin".
  - Xoá job (xác nhận) → biến khỏi bảng; trang công khai `/api/portfolio` không chứa tên job; console không lỗi.
  - Xoá dữ liệu thử rồi đặt lại `.env` (hash rỗng), `docker compose up -d --force-recreate backend`.
- [ ] **Step 4: Commit** — `git commit -m "feat: trang theo dõi ứng tuyển"`

---

### Task 6: README và kiểm tra cuối

**Files:**
- Modify: `README.md`

- [ ] **Step 1:** thêm vào README: mục "Theo dõi ứng tuyển" (đường dẫn trang, 7 tình trạng, quy tắc cảnh báo hạn, tự điền ngày nộp), và ghi chú "bảng mới được áp tự động khi backend khởi động; muốn thêm cột thì sửa `database/schema.sql` rồi chạy tay `ALTER TABLE`".
- [ ] **Step 2:** `docker compose run --rm backend pytest -q` → Expected: tất cả PASS.
- [ ] **Step 3: Khởi động sạch** — `docker compose down -v && docker compose up -d --build`, nạp seed, `\dt` có đủ bảng (kể cả hai bảng mới), `/api/health` trả `{"ok":true}`.
- [ ] **Step 4: Rà bí mật** — `.env` không nằm trong `git ls-files`; `ADMIN_PASSWORD_HASH` trong `.env` rỗng.
- [ ] **Step 5: Commit** — `git commit -m "docs: README giai đoạn 2a"`
