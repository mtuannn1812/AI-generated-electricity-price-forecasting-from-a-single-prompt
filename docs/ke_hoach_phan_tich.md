# Kế hoạch phân tích (Bài 2 → 4 → 5 → 3)

Đầu vào cho mọi bước: `data/processed/Dataset_raw.csv`.
Số liệu trong file này đã chạy lại bằng code ngày 11/12/2026 trên dataset đầy đủ.

---

## 0. Bài toán

| Thành phần | Chọn | Lý do |
|---|---|---|
| Câu hỏi | Biết task, kích thước mô hình, cấu hình chạy → một truy vấn tốn bao nhiêu Wh? Yếu tố nào quyết định nhiều nhất? | Data → Insight → Decision (Bài 5): ước tính chi phí, chọn cấu hình tiết kiệm trước khi triển khai |
| Loại bài toán | Hồi quy | Mục tiêu là số liên tục |
| Mục tiêu `y` | `log10(wh_per_query)` | Giá trị gốc trải 1.767 lần, lệch phải (skew 2,89); sau log gần đối xứng (−0,12) |
| Đầu vào `X` | `task` (one-hot), `params_million`, `batch_size`, `input_len`, `output_len` | Đều biết **trước** khi chạy |
| Không dùng | cột đo sau khi chạy (`seconds`, `kwh`, `gpu_kwh`, `cpu_kwh`, `ram_kwh`, `gpu_kwh_nvml`, `n_queries`, `co2_g`, `vnd_per_1000q`); `device`, `timestamp`, `run_id`; `model`, `luccioni_kwh_per_1000q` (trùng thông tin) | Rò rỉ đáp án / không mang thông tin |

---

## 1. Bài 2 · Tiền xử lý → `notebooks/03_tien_xu_ly_eda.ipynb`

| Việc (theo slide) | Làm gì với dataset này |
|---|---|
| Dữ liệu khuyết: phân tích nguyên nhân | `input_len` trống = ảnh không có token; `output_len` trống = task không sinh. Đây là "không áp dụng", không phải mất dữ liệu |
| Dữ liệu khuyết: chọn cách xử lý | Điền **0** + thêm cột chỉ báo (Missingness Indicator) `is_generative`, `is_image`. **Không** điền mean/median |
| Tạo đặc trưng | `wh_per_query`, `co2_g`, `vnd_per_1000q` (công thức ở `mo_ta_du_lieu.md` mục 7); có thể thêm `log10(params_million)`, `log2(batch_size)` |
| Biến đổi đặc trưng | `log10` cho mục tiêu; `StandardScaler` cho đầu vào số |
| Mã hoá phân loại | `OneHotEncoder` cho `task`. **Không** đưa `model` vào X (mô hình mới không có tên trong tập train) |
| Loại đặc trưng | Theo domain + phương sai thấp (`device`), nêu lý do từng nhóm |

**Quy tắc đánh dấu (đã chốt, đặt ở bước này hoặc EDA):**

```python
CONFIG = ["task", "model", "batch_size", "input_len", "output_len"]
df["wh_per_query"] = df["kwh"] * 1000 / df["n_queries"]
med = df.groupby(CONFIG, dropna=False)["wh_per_query"].transform("median")
df["flag_outlier"] = (df["wh_per_query"] / med - 1).abs() > 0.10   # 4 dòng
df["flag_short"]   = df["seconds"] < 2                              # 151 dòng, chỉ tham khảo
df["keep"]         = ~df["flag_outlier"]                            # 1.019 dòng, đủ 93 cấu hình
```

Xuất thêm `data/processed/dataset_by_config.csv`: gộp 11 lần lặp → 93 dòng (mean, std, số lần đo).

---

## 2. Bài 4 · EDA

| Mục (theo slide) | Làm gì | Phát hiện đã biết |
|---|---|---|
| Cấu trúc | `shape`, `dtypes`, `info()`, phân loại biến | Phân loại: `task`, `model`, `device` · Rời rạc: `batch_size`, `input_len`, `output_len`, `n_queries` · Liên tục: `params_million`, `seconds`, 5 cột điện, `luccioni_kwh_per_1000q` · Định danh/thời gian: `run_id`, `timestamp` |
| Đơn biến | Histogram, boxplot `wh_per_query` trước/sau log | Khoảng 2,4e-5 → 4,3e-2 Wh/query |
| Ngoại lệ (IQR) | So quy tắc IQR trên giá trị gốc và log | Gốc: **110** "ngoại lệ"; log: **0** → là độ lệch phân phối, không phải lỗi đo |
| Ngoại lệ (theo cấu hình) | Quy tắc 10% ở trên | 4 dòng; 41 dòng lệch > 5%; lệch lớn nhất 16,5% |
| Tương quan | Pearson **và** Spearman, heatmap | xem bảng dưới: quan hệ đơn điệu, không tuyến tính → Spearman phù hợp hơn |
| ANOVA một chiều | `f_oneway` trên `log10(wh)` | theo `task`: F ≈ 642; theo `batch_size`: F ≈ 270; p ≈ 0 |
| Hai biến | Boxplot theo nhóm, scatter | Batch 1 so với batch 8: task sinh nội dung **6,0–7,1 lần**, task khác **1,4–2,1 lần** → tương tác hai biến |
| So với bài báo | Bảng xếp hạng task | xem bảng dưới |

Tương quan với `wh_per_query` (ô trống điền 0):

| Biến | Pearson | Spearman |
|---|---|---|
| `output_len` | 0,60 | **0,84** |
| `batch_size` | −0,36 | −0,58 |
| `params_million` | 0,43 | 0,49 |
| `input_len` | 0,10 | 0,26 |

So với Luccioni (cùng đơn vị kWh/1.000 truy vấn):

| Task | Nhóm đo | Luccioni | Hạng nhóm | Hạng Luccioni |
|---|---|---|---|---|
| question answering | 0,000130 | 0,003 | 1 | 2 |
| text classification | 0,000131 | 0,002 | 2 | 1 |
| image classification | 0,000196 | 0,007 | 3 | 3 |
| summarization | 0,00536 | 0,049 | 4 | 5 |
| text generation | 0,00808 | 0,047 | 5 | 4 |

Đọc đúng: 3 task nhẹ vẫn thấp hơn hẳn 2 task sinh nội dung, giống bài báo. Hai cặp đổi chỗ đều là cặp gần bằng nhau (TC và QA chênh dưới 1%). Số tuyệt đối thấp hơn bài báo 6–36 lần (mô hình nhỏ hơn, có chạy theo lô, GPU khác).

Kiểm tra rò rỉ: riêng `seconds / n_queries` đã giải thích **R² = 0,979** của `wh_per_query` → bắt buộc loại khỏi X.

---

## 3. Bài 5 · Dự đoán

**Các bước (theo slide):**
1. Simple Linear Regression: `output_len` trên nhóm task sinh nội dung.
2. Multivariable Linear Regression: toàn bộ X.
3. Polynomial Regression bậc 1–4 trong `Pipeline(StandardScaler → PolynomialFeatures(include_bias=False) → LinearRegression)`.
4. Đánh giá: MSE, R², distribution plot (thực tế vs dự đoán).
5. Đánh giá ngoài mẫu theo **3 cách chia** (bảng dưới), chọn bậc bằng `GroupKFold`.
6. Bàn về overfitting/underfitting từ chính kết quả.
7. Train lại trên toàn bộ dữ liệu để ra mô hình cuối.

**Kết quả chạy thử nhanh** (R² ngoài mẫu; one-hot `task` + 4 biến số; `random_state=0`):

| Mục tiêu | Bậc | Ngẫu nhiên 70/30 | GroupKFold(5) theo cấu hình | Bỏ một mô hình |
|---|---|---|---|---|
| `wh` gốc | 1 | 0,432 | 0,383 | 0,082 |
| `wh` gốc | 2 | 0,867 | 0,813 | 0,097 |
| `wh` gốc | 3 | 0,945 | 0,896 | −1,261 |
| `log10(wh)` | 1 | 0,841 | 0,835 | 0,739 |
| `log10(wh)` | 2 | 0,962 | 0,948 | 0,508 |
| `log10(wh)` | 3 | 0,995 | 0,984 | 0,962 |

Ba điều rút ra:
1. **Log mục tiêu là bước quan trọng nhất** (bậc 1: 0,43 → 0,84).
2. **Chia ngẫu nhiên cho kết quả đẹp giả**: 11 lần lặp của một cấu hình rơi vào cả train lẫn test. Cột giữa mới là con số chính.
3. **Cột cuối dao động mạnh** theo bậc (0,96 ↔ 0,51 ↔ −1,26) vì chỉ có 12 mô hình → ví dụ overfitting có sẵn. Kết luận trung thực: dự đoán tốt cho cấu hình mới của mô hình đã đo; chưa đủ tin cậy cho mô hình hoàn toàn mới.

Nhóm phải chạy lại trong notebook của mình; số có thể hơi khác.

---

## 4. Bài 3 · Dashboard (Power BI)

Hướng dẫn kỹ thuật: `PowerBI_Phoi_mau_va_Dashboard_chuyen_nghiep.md` ở gốc project.

| Thành phần | Nội dung đề xuất |
|---|---|
| Goal | Giảm chi phí điện cho 1.000 truy vấn khi triển khai mô hình AI |
| Metric (KPI) | Wh/truy vấn, VND/1.000 truy vấn, gCO2/1.000 truy vấn; theo task, mô hình, batch, độ dài output |
| Key Result (ví dụ) | Chuyển batch 1 → batch 8 giảm ~6 lần điện ở task sinh nội dung |

Trang gợi ý: (1) Tổng quan KPI theo task · (2) Ảnh hưởng batch và độ dài output · (3) So với Luccioni · (4) Chi tiết từng mô hình.
Dữ liệu nạp vào Power BI: file đã tiền xử lý (có `wh_per_query`, `vnd_per_1000q`, `co2_g`, `keep`), không nạp file thô.

---

## 5. Bẫy cần tránh

- Viết "1.023 mẫu độc lập".
- Dùng `seconds`, `kwh` hay cột tính từ chúng làm đầu vào.
- Điền mean/median cho `input_len`, `output_len`.
- Báo cáo R² của chia ngẫu nhiên làm kết quả chính.
- So sánh số tuyệt đối với bài báo thay vì thứ hạng.
- Dùng hệ số phát thải 2024 khi chưa đối chiếu văn bản gốc.
