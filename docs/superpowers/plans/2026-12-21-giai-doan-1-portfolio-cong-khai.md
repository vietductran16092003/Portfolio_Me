# Giai đoạn 1 — Portfolio công khai song ngữ + trang quản lý — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Portfolio công khai (Việt/Anh) chạy qua ba dịch vụ tách biệt (frontend, backend, PostgreSQL), kèm đăng nhập chủ trang và trang quản lý sửa nội dung song ngữ.

**Architecture:** nginx phục vụ file tĩnh và chuyển `/api/*` sang Flask; Flask dùng `psycopg` với SQL thuần; PostgreSQL là container riêng. Nội dung portfolio lưu dạng JSONB, mỗi ô chữ có `{"vi":…, "en":…}`; một hàm `localize` chọn ngôn ngữ và lùi về tiếng Việt khi thiếu bản Anh. Quản lý nội dung dùng một bộ CRUD chung cho mọi loại mục.

**Tech Stack:** Python 3.12, Flask, psycopg 3, gunicorn, pytest, PostgreSQL 16, nginx, HTML/JS thuần (không npm), Docker Compose.

**Spec:** `docs/superpowers/specs/2026-12-21-portfolio-design.md` (mục 5, 7, 7b). Đầu vào nội dung: `C:\Users\User\AppData\Local\Temp\claude\s\253024701004\scratchpad\pf-zip\` gồm `index.html`, `content.js`, `sua.html` (nếu thư mục này mất, chủ trang có file gốc `C:\Users\User\Downloads\portfolio-website.zip`).

## Global Constraints

- Backend Python: Flask + `psycopg` (SQL thuần). **Không** SQLAlchemy, **không** công cụ migration. Cấu trúc DB nằm trong một file `database/schema.sql`.
- Frontend: HTML + JS thuần, **không** npm, không bước build.
- Mỗi tính năng một file ngắn trong `backend/app/routes/`; chú thích tiếng Việt ở chỗ khó.
- Chỉ một chủ trang, không có đăng ký. Mật khẩu băm, đặt qua biến môi trường `ADMIN_PASSWORD_HASH`; phiên bằng cookie HttpOnly. Mọi route `/api/admin/*` trả 401 khi chưa đăng nhập.
- API công khai chỉ có `GET /api/portfolio` (và `GET /api/photo`). Không lộ gì từ phần quản lý.
- PostgreSQL không mở cổng ra ngoài; dữ liệu trong volume riêng. `.env` không đưa vào Git.
- Giao diện quản lý bằng tiếng Việt; trang công khai song ngữ. Không dịch: tên riêng, tên công nghệ, link.
- Ngôn ngữ: `vi` | `en`; mọi giá trị khác coi như `vi`.
- Ngoài phạm vi: theo dõi ứng tuyển, CV, jobfit, gợi ý từ email (giai đoạn 2–4).

## Review Focus

Các tình huống thiết kế gợi ra nhưng không nhiệm vụ nào tự nhiên kiểm tra; mỗi dòng có test ở nhiệm vụ nêu trong ngoặc:
1. Ô `link` chứa `javascript:…` hoặc `data:…` → backend từ chối 400, frontend không dựng thẻ `<a>` (Task 6, 8).
2. Thiếu bản Anh (rỗng/thiếu khoá) → hiện bản Việt, không để trống hay hiện `undefined`; `?lang=fr` → tiếng Việt (Task 2, 3).
3. `ADMIN_PASSWORD_HASH` rỗng → không ai đăng nhập được (kể cả mật khẩu rỗng); sai mật khẩu liên tiếp bị chặn tạm thời (Task 5).
4. Tải ảnh sai định dạng (file không phải ảnh) hoặc quá 2 MB → từ chối, ảnh cũ giữ nguyên (Task 7).
5. CSDL trống (chưa nạp dữ liệu) → `/api/portfolio` vẫn trả cấu trúc hợp lệ, trang không lỗi; di chuyển mục đầu lên / cuối xuống không đổi gì; xoá mục để lại thứ tự liền mạch (Task 3, 6).

---

## Cấu trúc file

```
.gitignore  .env.example  docker-compose.yml  README.md
database/schema.sql  database/create_test_db.sql  database/seed_content.json
backend/Dockerfile  requirements.txt  requirements-dev.txt  hash_password.py  seed.py  wsgi.py
backend/app/__init__.py   create_app()
backend/app/config.py     đọc biến môi trường
backend/app/db.py         run() — một hàm chạy SQL
backend/app/i18n.py       localize()
backend/app/validate.py   validate_info(), validate_item()
backend/app/auth.py       login_required, check_password, throttle
backend/app/routes/portfolio.py  auth_routes.py  admin_content.py  photo.py
backend/tests/            conftest.py + test_*.py
frontend/Dockerfile  nginx.conf  index.html  preview.html  login.html
frontend/admin/index.html
frontend/css/site.css  frontend/js/{ui.json,i18n.js,render.js,api.js,admin.js}
```

Dữ liệu trong DB:
- `site_info(id=1, data jsonb)`: `{name, email, github, location{vi,en}, headline{vi,en}, stats:[{value, label{vi,en}}]}`.
- `items(id, kind, position, data jsonb)`, `kind ∈ direction | intern_project | project | experience | education`.
- Mỗi ô chữ là `{"vi": str, "en": str}`; danh sách chữ là `{"vi": [str], "en": [str]}`; `tags` (tên công nghệ) là danh sách thường, không dịch.

Payload công khai `GET /api/portfolio?lang=vi|en` (đã chọn ngôn ngữ):
```
{"info": {name,email,github,location,headline,hasPhoto,stats:[{value,label}]},
 "directions":[…], "intern_projects":[…], "projects":[…], "experience":[…], "education":[…]}
```
Mỗi mục: `{"id": int, …các trường của data}`.

---

### Task 1: Bộ khung ba dịch vụ + health check

**Files:**
- Create: `.gitignore`, `.env.example`, `docker-compose.yml`, `database/schema.sql`, `database/create_test_db.sql`, `backend/Dockerfile`, `backend/requirements.txt`, `backend/requirements-dev.txt`, `backend/wsgi.py`, `backend/app/__init__.py`, `backend/app/config.py`, `backend/app/db.py`, `frontend/Dockerfile`, `frontend/nginx.conf`, `frontend/index.html` (tạm: một dòng chữ)
- Test: `backend/tests/conftest.py`, `backend/tests/test_health.py`

**Interfaces:**
- Produces: `create_app(test_config: dict | None = None) -> Flask`; `app.db.run(sql: str, params: tuple | dict = (), fetch: str = "all") -> list[dict] | dict | None` (`fetch` ∈ `"all"`, `"one"`, `"none"`; commit sau mỗi lần gọi; hàng trả về là dict); `GET /api/health -> {"ok": true}`; fixtures pytest `app`, `client`, `clean_db` (xoá sạch bảng trước mỗi test, bảng được tạo từ `/database/schema.sql`).
- Config (`app/config.py`): `DATABASE_URL`, `SECRET_KEY`, `ADMIN_PASSWORD_HASH`, `UPLOAD_DIR` (mặc định `/data/uploads`), đọc từ môi trường.

- [ ] **Step 1: Viết test**
  `test_health.py::test_health_ok`: `client.get("/api/health")` → 200, JSON `{"ok": True}`. `test_db_roundtrip`: `run("SELECT 1 AS n", fetch="one") == {"n": 1}`.
- [ ] **Step 2: Dựng khung và chạy cho thấy test fail**
  `docker-compose.yml` có 3 dịch vụ: `db` (postgres:16, volume `pgdata`, **không** khai báo `ports`, mount `schema.sql` và `create_test_db.sql` vào `/docker-entrypoint-initdb.d`, `POSTGRES_DB=portfolio`), `backend` (build `./backend`, mount `./database:/database:ro`, volume `uploads:/data/uploads`, `env_file: .env`, env `TEST_DATABASE_URL` trỏ `portfolio_test`, chạy `gunicorn -b 0.0.0.0:8000 wsgi:app`), `frontend` (build `./frontend`, `ports: "8080:80"`). `create_test_db.sql` tạo database `portfolio_test`; `conftest` nạp `schema.sql` vào DB đó.
  Chạy: `docker compose run --rm backend pytest -q` → Expected: FAIL (chưa có `create_app`).
- [ ] **Step 3: Cài `schema.sql`**
  Hai bảng `site_info` (`id int PRIMARY KEY CHECK (id = 1)`, `data jsonb NOT NULL DEFAULT '{}'`) và `items` (`id serial PK`, `kind text NOT NULL CHECK (kind IN ('direction','intern_project','project','experience','education'))`, `position int NOT NULL`, `data jsonb NOT NULL`) cùng chỉ mục `(kind, position)`. Dùng `CREATE TABLE IF NOT EXISTS`.
- [ ] **Step 4: Cài `create_app`, `run`, route health**
  `run` mở kết nối `psycopg` mỗi lần gọi, `row_factory=dict_row`. Khi `test_config` có `DATABASE_URL`, dùng nó. `nginx.conf`: `/` phục vụ file tĩnh, `/api/` `proxy_pass http://backend:8000`, `client_max_body_size 3m`.
- [ ] **Step 5: Chạy test và dựng thử**
  `docker compose run --rm backend pytest -q` → PASS. `docker compose up -d --build`, mở `http://localhost:8080/api/health` → `{"ok": true}`. Xác nhận `docker compose ps` không có cổng nào của `db` mở ra máy.
- [ ] **Step 6: Commit** — `git add -A && git commit -m "feat: khung ba dịch vụ docker compose, health check"` (`.env` phải nằm trong `.gitignore`; `.env.example` ghi chú: ký tự `$` trong hash phải viết `$$`).

---

### Task 2: Chọn ngôn ngữ (`localize`) và kiểm tra dữ liệu (`validate`)

**Files:**
- Create: `backend/app/i18n.py`, `backend/app/validate.py`
- Test: `backend/tests/test_localize.py`, `backend/tests/test_validate.py`

**Interfaces:**
- Produces: `localize(value, lang: str)` — đệ quy trên dict/list; một dict có tập khoá ⊆ `{"vi","en"}` (và không rỗng) là ô song ngữ: trả `value[lang]` nếu có nội dung (chuỗi khác rỗng sau `strip`, hoặc danh sách không rỗng), nếu không trả `value["vi"]`, nếu không nữa trả `""` hoặc `[]` theo kiểu của ô. `lang` ngoài `vi|en` coi như `vi`. Dict khác thì chỉ đệ quy. `validate_info(data: dict) -> list[str]` và `validate_item(kind: str, data: dict) -> list[str]` trả danh sách lỗi (rỗng = hợp lệ).
- Quy tắc validate: `data` phải là dict, JSON ≤ 20 000 ký tự; `kind` hợp lệ; mọi khoá tên `link` (ở mọi cấp) phải rỗng hoặc bắt đầu `http://`/`https://`; `info.email` rỗng hoặc có `@`; `info.github` rỗng hoặc `https://`; `featured` nếu có thì là bool; `title` (trừ `education`: dùng `text`) phải có ít nhất một ngôn ngữ không rỗng.

- [ ] **Step 1: Viết test `test_localize.py`**
  - `test_picks_requested_language`: `{"vi":"Xin chào","en":"Hello"}`, `"en"` → `"Hello"`.
  - `test_falls_back_to_vi_when_en_blank`: `{"vi":"Xin chào","en":"  "}`, `"en"` → `"Xin chào"`; cũng với khoá `en` vắng mặt.
  - `test_unknown_lang_is_vi`: `"fr"` → bản Việt.
  - `test_lists_and_nesting`: `{"tags":["Docker"],"highlights":{"vi":["a"],"en":[]}}`, `"en"` → `{"tags":["Docker"],"highlights":["a"]}`.
  - `test_neutral_dict_recurses`: `{"value":"8","label":{"vi":"tháng","en":"months"}}`, `"en"` → label `"months"`, value `"8"`.
  - `test_both_empty_gives_empty`: `{"vi":"","en":""}` → `""`.
- [ ] **Step 2: Viết test `test_validate.py`**
  `test_rejects_javascript_link`: `validate_item("project", {"title":{"vi":"x","en":""},"link":"javascript:alert(1)"})` không rỗng; `data:` cũng bị; `https://a.b` và `""` thì được. `test_link_checked_in_nested_levels`. `test_title_needs_one_language`. `test_unknown_kind_rejected`. `test_oversize_rejected`. `test_info_email_github_rules`.
- [ ] **Step 3: Chạy cho thấy fail** — `docker compose run --rm backend pytest tests/test_localize.py tests/test_validate.py -q` → FAIL (import).
- [ ] **Step 4: Cài `localize`, `validate_info`, `validate_item`** theo chữ ký và quy tắc ở trên.
- [ ] **Step 5: Chạy** lại → PASS.
- [ ] **Step 6: Commit** — `git commit -m "feat: localize song ngữ và validate dữ liệu"`

---

### Task 3: API công khai `GET /api/portfolio`

**Files:**
- Create: `backend/app/routes/portfolio.py`
- Modify: `backend/app/__init__.py` (đăng ký blueprint)
- Test: `backend/tests/test_portfolio.py`

**Interfaces:**
- Consumes: `run`, `localize`.
- Produces: `GET /api/portfolio?lang=vi|en` trả payload ở mục "Dữ liệu trong DB". Mỗi nhóm sắp theo `position`. `info.hasPhoto` là `true` khi tồn tại file ảnh trong `UPLOAD_DIR` (Task 7 tạo file `photo.jpg`; ở task này chỉ kiểm tra sự tồn tại). Hàm dùng chung `load_content() -> dict` (dữ liệu **thô**, chưa chọn ngôn ngữ, cùng cấu trúc payload nhưng `hasPhoto` cũng có) đặt trong `portfolio.py` để Task 6 dùng lại.

- [ ] **Step 1: Viết test**
  - `test_empty_db_returns_valid_structure`: DB trống → 200, `directions == []`, `info` là dict.
  - `test_localizes_to_requested_lang`: chèn một `direction` có `title` vi/en; `?lang=en` trả bản Anh; `?lang=vi` trả bản Việt.
  - `test_missing_english_falls_back_to_vietnamese`: `en` rỗng → trả bản Việt.
  - `test_items_sorted_by_position`.
  - `test_unknown_lang_defaults_to_vi`.
  - `test_public_payload_has_no_admin_fields`: khoá cấp cao nhất đúng 5 nhóm + `info`.
- [ ] **Step 2:** chạy → FAIL.
- [ ] **Step 3: Cài route và `load_content`** — một truy vấn lấy `site_info`, một truy vấn lấy `items ORDER BY kind, position`.
- [ ] **Step 4:** chạy → PASS.
- [ ] **Step 5: Commit** — `git commit -m "feat: API portfolio công khai"`

---

### Task 4: Nội dung ban đầu song ngữ + script nạp

**Files:**
- Create: `database/seed_content.json`, `backend/seed.py`
- Test: `backend/tests/test_seed.py`

**Interfaces:**
- Consumes: schema DB, quy tắc dữ liệu ở mục "Dữ liệu trong DB".
- Produces: `seed_content.json` có dạng `{"info": {…}, "items": {"direction":[…], "intern_project":[…], "project":[…], "experience":[…], "education":[…]}}`; `seed.load(path: str, reset: bool = False) -> int` (trả số mục đã chèn; nếu DB đã có dữ liệu và `reset=False` thì không làm gì và trả 0; `reset=True` xoá hết rồi nạp). Chạy tay: `docker compose run --rm backend python seed.py [--reset]`.

- [ ] **Step 1: Chuyển nội dung từ `content.js` sang JSON**
  Giữ nguyên bản Việt từng chữ. Ánh xạ: `directions` → `direction` (`title`, `text`, `tags` (không dịch), `proof` (danh sách chữ)); `internProjects` → `intern_project`; `projects` → `project` (các trường `title, time, area, role, text, highlights, cover` song ngữ; `tags`, `link` không dịch; `linkText` song ngữ; `featured` bool); `experience` → `experience` (`time, title, place, points`); `education` → `education` (một ô `text` song ngữ mỗi dòng); `stats` → `info.stats[{value, label}]`; `location`, `headline` song ngữ; `name`, `email`, `github` giữ nguyên. Bỏ hai trường `role` và `intro` cấp cao nhất của `content.js` (giao diện không dùng).
  Điền `en` bằng bản dịch nháp tự nhiên. Không dịch tên riêng, tên công nghệ, link. "Nay" → "Present"; `Thực tập FPT` là nhãn giao diện, không nằm trong dữ liệu.
- [ ] **Step 2: Viết test `test_seed.py`**
  - `test_every_text_leaf_has_both_languages`: duyệt `seed_content.json`, mọi ô song ngữ có `vi` và `en` không rỗng.
  - `test_seed_json_passes_validate`: mọi mục qua `validate_item`, `info` qua `validate_info`.
  - `test_item_counts`: 5 `direction`, 4 `intern_project`, 6 `project`, 2 `experience`, 3 `education`.
  - `test_seed_loads_and_is_idempotent`: `load(path)` > 0 rồi gọi lần 2 trả 0; `reset=True` nạp lại.
  - `test_tech_names_untouched`: `tags` của mỗi mục trong `en` giống hệt trong `vi` (là danh sách thường nên chỉ có một bản).
- [ ] **Step 3:** chạy → FAIL; **Step 4:** cài `seed.py` (đọc JSON, chèn `site_info` id 1, chèn mục theo thứ tự vào `items` với `position` 0,1,2…) → PASS.
- [ ] **Step 5: Commit** — `git commit -m "feat: nội dung ban đầu song ngữ và script nạp"`

---

### Task 5: Đăng nhập chủ trang

**Files:**
- Create: `backend/app/auth.py`, `backend/app/routes/auth_routes.py`, `backend/hash_password.py`
- Modify: `backend/app/__init__.py`
- Test: `backend/tests/test_auth.py`

**Interfaces:**
- Produces: `check_password(password: str) -> bool` (đọc `ADMIN_PASSWORD_HASH` từ config; `False` nếu hash rỗng); decorator `login_required` (trả 401 `{"error":"unauthorized"}` khi `session` chưa có `admin`); `POST /api/login {"password"}` → 200 `{"ok":true}` hoặc 401; `POST /api/logout`; `GET /api/me → {"admin": bool}`. Chặn tạm: 5 lần sai liên tiếp từ cùng một IP trong 15 phút → 429 (đếm trong bộ nhớ, `throttle` có thể reset được trong test). Cookie: `HttpOnly`, `SameSite=Strict`. Mọi POST/PUT/DELETE JSON yêu cầu `Content-Type: application/json`, nếu không trả 415.
- `hash_password.py`: hỏi mật khẩu (`getpass`), in hash bằng `werkzeug.security.generate_password_hash` (và nhắc đổi `$` thành `$$` khi dán vào `.env`).

- [ ] **Step 1: Viết test** (dùng `test_config` đặt `ADMIN_PASSWORD_HASH=generate_password_hash("mat-khau-thu")`)
  - `test_login_ok_sets_session`: đăng nhập đúng → 200; `GET /api/me` → `{"admin": true}`.
  - `test_login_wrong_password_401`.
  - `test_empty_hash_rejects_everyone`: hash rỗng, mật khẩu `""` và `"x"` đều 401.
  - `test_throttle_after_five_failures`: 5 lần sai rồi lần 6 (kể cả mật khẩu đúng) → 429.
  - `test_logout_clears_session`.
  - `test_cookie_flags`: header `Set-Cookie` có `HttpOnly` và `SameSite=Strict`.
  - `test_login_requires_json_content_type` → 415.
  - `test_login_required_decorator`: route thử bọc `login_required` trả 401 khi chưa đăng nhập.
- [ ] **Step 2:** chạy → FAIL; **Step 3:** cài; **Step 4:** chạy → PASS.
- [ ] **Step 5: Commit** — `git commit -m "feat: đăng nhập chủ trang"`

---

### Task 6: API quản lý nội dung

**Files:**
- Create: `backend/app/routes/admin_content.py`
- Modify: `backend/app/__init__.py`
- Test: `backend/tests/test_admin_content.py`

**Interfaces:**
- Consumes: `login_required`, `validate_info`, `validate_item`, `load_content`, `run`.
- Produces (tất cả cần đăng nhập, JSON): `GET /api/admin/content` → dữ liệu **thô** hai ngôn ngữ (`load_content()`); `PUT /api/admin/info` (thay toàn bộ `data` của `site_info`); `POST /api/admin/items/<kind>` (thêm vào cuối, trả `{"id": int}`); `PUT /api/admin/items/<int:id>` (thay `data`); `DELETE /api/admin/items/<int:id>` (xoá rồi đánh lại `position` liền mạch 0..n-1 trong cùng `kind`); `POST /api/admin/items/<int:id>/move {"direction":"up"|"down"}` (đổi chỗ với mục kề; ở biên thì không đổi gì, vẫn 200). Lỗi dữ liệu → 400 `{"errors":[…]}`; không tìm thấy → 404.

- [ ] **Step 1: Viết test**
  - `test_all_admin_routes_require_login`: mỗi route trên khi chưa đăng nhập → 401 (kể cả với mục không tồn tại).
  - `test_add_update_delete_item_roundtrip`.
  - `test_invalid_link_rejected_400`: `link` = `javascript:alert(1)` ở POST và PUT → 400, DB không đổi.
  - `test_move_up_and_down_swaps_neighbours`; `test_move_first_up_and_last_down_is_noop`.
  - `test_delete_keeps_positions_contiguous`.
  - `test_put_info_validates_and_persists`.
  - `test_saved_content_appears_on_public_api_immediately`: sau `PUT` mục mới, `GET /api/portfolio?lang=en` phản ánh ngay.
  - `test_unknown_id_404`.
- [ ] **Step 2:** chạy → FAIL; **Step 3:** cài (mỗi route vài dòng SQL thuần); **Step 4:** PASS.
- [ ] **Step 5: Commit** — `git commit -m "feat: API quản lý nội dung (thêm/sửa/xoá/đổi thứ tự)"`

---

### Task 7: Ảnh chân dung

**Files:**
- Create: `backend/app/routes/photo.py`
- Modify: `backend/app/__init__.py`, `backend/app/routes/portfolio.py` (dùng chung hàm đường dẫn ảnh)
- Test: `backend/tests/test_photo.py`

**Interfaces:**
- Produces: `GET /api/photo` (công khai; 404 nếu chưa có); `POST /api/admin/photo` (multipart, trường `file`, cần đăng nhập); `DELETE /api/admin/photo`. Ảnh lưu tại `UPLOAD_DIR/photo.jpg`. Chấp nhận JPG/PNG/WebP nhận diện **bằng nội dung file** (không tin tên/đuôi), tối đa 2 MB; chấp nhận thì lưu nguyên bytes với tên cố định `photo.jpg`; lỗi → 400 `{"errors":[…]}` và giữ ảnh cũ. `photo_path(app) -> pathlib.Path`.

- [ ] **Step 1: Viết test**
  - `test_upload_requires_login` (401); `test_get_photo_404_when_none`.
  - `test_upload_png_then_get_returns_same_bytes`.
  - `test_upload_text_file_renamed_png_rejected_400`: nội dung `b"not an image"` tên `a.png` → 400.
  - `test_upload_over_2mb_rejected_and_old_kept`: tải ảnh hợp lệ, rồi tải file >2 MB → 400, `GET /api/photo` vẫn trả ảnh cũ.
  - `test_delete_photo`; `test_portfolio_hasPhoto_reflects_file`.
- [ ] **Step 2:** FAIL; **Step 3:** cài (nhận diện bằng vài byte đầu: `\xff\xd8\xff`, `\x89PNG`, `RIFF....WEBP`); **Step 4:** PASS.
- [ ] **Step 5: Commit** — `git commit -m "feat: tải và hiển thị ảnh chân dung"`

---

### Task 8: Trang công khai song ngữ

**Files:**
- Create: `frontend/css/site.css`, `frontend/js/ui.json`, `frontend/js/i18n.js`, `frontend/js/render.js`
- Modify: `frontend/index.html` (viết lại từ `index.html` gốc: giữ nguyên thiết kế/bố cục/CSS, tách CSS và JS ra file riêng)

**Interfaces:**
- `ui.json`: `{"vi": {…}, "en": {…}}` cùng một bộ khoá, ít nhất: `navRoles, navFeatured, navMore, navExperience, navContact, hello, rolesTitle, rolesSub, featuredTitle, featuredSub, moreTitle, moreSub, details, viewProjects, github, contact, experienceTitle, ctaTitle, ctaText, sendEmail, viewSource, internWhere, loadError`. Bản Việt lấy chữ nguyên văn từ `index.html` gốc (`internWhere` = "Thực tập FPT").
- `i18n.js`: `getLang(): "vi"|"en"` (thứ tự ưu tiên: `?lang=` hợp lệ → `localStorage["lang"]` → `navigator.language` bắt đầu bằng `vi` ? `vi` : `en`; mặc định `vi`), `setLang(lang)` (lưu `localStorage`, cập nhật `?lang=` bằng `history.replaceState`, đặt `<html lang>`), `t(key): string` (thiếu khoá `en` thì lùi `vi`).
- `render.js`: `renderPortfolio(data: object, root: HTMLElement): void` (dựng toàn trang từ payload công khai, dùng `textContent`, không `innerHTML`; thẻ link chỉ tạo khi URL bắt đầu `http://`, `https://` hoặc `mailto:`) — dùng lại ở Task 9 cho trang xem trước.
- Thanh trên có nút `VI | EN` (nút đang chọn có `aria-pressed="true"`); bấm thì gọi `setLang` rồi tải lại dữ liệu từ `/api/portfolio?lang=…` và dựng lại trang, không tải lại trang. Ảnh: nếu `info.hasPhoto` dùng `<img src="/api/photo">`, nếu không thì chữ viết tắt như bản gốc. Nếu API lỗi: hiện `t("loadError")`.
- `nginx.conf`/`Dockerfile` đã phục vụ thư mục này (Task 1); `COPY` thêm `css/`, `js/`, `admin/` nếu cần.

- [ ] **Step 1: Tách và nối API** — chuyển CSS gốc vào `site.css` (không đổi giá trị), chuyển logic dựng trang vào `render.js`, đổi mọi chuỗi cứng sang `t()`.
- [ ] **Step 2: Nạp dữ liệu và dựng thử** — `docker compose up -d --build`; `docker compose run --rm backend python seed.py`; mở `http://localhost:8080/`.
- [ ] **Step 3: Kiểm tra bằng trình duyệt** (công cụ trình duyệt của phiên) — Expected:
  - Trang tiếng Việt giống bản gốc: 5 tab vị trí, 3 dự án nổi bật (Avatar Platform, ECO ARCH, Security Pipeline Image), 7 dự án khác, 2 mục kinh nghiệm, 3 dòng học vấn, 4 ô số.
  - Bấm `EN`: toàn bộ chữ (kể cả nhãn nav, nút, mô tả dự án, "Present") đổi sang tiếng Anh, không còn chữ Việt nào ngoài tên riêng; URL có `?lang=en`; tải lại trang vẫn giữ `EN`.
  - `http://localhost:8080/?lang=fr` hiện tiếng Việt; console không có lỗi.
  - Tạm sửa một dự án trong DB để `link` là `javascript:alert(1)` (qua SQL) → trang không dựng thẻ link cho dự án đó (rồi khôi phục).
  - Tắt backend (`docker compose stop backend`) → trang hiện thông báo lỗi tải, không trắng trang.
- [ ] **Step 4: Commit** — `git commit -m "feat: trang công khai song ngữ và nút VI|EN"`

---

### Task 9: Đăng nhập và trang quản lý nội dung song ngữ

**Files:**
- Create: `frontend/login.html`, `frontend/admin/index.html`, `frontend/js/api.js`, `frontend/js/admin.js`, `frontend/preview.html`

**Interfaces:**
- Consumes: API Task 5–7, `renderPortfolio` (Task 8).
- `api.js`: `api(method: string, path: string, body?: object | FormData): Promise<any>` — gửi `Content-Type: application/json` cho object; nếu 401 thì chuyển về `/login.html`; ném lỗi mang `errors` khi 400.
- `login.html`: một ô mật khẩu, nút Đăng nhập; sai → hiện "Mật khẩu không đúng"; 429 → "Thử sai quá nhiều lần, hãy đợi ít phút"; đúng → `/admin/`.
- `admin/index.html` + `admin.js` (giao diện tiếng Việt): thanh trên có Đăng xuất, nút "Xem trước", liên kết "Xem trang công khai". Các mục thu gọn được: Thông tin chung (+ ảnh, + 4 ô số), Vị trí ứng tuyển, Dự án khi thực tập, Dự án khác, Kinh nghiệm, Học vấn. Mỗi ô chữ hiện **hai ô cạnh nhau** "Tiếng Việt | English" (ô danh sách: mỗi dòng một ý); ô không dịch (`tags`, `link`, `email`, `github`, `name`) hiện một ô. Cảnh báo "Thiếu bản tiếng Anh" cạnh ô mà `en` rỗng còn `vi` có chữ. Mỗi mục có nút Lưu (gọi PUT/POST), ↑ ↓, Xoá (có hỏi xác nhận); mỗi nhóm có "+ Thêm". Lưu thành công hiện "Đã lưu — trang công khai đã cập nhật"; lỗi 400 hiện danh sách lỗi.
- "Xem trước": ghi bản nháp hiện tại (chưa lưu) vào `sessionStorage["preview"]` rồi mở `/preview.html?lang=vi|en` ở thẻ mới; `preview.html` đọc bản nháp, chọn ngôn ngữ bằng `localize` phía trình duyệt (cùng quy tắc: thiếu `en` thì lùi `vi`; thêm hàm `localize(value, lang)` vào `render.js` và dùng nó cả ở đây) rồi gọi `renderPortfolio`; hiện dải cảnh báo "Bản xem trước, chưa lưu".
- Dữ liệu thô mỗi mục là `data` như Task 6 (kèm `id`); form phải giữ nguyên các khoá không hiển thị.

- [ ] **Step 1: Viết hai trang và JS** theo mô tả trên (không thêm tính năng khác).
- [ ] **Step 2: Đặt mật khẩu thử** — chạy `docker compose run --rm backend python hash_password.py`, đặt `ADMIN_PASSWORD_HASH` (và `SECRET_KEY` ngẫu nhiên) vào `.env`, `docker compose up -d --build`.
- [ ] **Step 3: Kiểm tra bằng trình duyệt** — Expected:
  - Chưa đăng nhập, mở `/admin/` → chuyển về `/login.html`; sai mật khẩu → thông báo lỗi; đúng → vào trang quản lý.
  - Sửa mô tả tiếng Anh của một dự án, Lưu → mở `/?lang=en` thấy thay đổi ngay; `/?lang=vi` không đổi.
  - Xoá ô tiếng Anh của một mục → hiện cảnh báo thiếu bản Anh; `/?lang=en` hiện bản Việt cho mục đó.
  - Điền `link` = `javascript:alert(1)`, Lưu → hiện lỗi, trang công khai không đổi.
  - Thêm một dự án mới, ↑ ↓ đổi thứ tự, Xoá → thứ tự trên trang công khai đúng.
  - Tải ảnh chân dung → trang công khai hiện ảnh; tải file `.txt` đổi đuôi `.png` → báo lỗi, ảnh cũ còn.
  - "Xem trước" hiện bản nháp chưa lưu với dải cảnh báo; bản công khai chưa đổi.
  - Đăng xuất rồi mở `/admin/` → về trang đăng nhập; `curl.exe -i http://localhost:8080/api/admin/content` → 401.
- [ ] **Step 4: Commit** — `git commit -m "feat: đăng nhập và trang quản lý nội dung song ngữ"`

---

### Task 10: README và kiểm tra cuối giai đoạn

**Files:**
- Create: `README.md`
- Test: chạy toàn bộ bộ test và kiểm tra khởi động sạch

- [ ] **Step 1: Viết `README.md` (tiếng Việt, ngắn)**: cấu trúc thư mục (mỗi file lo việc gì); cách chạy lần đầu (`copy .env.example .env`, tạo hash bằng `hash_password.py` và nhớ `$$`, `docker compose up -d --build`, `python seed.py`); cách chạy test; "muốn thêm một trường mới cho dự án thì sửa ở đâu" (form trong `admin.js`, hiển thị trong `render.js`, và `validate.py` nếu cần kiểm tra); "muốn sửa chữ giao diện thì sửa `ui.json`"; cách sao lưu (`docker compose exec db pg_dump`).
- [ ] **Step 2: Chạy toàn bộ test** — `docker compose run --rm backend pytest -q` → Expected: tất cả PASS.
- [ ] **Step 3: Khởi động sạch** — `docker compose down -v`, `docker compose up -d --build`, nạp seed, mở `http://localhost:8080/` → trang đầy đủ ở cả hai ngôn ngữ; `docker compose ps` cho thấy chỉ `frontend` mở cổng 8080.
- [ ] **Step 4: Rà bí mật** — `git status` và `git ls-files` không chứa `.env`; tìm trong mã nguồn không có mật khẩu, hash hay email thật ngoài `database/seed_content.json` (email công khai của chủ trang là nội dung portfolio, được phép).
- [ ] **Step 5: Commit** — `git commit -m "docs: README và kiểm tra cuối giai đoạn 1"`
