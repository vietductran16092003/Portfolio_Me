# Portfolio + theo dõi ứng tuyển — thiết kế

Ngày: 2026-12-21 · Chủ dự án: Trần Việt Đức

## 1. Mục đích

Một trang web có hai mặt:
- **Công khai:** ai có link cũng xem được portfolio giới thiệu kỹ năng, dự án, kinh nghiệm.
- **Riêng tư:** chỉ chủ trang đăng nhập mới dùng được phần theo dõi các nơi đã ứng tuyển, kho CV, và danh sách job phù hợp lấy từ skill `jobfit-graph`.

Lý do cần backend và cơ sở dữ liệu: phần riêng tư phải lưu dữ liệu và giấu khỏi người lạ. Một trang tĩnh không làm được điều đó.

## 2. Đã có sẵn (đầu vào)

`portfolio-website.zip` gồm:
- `index.html`: giao diện hoàn chỉnh (sáng/tối, tab theo vị trí, dự án nổi bật, kinh nghiệm), đọc dữ liệu từ `window.SITE`.
- `content.js`: toàn bộ nội dung, gồm 5 vị trí, 10 dự án, kinh nghiệm, học vấn, số liệu nổi bật.
- `sua.html`: trang sửa nội dung, tải `content.js` về. Sẽ được thay bằng trang quản lý.

## 3. Mục tiêu, không phải mục tiêu, điều phải tránh

**Mục tiêu**
- Cấu trúc ba phần tách biệt: `frontend/` (giao diện), `backend/` (mã API), cơ sở dữ liệu là dịch vụ riêng.
- Giữ nguyên thiết kế giao diện công khai đã làm.
- Theo dõi ứng tuyển với các trường chủ trang nêu: tên job, ngày đăng tin, hạn nộp, ngày nộp, tình trạng.
- Lưu nhiều bản CV và gắn bản CV vào từng lần ứng tuyển.
- Nhập kết quả `jobfit-graph` để thấy job phù hợp và chuyển job sang danh sách theo dõi.
- Cập nhật tình trạng từ email theo kiểu bán tự động: hệ thống gợi ý, **chủ trang xác nhận**.

**Không phải mục tiêu (lúc này)**
- Không có đăng ký cho người khác; chỉ một chủ trang.
- Không tự đọc hộp thư Gmail.
- Backend không tự chạy `jobfit-graph` hay gọi Claude API (skill chạy trong Claude Code của chủ trang).
- Chưa quyết định nơi triển khai thật; trước mắt chạy cục bộ bằng Docker Compose.

**Điều phải tránh (thất bại dù chạy được)**
- Dữ liệu ứng tuyển, CV hoặc điểm phù hợp lọt ra người xem công khai.
- Trạng thái ứng tuyển bị đổi mà chủ trang chưa xác nhận.
- Lộ mật khẩu, khoá bí mật hay email cá nhân trong mã nguồn (không đưa vào Git).

## 4. Các hướng đã cân nhắc

| | Mô tả | Được / Mất |
|---|---|---|
| **A (đã chọn, rút gọn công cụ theo mục 7)** | Giữ giao diện hiện có; backend Flask + SQL thuần; PostgreSQL; Docker Compose | Giữ công sức đã làm, dùng công nghệ đã biết, ít code nhất. Trang quản lý bằng JS thuần hơi thủ công. |
| B | Viết lại giao diện bằng Next.js | Quản lý đẹp hơn nhưng phải dựng lại giao diện đã xong, người xem công khai không thấy lợi. |
| C | Dùng Supabase | Gần như không cần backend, trái yêu cầu đưa cấu trúc code vào `backend/`, phụ thuộc bên ngoài. |

Chủ trang chọn **A**. Nếu trang quản lý phình to, có thể đổi riêng phần đó sang Next.js mà không động tới backend hay DB.

## 5. Thiết kế (hướng A)

### Cấu trúc thư mục
```
D:\ME
├─ frontend/    index.html (công khai), login.html, admin/ (JS thuần), nginx.conf, Dockerfile
├─ backend/     app Flask: routes, models, auth, services, migrations, Dockerfile
├─ database/    cấu hình/khởi tạo PostgreSQL (container riêng, dữ liệu trong volume)
├─ docker-compose.yml
└─ docs/
```

### Ba dịch vụ (Docker Compose)
- **frontend**: nginx phục vụ file tĩnh; chuyển `/api/*` sang backend.
- **backend**: Flask + psycopg (SQL thuần); chỉ backend nói chuyện với DB.
- **db**: PostgreSQL, volume riêng, không mở cổng ra ngoài.

### Dữ liệu chính
- `profile_content`: nội dung portfolio (vị trí, dự án, kinh nghiệm, học vấn, số liệu), nạp ban đầu từ `content.js`.
- `applications`: tên job, công ty, link tin, ngày đăng, hạn nộp, ngày nộp, tình trạng, bản CV đã dùng, ghi chú, điểm/skill khớp/thiếu (nếu có từ jobfit).
- `application_status_history`: mỗi lần đổi tình trạng, kèm thời điểm và nguồn (tay hay gợi ý từ email).
- `cv_files`: tên, ghi chú, đường dẫn file, ngày tải.
- `job_leads`: job phù hợp nhập từ jobfit-graph, chờ chuyển sang theo dõi.

### API (tóm tắt)
- Công khai (chỉ đọc): `GET /api/portfolio`.
- Cần đăng nhập: đăng nhập/đăng xuất; CRUD portfolio, applications, CV; tải CV lên/xuống; `job_leads`; gợi ý tình trạng từ email.
- Nhập jobfit: `POST /api/leads/import` nhận JSON theo mẫu của `export_excel.py`, bảo vệ bằng đăng nhập hoặc khoá bí mật.

### Cập nhật tình trạng qua email (bán tự động)
Chủ trang dán nội dung email vào trang quản lý, chọn job. Backend gợi ý tình trạng mới bằng từ khoá (vd "mời phỏng vấn", "rất tiếc", "offer"). Chủ trang xem gợi ý rồi bấm xác nhận hoặc sửa; chỉ sau khi xác nhận tình trạng mới đổi.

### Đăng nhập
Một tài khoản chủ trang. Mật khẩu đặt qua biến môi trường (băm, không lưu thô), phiên đăng nhập bằng cookie HttpOnly. Không có trang đăng ký. Mọi route riêng tư từ chối khi chưa đăng nhập.

## 6. Giai đoạn

1. Portfolio công khai chạy qua frontend/backend/DB + đăng nhập + trang sửa nội dung.
2. Theo dõi ứng tuyển + kho CV.
3. Nhập kết quả jobfit-graph, chuyển lead sang theo dõi.
4. Gợi ý tình trạng từ email.

Mỗi giai đoạn chạy được độc lập trước khi sang giai đoạn kế; giai đoạn 1 là bản kế hoạch triển khai đầu tiên.

## 7. Dễ sửa (yêu cầu của chủ trang, ưu tiên cao)

**Dễ sửa code** (chủ trang muốn tự đọc và chỉnh, backend bằng Python):
- Flask + `psycopg` viết SQL thuần. **Không dùng SQLAlchemy và không dùng công cụ migration.**
- Cấu trúc cơ sở dữ liệu nằm trong một file `database/schema.sql`, có thêm file `seed` nạp nội dung từ `content.js`.
- Mỗi tính năng một file ngắn trong `backend/routes/` (portfolio, applications, cv, leads, auth); mỗi file chỉ làm một việc và có chú thích tiếng Việt ở chỗ khó.
- Frontend không có bước build (HTML + JS thuần, không npm), sửa file là thấy ngay.
- Có một `README` ngắn: chạy thế nào, file nào lo việc gì, muốn thêm trường mới thì sửa ở đâu.

**Dễ sửa nội dung:**
- Một trang quản lý duy nhất, có đủ các mục (thông tin chung, vị trí, dự án, kinh nghiệm), thêm/sửa/xoá/đổi thứ tự bằng form.
- Bấm Lưu là trang công khai đổi ngay; không còn bước tải file rồi đẩy lên GitHub.
- Có nút "Xem trước" để xem trang công khai trước khi lưu.
- Ảnh chân dung tải lên trực tiếp từ trang quản lý.

## 7b. Song ngữ Việt / Anh (chủ trang đã duyệt)

- **Phạm vi:** toàn bộ trang công khai song ngữ. Phần riêng tư (theo dõi ứng tuyển, CV, jobfit, trang quản lý) chỉ tiếng Việt.
- **Nút chuyển** `VI | EN` ở thanh trên. Lần đầu chọn theo ngôn ngữ trình duyệt, sau đó nhớ lựa chọn; link hỗ trợ `?lang=en` / `?lang=vi`.
- **Nhãn giao diện** nằm trong file từ điển riêng (`vi` / `en`).
- **Nội dung** trong DB: mỗi trường chữ có bản Việt và bản Anh. API công khai nhận tham số ngôn ngữ; trường thiếu bản Anh thì trả bản Việt (không bao giờ trống).
- **Trang quản lý** hiện hai ô Việt/Anh cạnh nhau cho mỗi trường, cảnh báo khi thiếu bản Anh.
- **Bản dịch ban đầu:** người xây dịch nội dung hiện có sang tiếng Anh làm bản nháp; chủ trang đọc và chỉnh trước khi công khai.
- **Không dịch:** tên riêng, tên công nghệ, link; ngày tháng chỉ đổi định dạng.
- Thuộc giai đoạn 1.

## 8. Quyết định do người viết thiết kế tự chọn (chủ trang có thể đổi)

- Flask + psycopg (SQL thuần) + PostgreSQL, Docker Compose.
- Tình trạng: Đã lưu · Đã nộp · Đang xét · Phỏng vấn · Offer · Từ chối · Rút.
- CV lưu là file trên volume của backend (PDF/DOCX, tối đa 5 MB), thông tin file nằm trong DB.
- Gợi ý từ email dùng luật từ khoá, không gọi Claude API.
- Ngôn ngữ giao diện: tiếng Việt.
- Mật khẩu chủ trang và khoá nhập jobfit đặt qua `.env` (không commit).

## 9. Để người xây tự quyết

Cách đóng gói giao diện quản lý, kiểu bảng/bộ lọc trong trang theo dõi, cấu trúc test, cách đặt tên bảng và route chi tiết.
