# Thành viên A: Đo điện năng

Sản phẩm: `ai_energy/raw/runs.csv`, khoảng 1.000 dòng, 16 cột.
Công cụ: Google Colab (T4 GPU), notebook `do_dien_ai_colab.ipynb`.

## Việc cần làm

1. Tải notebook lên Colab, bật T4 GPU, chạy ô 1 (cấp quyền Drive, dùng thư mục `ai_energy` chung của nhóm).
2. Chạy thử: để `REPEATS = 1`, chạy ô 2 đến ô 5. Kết quả 93 dòng.
3. Ghi lại: số phút chạy thử, các dòng `[LỖI]` và `[BỎ QUA MÔ HÌNH]`.
4. Gửi ngay bản thử cho C (mốc 1), kèm số phút và danh sách lỗi.
5. Sửa danh sách mô hình theo phản hồi của B (tên sai) và C (cấu hình đo quá ngắn).
6. Chạy thật: đổi `REPEATS = 11`, chạy lại ô 2 và ô 4. Giữ tab Colab mở.
7. Nếu Colab ngắt: chạy lại ô 1 đến ô 4, code tự bỏ qua dòng đã có.
8. Khi xong, chạy ô 5 và báo nhóm: số dòng, số lần đo dưới 2 giây, tương quan `gpu_kwh` với `gpu_kwh_nvml`.
9. Viết đoạn "Cách đo" cho `DATA_CARD.md`: GPU nào, mỗi lần đo gồm bao nhiêu batch, dữ liệu vào là gì, thứ tự chạy được xáo ngẫu nhiên.

## Việc của bạn ảnh hưởng đến người khác

| Nếu bạn | Thì | Cách tránh |
|---|---|---|
| Đổi tên cột hoặc thêm bớt cột trong `runs.csv` | Notebook ghép của C lỗi | Không đổi. Bắt buộc đổi thì báo C trước khi chạy thật. |
| Đổi tên task trong `MODELS` | Ghép với bảng Luccioni của B bị hụt, cột Luccioni trống | Giữ đúng 5 tên trong file quy ước chung |
| Thêm hoặc bỏ mô hình | Số dòng và bảng mô tả của C thay đổi; nếu là task mới thì B phải bổ sung | Báo cả B và C |
| Giao bản thử muộn | C không thể bắt đầu, cả nhóm trễ | Giao ngay khi có 93 dòng, kể cả khi còn lỗi |
| Chạy trên GPU khác T4 ở một phần dữ liệu | Số đo giữa các phần không so sánh được | Kiểm tra cột `device` chỉ có một giá trị; nếu có hai thì báo C |
| Xoá hoặc sửa tay `runs.csv` | Mất dữ liệu thô, mất bằng chứng tự đo | Không sửa tay. Muốn đo lại thì đổi tên file cũ rồi chạy mới. |

## Bạn bị ảnh hưởng bởi

- **B**: B kiểm tra 12 tên mô hình trên Hugging Face. Chờ B xác nhận trước khi chạy thật.
- **C**: sau khi xem bản thử, C có thể yêu cầu tăng số batch cho cấu hình đo quá ngắn (sửa `N_BATCHES_PLAIN`, `N_BATCHES_GEN` ở ô 2). Phải sửa trước khi chạy thật, vì sửa sau thì các dòng cũ và mới khác điều kiện.

## Tuỳ chọn tăng tốc

Nếu chạy thử cho thấy lượt thật quá dài, B có thể chạy song song một nửa danh sách mô hình trên tài khoản Colab khác. Điều kiện: cùng loại GPU (xem dòng `GPU:` ở ô 3), ghi ra file riêng (`runs_B.csv`), và C là người nối hai file bằng code.
