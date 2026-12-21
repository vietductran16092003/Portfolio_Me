# Giai đoạn 2b — Kho CV (thiết kế ngắn)

Thuộc dự án portfolio ([thiết kế chung](2026-12-21-portfolio-design.md), giai đoạn 2). Chủ trang đã duyệt hướng A và các điểm dưới đây.

## Mục đích
Chủ trang lưu nhiều bản CV (ví dụ "CV DevOps", "CV IT Support – tiếng Anh"), tải về khi cần, và ghi rõ mỗi lần ứng tuyển đã nộp bản nào.

## Phạm vi
- **Có:** tải CV lên, danh sách, sửa tên/ghi chú, tải về, xoá; chọn CV cho từng lần ứng tuyển và hiện cột "CV" ở bảng theo dõi.
- **Không (chủ trang đã loại):** xem trước CV, giữ phiên bản cũ của cùng một CV.
- **Không (giai đoạn sau):** đọc nội dung CV để so khớp job (giai đoạn 3).
- **Không bao giờ:** đường truy cập công khai tới CV. CV chứa thông tin cá nhân.

## Cách làm đã chọn
Các cách đã cân nhắc: **A** file nằm trong volume `uploads`, DB chỉ giữ thông tin (chọn, cùng kiểu với ảnh chân dung); **B** lưu nội dung file trong PostgreSQL (`bytea`): một nơi duy nhất nhưng DB phình ra và khác kiểu ảnh.

## Thiết kế
- Bảng `cv_files`: `id`, `name` (bắt buộc), `note`, `kind` (`pdf` hoặc `docx`), `size` (byte), `stored_name` (chuỗi ngẫu nhiên, tên file thật trong `UPLOAD_DIR/cv/`), `uploaded_at`.
- Bảng `applications` thêm cột `cv_file_id` (có thể trống) tham chiếu `cv_files(id)` với `ON DELETE SET NULL`: xoá một CV thì job đang dùng nó về "chưa chọn", không xoá job. Cột thêm bằng `ALTER TABLE ... ADD COLUMN IF NOT EXISTS` trong `schema.sql` nên áp được cho DB đang chạy khi backend khởi động.
- API (đều cần đăng nhập, dưới `/api/admin/cv`): danh sách, tải lên (multipart: `file`, `name`, `note`), sửa tên/ghi chú, xoá, tải về.
- Chấp nhận PDF và `.docx`, nhận diện bằng nội dung file (không tin tên hay đuôi), tối đa 5 MB mỗi file.
- Tên file khi tải về lấy theo tên bạn đặt kèm đuôi đúng loại, được làm sạch.
- Thứ tự an toàn: tải lên thì ghi file trước rồi mới ghi DB (DB lỗi thì xoá file vừa ghi); xoá thì xoá dòng DB trước rồi mới xoá file.
- Trang `/admin/cv.html`; form sửa job ở trang theo dõi có ô chọn CV; bảng có cột "CV".

## Quyết định của người làm (có thể đổi)
- Giới hạn 5 MB chỉ áp cho route tải CV (hiện Flask và nginx đang giới hạn 3 MB).
- Một CV đang được job dùng vẫn xoá được (job chuyển về chưa chọn), có cảnh báo xác nhận ở giao diện.
