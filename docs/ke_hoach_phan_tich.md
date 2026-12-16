# Kế hoạch phân tích (Bài 2 → 4 → 5 → 3)

Luồng dữ liệu: `data/processed/Dataset_raw.csv` → `notebooks/tien_xu_ly.ipynb` → `data/processed/prep/` → `notebooks/eda.ipynb` (Bài 4) → Bài 5 → dashboard (Bài 3).
Số liệu ở mục 1–2 lấy từ output của `tien_xu_ly.ipynb` và `eda.ipynb` (16/12/2026). Mục 3 là kết quả chạy thử ngày 11/12/2026.

---

## 0. Bài toán

| Thành phần | Chọn | Lý do |
|---|---|---|
| Câu hỏi | Biết task, kích thước mô hình, cấu hình chạy → một truy vấn tốn bao nhiêu Wh? Yếu tố nào quyết định nhiều nhất? | Data → Insight → Decision (Bài 5): ước tính chi phí, chọn cấu hình tiết kiệm trước khi triển khai |
| Loại bài toán | Hồi quy | Mục tiêu là số liên tục |
| Mục tiêu `y` | `log10(wh_per_query)` | Giá trị gốc trải 1.640 lần, lệch phải (skew 2,89); sau log gần đối xứng (−0,12) |
| Đầu vào `X` | 9 cột: one-hot `task` (5), `log10_params`, `log2_batch`, `input_len`, `output_len` (`prep/X.csv`) | Đều biết **trước** khi chạy |
| Không dùng | cột đo sau khi chạy (`seconds`, `kwh`, `gpu_kwh`, `cpu_kwh`, `ram_kwh`, `gpu_kwh_nvml`, `n_queries`, `co2_g`, `vnd_per_1000q`); `device`, `timestamp`, `run_id`; `model`, `luccioni_kwh_per_1000q` (trùng thông tin) | Rò rỉ đáp án / không mang thông tin |

---

## 1. Bài 2 · Tiền xử lý → `notebooks/tien_xu_ly.ipynb` (xong)

| Việc (theo slide) | Đã làm |
|---|---|
| Dữ liệu khuyết: phân tích nguyên nhân | `input_len` trống = ảnh không có token; `output_len` trống = task không sinh. Đây là "không áp dụng", không phải mất dữ liệu |
| Dữ liệu khuyết: chọn cách xử lý | Điền **0** (0 token). **Không** điền mean/median. **Không** thêm cột chỉ báo `is_image`, `is_generative` vì chúng trùng tuyệt đối với one-hot `task` (notebook mục 6) |
| Định dạng | Bỏ `timestamp` (chỉ là lúc đo xong, không phải yếu tố thí nghiệm) |
| Tạo đặc trưng | `wh_per_query`, `log10_wh_per_query` (y), `log10_params`, `log2_batch`, one-hot `task`; để báo cáo: `vnd_per_1000q`, `co2_g`, `co2_g_per_1000q`; chỉ để EDA: `power_w`, `ms_per_query` |
| Biến đổi đặc trưng | `log10` cho mục tiêu. `StandardScaler` để Bài 5 đặt trong `Pipeline`; file xuất ra không chứa cột đã chuẩn hoá |
| Mã hoá phân loại | One-hot `task`. **Không** đưa `model` vào X (trùng thông tin với `task` + `params_million`); giữ làm nhóm cho `GroupKFold`/`LeaveOneGroupOut` |
| Loại đặc trưng | Rò rỉ được **chứng minh bằng dữ liệu** (notebook mục 7): thêm một cột đo sau khi chạy vào X làm R² tuyến tính (GroupKFold theo `model`) tăng từ 0,788 lên 0,995–0,999 |

**Quy tắc đánh dấu (đã chốt):**

```python
CONFIG = ["task", "model", "batch_size", "input_len", "output_len"]
df["wh_per_query"] = df["kwh"] * 1000 / df["n_queries"]
med = df.groupby(CONFIG)["wh_per_query"].transform("median")
df["flag_outlier"] = (df["wh_per_query"] / med - 1).abs() > 0.10   # 4 dòng → bỏ
df["flag_short"]   = df["seconds"] < 2                              # 151 dòng, chỉ tham khảo
df["keep"]         = ~df["flag_outlier"]                            # 1.019 dòng, đủ 93 cấu hình
```

**File xuất ra** (`data/processed/prep/`):

| File | Kích thước | Dùng cho |
|---|---|---|
| `dataset_clean.csv` | 1.019 × 34 | EDA, dashboard |
| `dataset_by_config.csv` | 93 × 22 | Kiểm định ở EDA (đơn vị là cấu hình), dashboard |
| `X.csv`, `y.csv` | 1.019 × 9, 1.019 × 1 | Bài 5 |
| `groups.csv` | 1.019 × 1 (`model`) | Bài 5: `LeaveOneGroupOut`/`GroupKFold` |

---

## 2. Bài 4 · EDA → `notebooks/eda.ipynb` (xong)

Mô tả và vẽ trên 1.019 lần đo; **kiểm định và tương quan trên 93 cấu hình** (11 lần lặp không độc lập). Hình: `reports/figures/eda_01–07`.

| Mục | Kỹ thuật | Kết quả chính |
|---|---|---|
| 1. Cấu trúc | `dtypes`, `nunique`, bảng thiết kế thí nghiệm | 5 task, 12 mô hình, 93 cấu hình; mức của batch/input/output không trực giao giữa các task |
| 2. Đơn biến | `describe`, skew, kurtosis, histogram | Trải 1.640 lần; skew 2,89 → −0,12 sau log; hai cụm task |
| 3. Ngoại lệ | IQR; độ lệch trong cấu hình | IQR gốc 110 dòng (đều là task sinh, batch 1), sau log 0 → không loại. CV trung vị 1,52% |
| 4. Hai biến | Boxplot theo task; tỉ số cặp cấu hình chỉ khác một yếu tố | batch 1 → 8: 5,9–6,9× (task sinh), 1,6–2,1× (không sinh); output 20 → 100: 4,7–5,0×; input 32 → 128: 3,6× (TC, QA), 1,03–1,12× (task sinh) |
| 5. Tương quan | Pearson và Spearman, heatmap | Trên log y: `output_len` 0,78/0,84 > `log2_batch` −0,57/−0,58 > `log10_params` 0,54/0,49 > `input_len` 0,23/0,26 |
| 6. Kiểm định | ANOVA một chiều, Levene, Shapiro, Kruskal–Wallis, Tukey HSD, Wilcoxon, Mann–Whitney | Theo task: F = 55,5, η² = 0,716; Tukey: chỉ các cặp khác nhóm (sinh/không sinh) khác biệt. Tương tác batch × task: p = 1,3e-06. Trên 1.019 dòng F phình 11,5 lần (giả lặp) |
| 7. Chất lượng số đo | CodeCarbon so với NVML; cơ cấu điện | r = 0,9997; tỉ số trung vị 1,156, lệch nhiều hơn khi GPU chạy dưới tải (< 80 W: 1,254). GPU 76,7%, RAM 21,3%, CPU 2,0% |
| 8. So với Luccioni | Bảng thứ hạng | Spearman 0,80; hai cặp đổi chỗ đều không khác biệt có ý nghĩa; số tuyệt đối thấp hơn 6–36 lần |
| 9. VND và CO2 | Quy cho 1 triệu truy vấn | ~242 VND (không sinh) so với 6.596–7.780 VND (sinh); đắt nhất gấp 1.474 lần rẻ nhất |

Bảng tổng kết đầy đủ và hệ quả cho Bài 5: `eda.ipynb` mục 10.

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
| Key Result (ví dụ) | Chuyển batch 1 → batch 8 giảm điện trung vị 6,1 lần ở task sinh nội dung (EDA mục 6.3) |

Trang gợi ý: (1) Tổng quan KPI theo task · (2) Ảnh hưởng batch và độ dài output · (3) So với Luccioni · (4) Chi tiết từng mô hình.
Dữ liệu nạp vào Power BI: `data/processed/prep/dataset_clean.csv` (đã lọc; có `wh_per_query`, `vnd_per_1000q`, `co2_g_per_1000q`) và `dataset_by_config.csv` cho trang theo cấu hình. Không nạp file thô.

---

## 5. Bẫy cần tránh

- Viết "1.023 mẫu độc lập".
- Dùng `seconds`, `kwh` hay cột tính từ chúng làm đầu vào.
- Điền mean/median cho `input_len`, `output_len`.
- Báo cáo R² của chia ngẫu nhiên làm kết quả chính.
- Chạy kiểm định trên 1.019 dòng thay vì 93 cấu hình (giả lặp).
- So sánh số tuyệt đối với bài báo thay vì thứ hạng.
- Dùng hệ số phát thải 2024 khi chưa đối chiếu văn bản gốc.
