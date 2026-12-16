# Quy ước chung (cả nhóm đọc trước)

> Tài liệu của **giai đoạn thu thập** (10/11/2026), giữ lại để lưu cách chia việc. Đường dẫn trong thư mục này là bản kế hoạch lúc đó. Project hiện dùng: `data/raw/runs.csv`, `data/reference/`, `data/processed/Dataset_raw.csv` (thay cho `final/dataset_final.csv`) và `docs/mo_ta_du_lieu.md` (thay cho `DATA_CARD.md`).

Đồ án: đo điện năng suy luận của mô hình AI, ghép với số liệu bài báo và giá điện Việt Nam.
Hạn: nộp dataset trong 1 ngày.

## Ai làm gì

| Thành viên | Vai trò | File phụ trách | Sản phẩm |
|---|---|---|---|
| A | Đo | `01_thanh_vien_A_do.md` | `raw/runs.csv` |
| B | Tham chiếu | `02_thanh_vien_B_tham_chieu.md` | `reference/luccioni_table2.csv`, `reference/constants.csv` |
| C | Ghép và mô tả | `03_thanh_vien_C_ghep_mo_ta.md` | `final/dataset_final.csv`, `DATA_CARD.md` |

## Thư mục dùng chung (Google Drive, chia sẻ quyền sửa cho cả 3)

```
ai_energy/
  raw/runs.csv                  (A ghi, người khác chỉ đọc)
  reference/luccioni_table2.csv (B ghi)
  reference/constants.csv       (B ghi)
  final/dataset_final.csv       (C ghi)
  notebooks/                    (notebook đo của A, notebook ghép của C)
  DATA_CARD.md                  (C viết, A và B bổ sung phần của mình)
```

## Ba thứ không ai được tự ý đổi

Đổi một trong ba thứ này sẽ làm hỏng việc của người khác. Muốn đổi phải báo nhóm trước.

1. **Tên 5 task** (viết đúng từng chữ, chữ thường):
   `text classification`, `question answering`, `image classification`, `text generation`, `summarization`
   Đây là khoá để ghép số đo của A với bảng của B.
2. **Tên 16 cột của `runs.csv`**:
   `timestamp, task, model, params_million, batch_size, input_len, output_len, n_queries, run_id, device, seconds, kwh, gpu_kwh, cpu_kwh, ram_kwh, gpu_kwh_nvml`
3. **Tên cột và đơn vị của hai file tham chiếu** (xem file của B).

## Sơ đồ ảnh hưởng

| Từ | Đến | Ảnh hưởng |
|---|---|---|
| B | A | B kiểm tra 12 tên mô hình còn tồn tại. Tên sai thì A mất một mô hình khi chạy. |
| A | C | C viết code dựa trên tên cột của A. A đổi cột hoặc danh sách mô hình thì code của C lỗi. |
| A | B | A thêm task mới thì B phải thêm dòng tương ứng trong bảng Luccioni. |
| B | C | C nhân số đo với hằng số của B. Sai đơn vị là sai toàn bộ cột CO2 và VND. |
| C | A | Quy tắc loại dòng của C (ví dụ lần đo dưới 2 giây) có thể buộc A đo lại một số cấu hình. |
| C | B | C cần nguồn trích dẫn đầy đủ của B để viết trang mô tả. |

## Các mốc trong ngày

| Mốc | Việc phải xong | Ai giao cho ai |
|---|---|---|
| 1 (sau khoảng 1 giờ) | Chạy thử 93 dòng; 12 tên mô hình đã kiểm tra | A giao `runs.csv` bản thử cho C; B báo A tên mô hình sai |
| 2 (sau khoảng 2 giờ) | Hai file tham chiếu; notebook ghép chạy được trên bản thử | B giao cho C; C báo A các cấu hình cần sửa |
| 3 (khi chạy thật xong) | `runs.csv` đủ khoảng 1.000 dòng | A giao cho C |
| 4 (trước hạn 2 giờ) | `dataset_final.csv` và `DATA_CARD.md` | C gửi cả nhóm đọc lại |

Mốc 1 quan trọng nhất: C không chờ A chạy xong mới bắt đầu, mà viết code trên bản thử 93 dòng.

## Điều cả nhóm cần hiểu giống nhau

- 1.023 dòng là 93 cấu hình x 11 lần lặp. Các lần lặp không độc lập. Không viết ở đâu rằng có "1.023 mẫu độc lập".
- Chỉ cột `seconds` và các cột `*kwh` là số tự đo. Các cột khác là điều kiện đo, tính toán, hoặc lấy từ nguồn ngoài.
- Không sửa tay bất kỳ file CSV nào. Mọi thay đổi đi qua code.
