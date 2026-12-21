# Làm lại giao diện trang công khai: Editorial sáng (thiết kế ngắn)

Chủ trang chọn hướng **A. Editorial sáng** trong ba hướng (A editorial, B tối kỹ thuật, C bento).

## Mục đích
Trang công khai có cá tính của một người làm nghề cẩn thận, thay vì nền trắng chung chung; dễ đọc lướt trên điện thoại khi nhà tuyển dụng xem.

## Phạm vi
- **Đổi:** `frontend/css/site.css` (gần như viết lại) và `frontend/js/render.js` (chỉ thêm liên kết "Bỏ qua tới nội dung" và `id="main"`; một chuỗi `skipLink` mới trong `ui.json` cho cả hai ngôn ngữ).
- **Không đổi:** dữ liệu, API, nút chuyển VI/EN, mục chọn vai trò, trang quản lý, tên lớp CSS đang dùng (để `preview.html` và trang quản lý vẫn khớp).
- **Không làm:** thư viện ngoài, tải font từ mạng, npm. Font dùng bộ chữ có sẵn trên máy để trang không phụ thuộc mạng.

## Thiết kế
- **Màu (sáng):** nền kem `#f6f1e7`, thẻ `#fffdf8`, chữ `#1b1a17`, chữ phụ `#5f5a50`, đường kẻ `#ded6c6`, màu nhấn xanh đậm `#1d3f9e`. **Tối** (tự theo máy): nền `#14130f`, chữ `#f1ece0`, nhấn `#9db4ff`. Tương phản chữ thường ≥ 4,5:1 ở cả hai chế độ.
- **Chữ:** tiêu đề và con số dùng serif (Iowan Old Style, Palatino, Georgia, có đủ dấu tiếng Việt), nội dung dùng chữ không chân của hệ thống, nhãn công nghệ giữ chữ đơn cách.
- **Bố cục:** vùng chứa rộng 1040px; tiêu đề phần có số thứ tự bằng bộ đếm CSS ("01 — …") và đường kẻ mảnh; dự án nổi bật là thẻ lớn có số thứ tự; số liệu hiển thị dạng serif lớn.
- **Tương tác:** vùng bấm tối thiểu 44px (menu, tab, nút), viền focus rõ, chuyển động 150–250 ms chỉ dùng `opacity`/`transform`, tắt hẳn khi máy bật giảm chuyển động.
- **Điện thoại (375px):** một cột, không cuộn ngang, menu cuộn ngang được nếu hẹp.

## Quyết định của người làm
- Không tải Google Fonts để trang chạy được khi mất mạng và không gửi dữ liệu người truy cập ra ngoài; đổi lại font phụ thuộc máy người xem (có dự phòng).
