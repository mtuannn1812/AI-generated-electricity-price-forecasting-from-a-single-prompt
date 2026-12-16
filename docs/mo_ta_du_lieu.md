# Mô tả dữ liệu (data card): `Dataset_raw.csv`

Dataset của **bước thu thập**: chưa làm sạch, chưa tạo đặc trưng.
Các bước sau: tiền xử lý `notebooks/03_tien_xu_ly.ipynb` → `data/processed/`; EDA `notebooks/04_eda.ipynb`.

| Chỉ số | Giá trị |
|---|---|
| Kích thước | 1.023 dòng × 17 cột |
| Cấu trúc | 93 cấu hình × 11 lần lặp |
| Mô hình / task | 12 mô hình / 5 task |
| Phần cứng | Google Colab, GPU Tesla T4 |
| Thời gian đo | 10/11/2026, 18:05–21:20 giờ VN (11:05–14:20 UTC), liên tục |

---

## 1. Nguồn dữ liệu

| Nguồn | File | Vai trò |
|---|---|---|
| Tự đo | `data/raw/runs.csv` | Dữ liệu chính (16 cột) |
| Luccioni, Jernite, Strubell (2024), *Power Hungry Processing*, ACM FAccT, arXiv:2311.16863, **Bảng 2, mục 4.1** | `data/reference/luccioni_table2.csv` | Mốc so sánh, ghép theo `task` |
| Quyết định 1305/QĐ-EVN (30/10/2026); Công văn 1726/BĐKH-PTCBT | `data/reference/constants.csv` | Quy đổi ra VND, gCO2 ở bước tiền xử lý |

Lấy từ bài báo **chỉ 3 thứ**: phương pháp đo (CodeCarbon, quy về 1.000 truy vấn), tên 5 task, 5 con số trung bình của Bảng 2. Không dùng hình, số liệu từng mô hình, hay số CO2 của bài báo.

## 2. Thiết kế thí nghiệm

Thiết kế nhân tố đầy đủ: mỗi mô hình đo ở mọi tổ hợp yếu tố áp dụng cho nó; mỗi tổ hợp (cấu hình) lặp 11 lần.

| Nhóm task | Yếu tố thay đổi | Cấu hình / mô hình | Số batch / lần đo |
|---|---|---|---|
| Sinh nội dung (text generation, summarization) | batch 1, 8 · input 32, 128 · output 20, 50, 100 | 12 | 20 (batch 1), 10 (batch 8) |
| Văn bản không sinh (classification, QA) | batch 1, 8, 32 · input 32, 128 | 6 | 300, 200, 100 |
| Ảnh (image classification) | batch 1, 8, 32 | 3 | 300, 200, 100 |

| Task | Mô hình | Tham số (triệu) | Cấu hình | Dòng |
|---|---|---|---|---|
| text classification | `distilbert-base-uncased-finetuned-sst-2-english` | 66,96 | 6 | 66 |
| text classification | `textattack/bert-base-uncased-SST-2` | 109,48 | 6 | 66 |
| question answering | `distilbert-base-cased-distilled-squad` | 65,19 | 6 | 66 |
| question answering | `deepset/roberta-base-squad2` | 124,06 | 6 | 66 |
| image classification | `microsoft/resnet-18` | 11,69 | 3 | 33 |
| image classification | `microsoft/resnet-50` | 25,56 | 3 | 33 |
| image classification | `google/vit-base-patch16-224` | 86,57 | 3 | 33 |
| text generation | `distilgpt2` | 81,91 | 12 | 132 |
| text generation | `gpt2` | 124,44 | 12 | 132 |
| text generation | `gpt2-medium` | 354,82 | 12 | 132 |
| summarization | `t5-small` | 60,51 | 12 | 132 |
| summarization | `sshleifer/distilbart-cnn-12-6` | 305,51 | 12 | 132 |

## 3. Kỹ thuật đo (notebook `01_do_dien_colab.ipynb`)

| Kỹ thuật | Cách làm | Mục đích |
|---|---|---|
| CodeCarbon | `EmissionsTracker(measure_power_secs=1)`: tổng điện + phần GPU, CPU, RAM | Cùng công cụ với bài báo |
| NVML | Đọc bộ đếm điện tích luỹ của GPU trước/sau vòng lặp | Đối chiếu bằng dụng cụ thứ hai |
| Chạy nháp | 1 batch không tính trước mỗi lần đo | Loại thời gian khởi tạo |
| Cố định input | Văn bản mẫu cắt/đệm đúng 32 hoặc 128 token; ảnh ngẫu nhiên 3×224×224 | Kiểm soát yếu tố thí nghiệm |
| Cố định output | `min_new_tokens = max_new_tokens`, greedy, 1 beam | Sinh đúng 20/50/100 token |
| Chỉ đo suy luận | Input chuẩn bị sẵn trên GPU, `torch.inference_mode()` | Không lẫn bước tiền xử lý |
| Xáo thứ tự | Thứ tự cấu hình và lần lặp trong mỗi mô hình được xáo | Tránh lệch do máy nóng dần |
| Ghi ngay | Mỗi lần đo ghi 1 dòng; chạy lại thì bỏ qua dòng đã có | Không mất dữ liệu khi Colab ngắt |

## 4. Ý nghĩa 17 cột

| Cột | Ý nghĩa | Đơn vị / giá trị | Nguồn gốc | Loại biến |
|---|---|---|---|---|
| `timestamp` | Thời điểm đo xong | giờ UTC | Máy ghi | Thời gian |
| `task` | Loại tác vụ | 5 giá trị | Nhóm chọn, tên theo bài báo | Phân loại |
| `model` | Tên mô hình Hugging Face | 12 giá trị | Nhóm chọn | Phân loại |
| `params_million` | Số tham số | triệu | Code đếm từ mô hình | Định lượng liên tục |
| `batch_size` | Số truy vấn xử lý cùng lúc | 1, 8, 32 | Yếu tố thí nghiệm | Định lượng rời rạc |
| `input_len` | Token đầu vào; trống với ảnh | 32, 128 | Yếu tố thí nghiệm | Định lượng rời rạc |
| `output_len` | Token sinh ra; trống với task không sinh | 20, 50, 100 | Yếu tố thí nghiệm | Định lượng rời rạc |
| `n_queries` | Số truy vấn trong một lần đo | số batch × batch_size | Tính từ thiết kế | Định lượng rời rạc |
| `run_id` | Lần lặp thứ mấy | 1–11 | Nhóm đặt | Định danh |
| `device` | Loại GPU | Tesla T4 | Máy ghi | Phân loại (1 giá trị) |
| `seconds` | Thời gian vòng lặp suy luận | giây | **Tự đo** | Định lượng liên tục |
| `kwh` | Tổng điện (GPU + CPU + RAM) | kWh | **Tự đo** (CodeCarbon) | Định lượng liên tục |
| `gpu_kwh` | Điện GPU | kWh | **Tự đo** (CodeCarbon) | Định lượng liên tục |
| `cpu_kwh` | Điện CPU | kWh | CodeCarbon **ước lượng** | Định lượng liên tục |
| `ram_kwh` | Điện RAM | kWh | CodeCarbon **ước lượng** | Định lượng liên tục |
| `gpu_kwh_nvml` | Điện GPU từ bộ đếm của card, sát vòng lặp nhất | kWh | **Tự đo** (NVML) | Định lượng liên tục |
| `luccioni_kwh_per_1000q` | Năng lượng trung bình của task theo bài báo | kWh / 1.000 truy vấn | Bảng 2, Luccioni (2024) | Định lượng (1 giá trị / task) |

Tóm tắt nguồn gốc: 6 cột tự đo · 8 cột điều kiện đo · 2 cột máy ghi · 1 cột từ bài báo.

## 5. Kiểm tra chất lượng (chỉ báo cáo, không sửa)

| Kiểm tra | Kết quả |
|---|---|
| Mỗi cấu hình đủ 11 lần lặp | Đạt, 93/93 |
| Dòng trùng (cấu hình + `run_id`) | 0 |
| `kwh` hoặc `seconds` ≤ 0 / trống | 0 |
| Số loại GPU | 1 |
| Độ lặp lại (hệ số biến thiên Wh/query giữa 11 lần) | trung vị 1,52%, lớn nhất 6,19% |
| `gpu_kwh` so với `gpu_kwh_nvml` | tương quan 0,9997 |
| Cơ cấu điện | GPU 76,7% · RAM 21,3% · CPU 2,0% |
| Độ dài mỗi lần đo | 1,06–42,5 giây; 151 dòng dưới 2 giây |

## 6. Hạn chế (ghi vào báo cáo)

1. **Lần lặp không độc lập**: 1.023 dòng là 93 cấu hình, không phải 1.023 quan sát độc lập.
2. **12 mô hình nhỏ, 1 loại GPU**: không đại diện hệ thống thương mại; số tuyệt đối không so trực tiếp với bài báo (A100, mô hình khác).
3. **CodeCarbon cao hơn NVML**: `gpu_kwh` cao hơn `gpu_kwh_nvml` trung bình 1,18 lần (trung vị 1,16). Lệch nhiều hơn khi **GPU chạy dưới tải** (công suất < 90 W: t5-small; distilgpt2 và gpt2 ở batch 1), không phải do lần đo ngắn (`notebooks/04_eda.ipynb` mục 7.1). Các cấu hình này có thể bị đo cao hơn khoảng 3–10% so với phần còn lại.
4. **Điện CPU và RAM là ước lượng**, không phải số đo trực tiếp.
5. **151 lần đo dưới 2 giây** (13 cấu hình): nhiễu hơn một chút (2,7% so với 1,7%).
6. **Input tổng hợp** (văn bản mẫu lặp lại, ảnh ngẫu nhiên): điện phụ thuộc kích thước input, không phụ thuộc nội dung, nhưng cần nêu rõ.
7. **Một phiên đo, một máy**, khoảng 3 giờ.

## 7. Hằng số quy đổi (`constants.csv`, tra ngày 10/11/2026)

| Tên | Giá trị | Ghi chú |
|---|---|---|
| `evn_price_vnd_per_kwh` | 2.159,9037 VND/kWh | Giá bán lẻ bình quân, chưa VAT, từ 01/11/2026 (QĐ 1305/QĐ-EVN, dẫn theo VietnamPlus) |
| `grid_emission_g_per_kwh` | 659,2 gCO2/kWh | Năm 2023, CV 1726/BĐKH-PTCBT. **Mặc định** |
| `grid_emission_g_per_kwh_2024_unverified` | 618,7 gCO2/kWh | Năm 2024, CV 11232/BNNMT-BĐKH. **Chưa đối chiếu**, không dùng |

Công thức (bước tiền xử lý): `co2_g = kwh × 659,2`; `vnd_per_1000q = wh_per_query × 2.159,9037` (vì 1 Wh/query = 1 kWh/1.000 query).
