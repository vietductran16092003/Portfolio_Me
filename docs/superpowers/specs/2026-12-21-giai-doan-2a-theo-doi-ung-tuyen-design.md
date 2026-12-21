# Giai đoạn 2a — Theo dõi ứng tuyển (thiết kế ngắn, đã được chủ trang duyệt)

Ngày: 2026-12-21. Nằm trong `2026-12-21-portfolio-design.md` (mục 5, 6); kho CV là giai đoạn 2b làm sau.

## Mục đích
Chủ trang ghi lại các nơi đã ứng tuyển và thấy ngay: tên job, ngày đăng tin, hạn nộp, ngày nộp, tình trạng. Chỉ chủ trang thấy; không lộ ra trang công khai; giao diện tiếng Việt.

## Mục tiêu / không phải mục tiêu / điều phải tránh
- Mục tiêu: thêm, sửa, xoá một lần ứng tuyển; đổi tình trạng và lưu lịch sử; lọc theo tình trạng, sắp xếp theo hạn nộp; cảnh báo hạn nộp gần.
- Không làm lúc này: kho CV và cột bản CV đã dùng (2b), nhập từ jobfit-graph (giai đoạn 3), gợi ý từ email (giai đoạn 4).
- Phải tránh: dữ liệu theo dõi xuất hiện ở bất kỳ route công khai nào; đổi tình trạng mà không ghi lịch sử.

## Cách làm (một hướng hợp lý)
Bảng SQL thật với cột ngày (cần lọc và sắp xếp theo ngày; JSON như nội dung portfolio sẽ khó). Còn lại theo đúng mẫu giai đoạn 1: Flask + SQL thuần trong `backend/app/routes/`, JS thuần ở frontend, cần đăng nhập, chú thích tiếng Việt.

## Dữ liệu
- `applications`: `id`, `title` (bắt buộc), `company`, `link`, `posted_date`, `deadline`, `applied_date` (kiểu `date`, được để trống), `status`, `notes`, `created_at`.
- `application_status_history`: `id`, `application_id` (xoá theo khi xoá job), `old_status` (trống khi tạo), `new_status`, `changed_at`, `source` (`manual`; giai đoạn 4 thêm nguồn email).
- Tình trạng hợp lệ: Đã lưu · Đã nộp · Đang xét · Phỏng vấn · Offer · Từ chối · Rút. Mặc định khi tạo: Đã lưu.

## API (mọi route cần đăng nhập, trả 401 nếu chưa)
Danh sách (có lọc `status`, sắp xếp theo hạn nộp hoặc ngày tạo), thêm, sửa, xoá, đổi tình trạng, xem lịch sử một job. Kiểm tra: `title` không rỗng; ngày đúng dạng `YYYY-MM-DD`; `link` rỗng hoặc bắt đầu `http://`/`https://`; `status` thuộc danh sách trên.

## Giao diện
Trang `/admin/applications.html` (liên kết từ trang quản lý hiện có): bảng gồm Tên job, Công ty, Đăng, Hạn nộp, Đã nộp, Tình trạng; có lọc tình trạng và sắp xếp theo hạn nộp. Bấm một dòng để mở form sửa và xem lịch sử. Hạn nộp trong vòng 3 ngày (kể cả hôm nay) và tình trạng là Đã lưu thì tô màu cảnh báo; hạn đã qua thì hiện "Quá hạn".

## Quyết định do người viết tự chọn (chủ trang có thể đổi)
- Đổi tình trạng sang **Đã nộp** mà ngày nộp còn trống thì tự điền ngày hôm nay (sửa lại được).
- Ngày tính theo giờ Việt Nam (Asia/Ho_Chi_Minh) khi so hạn nộp.
- Cảnh báo chỉ áp cho tình trạng Đã lưu (chưa nộp).

## Để người xây tự quyết
Tên route chi tiết, kiểu bảng/bộ lọc, cách hiện lịch sử.
