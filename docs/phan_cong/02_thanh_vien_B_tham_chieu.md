# Thành viên B: Số liệu tham chiếu

Sản phẩm: `ai_energy/reference/luccioni_table2.csv` và `ai_energy/reference/constants.csv`.
Công cụ: trình duyệt, Google Sheets hoặc Excel (xuất ra CSV).

## Việc cần làm

### 1. Kiểm tra tên mô hình (làm đầu tiên, A đang chờ)

Dán từng tên dưới đây vào ô tìm kiếm của huggingface.co. Tên nào không tồn tại thì tìm mô hình thay thế cùng task, kích thước tương đương, rồi báo A.

```
distilbert-base-uncased-finetuned-sst-2-english
textattack/bert-base-uncased-SST-2
distilbert-base-cased-distilled-squad
deepset/roberta-base-squad2
microsoft/resnet-18
microsoft/resnet-50
google/vit-base-patch16-224
distilgpt2
gpt2
gpt2-medium
t5-small
sshleifer/distilbart-cnn-12-6
```

### 2. Chép Bảng 2 của Luccioni

Nguồn: Luccioni, Jernite, Strubell (2024), "Power Hungry Processing: Watts Driving the Cost of AI Deployment?", arXiv 2311.16863. Tìm bảng năng lượng trung bình trên 1.000 lượt suy luận theo task.

File `luccioni_table2.csv`, chép đủ 10 task của bài báo:

| Cột | Nội dung | Đơn vị |
|---|---|---|
| `task` | Tên task, chữ thường | |
| `luccioni_kwh_per_1000q` | Giá trị trung bình | kWh trên 1.000 query |
| `luccioni_std` | Độ lệch chuẩn | kWh trên 1.000 query |
| `source` | Tên bài, số bảng, số trang, phiên bản arXiv | |

Tự kiểm tra: phân loại văn bản khoảng 0,002 và sinh ảnh khoảng 2,9. Nếu số bạn chép lệch xa hai mốc này thì bạn đang đọc nhầm bảng hoặc nhầm đơn vị.

### 3. Tra hai hằng số

File `constants.csv`:

| Cột | Nội dung |
|---|---|
| `name` | `evn_price_vnd_per_kwh` hoặc `grid_emission_g_per_kwh` |
| `value` | Con số |
| `unit` | `VND/kWh` hoặc `gCO2/kWh` |
| `source_url` | Đường dẫn văn bản gốc |
| `date_accessed` | Ngày tra |
| `note` | Lựa chọn của bạn và lí do |

- **Giá điện**: lấy từ biểu giá bán lẻ điện hiện hành của EVN hoặc Bộ Công Thương. Giá điện có nhiều bậc và nhiều nhóm khách hàng; chọn một mức (gợi ý: giá bán lẻ bình quân) và ghi lí do vào `note`.
- **Hệ số phát thải lưới điện Việt Nam**: lấy từ công bố chính thức của Bộ Tài nguyên và Môi trường (nay thuộc Bộ Nông nghiệp và Môi trường). Chú ý nguồn thường ghi theo tCO2/MWh; 1 tCO2/MWh = 1.000 gCO2/kWh.

### 4. Viết đoạn "Nguồn tham chiếu" cho `DATA_CARD.md`

Trích dẫn đầy đủ ba nguồn, kèm một câu về hạn chế: Luccioni đo trên GPU A100 với mô hình khác, nên số của họ chỉ để so thứ hạng.

## Việc của bạn ảnh hưởng đến người khác

| Nếu bạn | Thì | Cách tránh |
|---|---|---|
| Kiểm tra tên mô hình muộn | A chạy thật với tên sai, mất dữ liệu của mô hình đó | Làm việc 1 trước tiên, báo A trong 30 phút |
| Viết tên task khác với A (ví dụ `Text Classification`, `text-classification`) | C ghép bị hụt, cột Luccioni trống | Dùng đúng 5 tên trong file quy ước chung cho 5 task nhóm đo |
| Nhầm đơn vị (Wh thay vì kWh, tCO2/MWh thay vì g/kWh) | Toàn bộ cột `co2_g` và `vnd_per_1000q` của C sai 1.000 lần | Điền cột `unit`, tự kiểm tra bằng hai mốc ở việc 2 |
| Đổi tên cột hoặc tên hằng số | Code của C lỗi | Giữ đúng tên trong file này |
| Không ghi nguồn hoặc ngày tra | C không viết được trang mô tả, nhóm mất điểm về nguồn gốc dữ liệu | Điền `source`, `source_url`, `date_accessed` cho mọi dòng |
| Đổi giá trị hằng số sau khi C đã ghép | File cuối lệch với trang mô tả | Báo C để chạy lại notebook ghép |

## Bạn bị ảnh hưởng bởi

- **A**: nếu A thêm task ngoài 5 task ban đầu, bạn phải bảo đảm task đó có trong `luccioni_table2.csv` với đúng tên A dùng.
- **C**: C có thể hỏi lại nguồn hoặc đơn vị khi viết trang mô tả. Giữ sẵn ảnh chụp bảng gốc và đường dẫn.
