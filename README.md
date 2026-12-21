# Portfolio song ngữ (Việt / English)

Trang portfolio công khai + trang quản lý riêng cho chủ trang. Ba phần tách biệt, chạy bằng Docker Compose:

| Phần | Thư mục | Việc của nó |
|---|---|---|
| Giao diện | `frontend/` | HTML + JS thuần (không npm, không build), nginx phục vụ và chuyển `/api/*` sang backend |
| Backend | `backend/` | API Flask, SQL thuần qua `psycopg` |
| Cơ sở dữ liệu | `database/` | PostgreSQL trong container riêng; cấu trúc ở `schema.sql`, nội dung ban đầu ở `seed_content.json` |

## Chạy lần đầu

```powershell
copy .env.example .env
docker compose run --rm backend python hash_password.py
```

Dán dòng `ADMIN_PASSWORD_HASH=...` mà lệnh in ra vào `.env` (ký tự `$` đã được đổi thành `$$`, giữ nguyên). Đặt `SECRET_KEY` trong `.env` thành một chuỗi ngẫu nhiên dài. Sau đó:

```powershell
docker compose up -d --build
docker compose run --rm backend python seed.py
```

- Trang công khai: http://localhost:8080/ (nút `VI | EN` ở thanh trên; `?lang=en` mở thẳng bản tiếng Anh)
- Trang quản lý: http://localhost:8080/admin/ (đăng nhập bằng mật khẩu ở bước trên)

`seed.py` chỉ nạp khi DB còn trống; thêm `--reset` để xoá nội dung và nạp lại.

## File nào lo việc gì

```
backend/app/__init__.py        tạo app Flask, cấu hình cookie, đăng ký các route
backend/app/db.py              run(): chạy một câu SQL
backend/app/i18n.py            localize(): chọn tiếng Việt/Anh, thiếu bản Anh thì dùng bản Việt
backend/app/validate.py        kiểm tra dữ liệu trước khi lưu (link phải http/https, ...)
backend/app/auth.py            kiểm tra mật khẩu, chặn thử sai nhiều lần
backend/app/routes/            mỗi tính năng một file: portfolio, auth_routes, admin_content, photo
frontend/index.html            trang công khai
frontend/js/render.js          dựng trang từ dữ liệu (dùng chung cho trang xem trước)
frontend/js/ui.json            chữ giao diện hai ngôn ngữ (nhãn, nút)
frontend/js/admin.js           trang quản lý (form hai ô Việt/English)
frontend/admin/, login.html, preview.html
```

## Sửa gì ở đâu

- **Đổi chữ giao diện** (tên mục, nút): sửa `frontend/js/ui.json`, giữ hai ngôn ngữ cùng bộ khoá.
- **Đổi nội dung** (dự án, kinh nghiệm...): dùng trang quản lý, bấm Lưu là trang công khai đổi ngay.
- **Thêm một trường mới cho dự án**: thêm một dòng vào `PROJECT_FIELDS` trong `frontend/js/admin.js` (để sửa được), hiển thị nó trong `frontend/js/render.js`, và nếu cần kiểm tra giá trị thì thêm vào `backend/app/validate.py`. Nội dung nằm dạng JSON trong DB nên không cần đổi `schema.sql`.
- **Thêm bảng/cột mới**: sửa `database/schema.sql`; với DB đã chạy thì chạy tay lệnh `ALTER`/`CREATE` tương ứng (`docker compose exec db psql -U portfolio -d portfolio`).

## Theo dõi ứng tuyển (chỉ chủ trang)

Vào `/admin/applications.html` (có liên kết "Theo dõi ứng tuyển" ở trang quản lý). Mỗi dòng là một nơi bạn ứng tuyển: tên job, công ty, link, ngày đăng, hạn nộp, ngày nộp, tình trạng, ghi chú.

- 7 tình trạng: Đã lưu, Đã nộp, Đang xét, Phỏng vấn, Offer, Từ chối, Rút. Mỗi lần đổi, hệ thống ghi một dòng lịch sử.
- Đổi sang **Đã nộp** mà ô ngày nộp trống thì tự điền ngày hôm nay (giờ Việt Nam); bạn vẫn sửa được.
- Job còn ở **Đã lưu** có hạn nộp trong 3 ngày tới (kể cả hôm nay) hiện `⚠`; quá hạn hiện "Quá hạn".
- Dữ liệu này không bao giờ xuất hiện ở trang công khai; mọi API của nó trả 401 nếu chưa đăng nhập.
- Bảng mới được tạo tự động mỗi lần backend khởi động (`database/schema.sql` chỉ dùng `CREATE ... IF NOT EXISTS`). Muốn **thêm cột** vào bảng đã có thì thêm một dòng `ALTER TABLE ... ADD COLUMN IF NOT EXISTS ...` ở cuối `schema.sql` (như cột `cv_file_id`): máy mới và DB đang chạy đều nhận được khi backend khởi động.
- Muốn thêm một tình trạng: sửa đủ 3 nơi `backend/app/statuses.py`, `CHECK` trong `database/schema.sql` (cần `ALTER TABLE` trên DB cũ) và `STATUSES` trong `frontend/js/applications.js`.

## Kho CV (chỉ chủ trang)

Vào `/admin/cv.html` (có liên kết "Kho CV" ở trang quản lý và trang theo dõi). Tải lên các bản CV, đặt tên và ghi chú, tải về hoặc xoá khi cần.

- Chỉ nhận **PDF và Word (.docx)**, tối đa **5 MB** mỗi file; loại file được kiểm tra bằng nội dung, không phải đuôi tên.
- Không giữ phiên bản cũ: tải bản mới là một dòng mới.
- Ở trang theo dõi ứng tuyển, mỗi job có ô "CV đã dùng". Xoá một CV thì các job đang dùng nó về "chưa chọn", job không bị xoá.
- File nằm trong volume `uploads` (thư mục `cv/`), bảng `cv_files` chỉ giữ thông tin. **Sao lưu volume này cùng với DB** (xem mục Sao lưu).
- CV không có đường truy cập công khai: mọi route đều cần đăng nhập.

## Chạy test

```powershell
docker compose run --rm backend pytest -q
```

## Sao lưu

```powershell
docker compose exec -T db pg_dump -U portfolio portfolio > backup.sql
```

Ảnh chân dung và **các file CV** nằm trong volume `uploads`; ảnh tải lại được từ trang quản lý, còn CV thì không có bản khác, nên cần sao lưu:

```powershell
docker compose cp backend:/data/uploads ./uploads-backup
```

## Bảo mật cần nhớ

- `.env` chứa hash mật khẩu và khoá phiên: không đưa vào Git (đã có trong `.gitignore`).
- Cơ sở dữ liệu không mở cổng ra máy; chỉ backend nói chuyện được với nó.
- Khi đưa lên mạng thật: dùng HTTPS và đặt `SESSION_COOKIE_SECURE=True` cho cookie đăng nhập.
- Các giai đoạn sau (nhập kết quả jobfit-graph, gợi ý tình trạng từ email) nằm trong `docs/superpowers/specs/`.
