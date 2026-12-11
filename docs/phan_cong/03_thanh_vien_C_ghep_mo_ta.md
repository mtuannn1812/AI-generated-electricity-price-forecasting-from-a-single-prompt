# Thành viên C: Làm sạch, ghép và mô tả dữ liệu

Sản phẩm: `ai_energy/final/dataset_final.csv` và `ai_energy/DATA_CARD.md`.
Công cụ: Colab hoặc Jupyter với pandas.

Bạn là điểm cuối của dây chuyền: lỗi của A và B sẽ lộ ra ở chỗ bạn, nên bạn cũng là người kiểm tra chất lượng.

## Việc cần làm

### 1. Viết notebook ghép trên bản thử (bắt đầu ngay khi A giao 93 dòng)

Không chờ A chạy xong. Notebook đọc ba file và xuất một file:

1. Đọc `raw/runs.csv`, `reference/luccioni_table2.csv`, `reference/constants.csv`.
2. Kiểm tra: đủ 16 cột, cột `device` chỉ có một giá trị, không có `kwh` âm hoặc bằng 0.
3. Làm sạch: đánh dấu lần đo có `seconds < 2`; đánh dấu ngoại lai trong từng cấu hình (ví dụ lệch quá 3 lần độ lệch chuẩn so với trung vị của cấu hình). Ghi số dòng bị loại và lí do.
4. Tính cột mới:
   - `wh_per_query = kwh * 1000 / n_queries`
   - `co2_g = kwh * grid_emission_g_per_kwh`
   - `vnd_per_1000q = wh_per_query * evn_price_vnd_per_kwh` (vì 1 Wh/query = 1 kWh/1.000 query)
5. Ghép cột `luccioni_kwh_per_1000q` theo khoá `task` (ghép trái). Sau khi ghép, kiểm tra không còn ô trống ở cột này.
6. Xuất `final/dataset_final.csv`.
7. Xuất thêm `final/dataset_by_config.csv`: gộp 11 lần lặp thành trung bình và độ lệch chuẩn, 93 dòng. File này dùng cho phần ML sau này.

### 2. Báo lại A sau khi xem bản thử (mốc 2)

Liệt kê cấu hình có `seconds < 2` để A tăng số batch trước khi chạy thật.

### 3. Chạy lại notebook trên dữ liệu đầy đủ (mốc 3)

### 4. Viết `DATA_CARD.md` (1 trang)

- Mục đích và câu hỏi của đồ án.
- Bảng mô tả từng cột: tên, ý nghĩa, đơn vị, loại (tự đo / điều kiện đo / tính toán / nguồn ngoài).
- Cách đo (A viết), nguồn tham chiếu (B viết).
- Các bước làm sạch, số dòng trước và sau.
- Cấu trúc dữ liệu: bao nhiêu mô hình, cấu hình, lần lặp; các lần lặp không độc lập.
- Hạn chế: một loại GPU; đầu vào là văn bản mẫu và ảnh ngẫu nhiên; điện CPU và RAM là ước lượng; không đại diện cho hệ thống thương mại.

## Việc của bạn ảnh hưởng đến người khác

| Nếu bạn | Thì | Cách tránh |
|---|---|---|
| Báo cấu hình đo quá ngắn sau khi A đã chạy thật | A phải đo lại, mất hàng giờ | Xem bản thử và báo A ngay ở mốc 2 |
| Sửa trực tiếp `runs.csv` hoặc file của B | Mất dữ liệu thô, kết quả không tái lập được | Chỉ đọc. Mọi thay đổi nằm trong notebook của bạn. |
| Xoá dòng mà không ghi lại | Nhóm không giải thích được vì sao thiếu dòng | Thêm cột đánh dấu và lí do, hoặc ghi số dòng loại vào trang mô tả |
| Tự đổi tên task hay tên cột cho đẹp | Lệch với mô tả của A và B | Giữ nguyên tên gốc; cần đổi thì đổi ở bước xuất cuối và ghi rõ |
| Phát hiện lỗi nguồn của B mà tự sửa số | Số trong file lệch với nguồn trích dẫn | Báo B sửa file tham chiếu, rồi chạy lại notebook |

## Bạn bị ảnh hưởng bởi

- **A**: tên cột, danh sách mô hình, thời điểm giao bản thử và bản đầy đủ. Nếu cột `device` có hai giá trị, hỏi A trước khi ghép.
- **B**: tên cột, đơn vị và giá trị hằng số. Tự kiểm tra nhanh: `wh_per_query` của phân loại văn bản phải nhỏ hơn của sinh văn bản; nếu cột VND ra số vô lí thì nghi ngờ đơn vị trước.
- **Cả hai**: trang mô tả cần đoạn viết của A và B. Nhắc họ ở mốc 3.

## Kiểm tra trước khi nộp

- [ ] `dataset_final.csv` mở được, không có cột trống ngoài `input_len` và `output_len` (trống theo thiết kế).
- [ ] Số dòng trong file khớp với số ghi trong trang mô tả.
- [ ] Chạy lại notebook từ đầu ra đúng file đó.
- [ ] Mọi cột có nguồn ngoài đều có trích dẫn.
- [ ] Thư mục `raw/` còn nguyên file gốc của A.
