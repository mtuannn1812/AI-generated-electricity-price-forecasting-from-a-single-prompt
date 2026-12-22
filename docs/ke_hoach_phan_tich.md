# Kế hoạch phân tích (Bài 2 → 4 → 5 → 3)

Luồng dữ liệu: `data/raw/Dataset_raw.csv` → `notebooks/03_tien_xu_ly.ipynb` → `data/processed/` → `notebooks/04_eda.ipynb` (Bài 4) → Bài 5 → dashboard (Bài 3).
Số liệu ở mục 1–3 lấy từ output của `03_tien_xu_ly.ipynb`, `04_eda.ipynb` và `05_du_doan.ipynb` (16/12/2026).

---

## 0. Bài toán

| Thành phần | Chọn | Lý do |
|---|---|---|
| Câu hỏi | Biết task, kích thước mô hình, cấu hình chạy → một truy vấn tốn bao nhiêu Wh? Yếu tố nào quyết định nhiều nhất? | Data → Insight → Decision (Bài 5): ước tính chi phí, chọn cấu hình tiết kiệm trước khi triển khai |
| Loại bài toán | Hồi quy | Mục tiêu là số liên tục |
| Mục tiêu `y` | `log10(wh_per_query)` | Giá trị gốc trải 1.640 lần, lệch phải (skew 2,89); sau log gần đối xứng (−0,12) |
| Đầu vào `X` | 9 cột: one-hot `task` (5), `log10_params`, `log2_batch`, `input_len`, `output_len` (`data/processed/X.csv`) | Đều biết **trước** khi chạy |
| Không dùng | cột đo sau khi chạy (`seconds`, `kwh`, `gpu_kwh`, `cpu_kwh`, `ram_kwh`, `gpu_kwh_nvml`, `n_queries`, `co2_g`, `vnd_per_1000q`); `device`, `timestamp`, `run_id`; `model`, `luccioni_kwh_per_1000q` (trùng thông tin) | Rò rỉ đáp án / không mang thông tin |

---

## 1. Bài 2 · Tiền xử lý → `notebooks/03_tien_xu_ly.ipynb` (xong)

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

**File xuất ra** (`data/processed/`):

| File | Kích thước | Dùng cho |
|---|---|---|
| `dataset_clean.csv` | 1.019 × 34 | EDA, dashboard |
| `dataset_by_config.csv` | 93 × 22 | Kiểm định ở EDA (đơn vị là cấu hình), dashboard |
| `X.csv`, `y.csv` | 1.019 × 9, 1.019 × 1 | Bài 5 |
| `groups.csv` | 1.019 × 1 (`model`) | Bài 5: `LeaveOneGroupOut`/`GroupKFold` |

---

## 2. Bài 4 · EDA → `notebooks/04_eda.ipynb` (xong)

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

Bảng tổng kết đầy đủ và hệ quả cho Bài 5: `04_eda.ipynb` mục 10.

---

## 3. Bài 5 · Dự đoán → `notebooks/05_du_doan.ipynb` (xong)

**Cách chia train/test phải giống tình huống dùng thật** (11 lần lặp của một cấu hình không bao giờ nằm ở cả train lẫn test):

| Cách chia | Tình huống | Vai trò |
|---|---|---|
| A. GroupKFold(5) theo cấu hình | Mô hình AI đã đo kỹ, đoán thêm cấu hình mới | Mức lạc quan nhất |
| **B. Bỏ-một-mô-hình + 1 cấu hình đo trước** | **Mô hình AI mới, đo trước 1 cấu hình rồi suy ra phần còn lại** | **Thước đo chính** |
| C. Bỏ-một-mô-hình thuần (`LeaveOneGroupOut`) | Mô hình AI mới, không đo gì | Mức khó nhất |

Cách B: 12 vòng (mỗi vòng giấu một mô hình AI), trong mỗi vòng lần lượt cho từng cấu hình của mô hình bị giấu làm cấu hình đo trước → 93 lần fit, không phụ thuộc may rủi. Vì số cặp `(cấu hình đo trước, cấu hình test)` tỉ lệ bậc hai $K_m(K_m-1)$ (task sinh 12 cấu hình chiếm 82,8% số dòng gộp so với 2,3% của ảnh), Cách B được đánh giá bằng **trọng số nghịch đảo cân bằng 12 mô hình** ($w_i = 1 / [K_m(K_m-1) \cdot n_{c(i)}]$ qua `sample_weight` và weighted median/p90) kèm **macro-average theo 12 mô hình và 5 task** (giữ bản gộp thô `B_gop` để đối chiếu).

| Bước (theo slide) | Kết quả |
|---|---|
| Hồi quy tuyến tính đơn (`output_len`, task sinh) | Đúng xu hướng (20 → 100 token: ×4,44) nhưng R² chỉ 0,269 |
| Hồi quy tuyến tính bội (**baseline**) | R² trong mẫu 0,926; không có tương tác nên cách B cân bằng sai trung vị 84,3% (macro 12 MH: 95,1%; gộp thô: 76,5%) |
| Hồi quy đa thức bậc 1–4 | **Bậc 2 tốt nhất và ổn định nhất ngoài mẫu**; bậc 1 thiếu khớp; bậc 3–4 quá khớp/suy biến (bậc 3: 219 đặc trưng, hạng 59, 2 lần lỗi SVD; bậc 4: 714 đặc trưng, hạng 82) |
| Đối chứng: random forest | Ngang bậc 2 ở cách A, thua rõ ở cách B (sai cân bằng 44,7%, macro 12 MH 57,6%, gộp thô 60,0% so với 15,6% / 16,4% / 11,9%) vì cây không ngoại suy được theo kích thước |

**Mô hình chính: đa thức bậc 2** (`models/poly2_log10_wh.joblib`, kèm `poly2_log10_wh.json` ghi vùng áp dụng và hệ số khoảng sai số):

| Cách chia | R² | Sai trung vị | 90% dự đoán sai dưới |
|---|---|---|---|
| A. Cấu hình mới | 0,992 | 11,2% | 31,3% |
| **B. Mô hình mới, đo trước 1 cấu hình (cân bằng 12 MH)** | **0,988** | **15,6%** *(macro 12 MH: 16,4%; macro 5 task: 16,1%; gộp: 11,9%)* | **39,5%** *(gộp: 33,5%)* |
| C. Mô hình mới, không đo | 0,933 | 51,3% | 129,6% |

Bảng đầy đủ: `reports/ket_qua_mo_hinh.csv`.

Những điểm rút ra:
1. **Một lần đo đổi được tất cả:** sai trung vị giảm từ 51,3% (không đo) xuống 15,6% cân bằng 12 mô hình (macro 12 MH: 16,4%; gộp thô: 11,9%). Đề xuất: đo 1 cấu hình của mô hình mới rồi dùng mô hình để chọn batch và độ dài.
2. **Không ngoại suy:** ra ngoài vùng dữ liệu (ví dụ LLM 7 tỷ tham số), ba mô hình mâu thuẫn nhau; đa thức bậc 2 còn đoán mô hình lớn hơn *ít* tốn điện hơn. Hàm dự đoán cảnh báo khi đầu vào nằm ngoài vùng đã đo.
3. **Chia ngẫu nhiên theo dòng cho kết quả ảo** (R² 0,9974). Chỉ nhìn cách A thì không phân biệt được bậc 2, 3, 4 và sẽ chọn nhầm bậc cao.
4. **Trực quan hoá đánh giá** (mục 6.2, `model_05–07`). Đây là bài toán hồi quy nên confusion matrix được tính trên 4 mức điện theo bậc 10 (< 0,0001; 0,0001–0,001; 0,001–0,01; ≥ 0,01 Wh/truy vấn), áp dụng trọng số cân bằng 12 mô hình ở cách B. Đa thức bậc 2 đoán đúng mức ở 95% / 94% / 83% (cách A / B / C). Mọi lần sai mức đều rơi vào mức kề bên. Residual trung bình gần 0 ở cả 3 cách; ở cách B 100% dự đoán nằm trong khoảng ×2. Riêng ở text classification và question answering, random forest tốt hơn (sai ở cách B 5% và 4%, so với 16% và 17%), nhưng ở ảnh và hai task sinh nội dung thì kém hơn hẳn.
5. Lượt chạy thử ngày 11/12 (X dùng `params_million`, `batch_size` dạng gốc) cho bậc 2 bỏ-một-mô-hình chỉ 0,508; lấy log đầu vào nâng lên 0,933.

---

## 4. Bài 3 · Dashboard Power BI → `dashboard/powerbi/DS111_AI_Energy.pbix` (xong)

Hướng dẫn thiết kế & quy trình mở/tạo lại: `docs/huong_dan_powerbi.md`. Script sinh độc lập: `dashboard/build_powerbi.py`.

| Thành phần | Nội dung đã triển khai |
|---|---|
| Goal | Giảm ít nhất 80% điện, chi phí và CO₂ trên mỗi truy vấn của nhóm sinh nội dung |
| Metric (KPI) | Wh/truy vấn, VND/1 triệu truy vấn, kgCO2/1 triệu truy vấn, hệ số giảm Batch 1 → 8 (cặp đối chứng), biên độ Đắt/Rẻ |
| Key Result | Chuyển batch 1 → batch 8 giảm điện trung vị 6,14× ở task sinh nội dung (1,64× ở không sinh); output 20 → 100 tăng 4,75×; đo trước 1 cấu hình giảm sai số dự đoán từ 51,3% xuống 15,6% |
| Sản phẩm | `dashboard/powerbi/DS111_AI_Energy.pbix` (6 trang: Tổng quan, Batch & Độ dài, Đo lường & Kiểm chứng, Chi tiết 12 MH / 93 cấu hình, Mô phỏng Poly2 nguyên bản bằng DAX What-If, và Phân bố bằng Python Visual), dự án `.pbip`, Star Schema CSV, theme Executive Navy và 30+ measures DAX |

---

## 5. Bẫy cần tránh

- Viết "1.023 mẫu độc lập".
- Dùng `seconds`, `kwh` hay cột tính từ chúng làm đầu vào.
- Điền mean/median cho `input_len`, `output_len`.
- Báo cáo R² của chia ngẫu nhiên làm kết quả chính.
- Chạy kiểm định trên 1.019 dòng thay vì 93 cấu hình (giả lặp).
- So sánh số tuyệt đối với bài báo thay vì thứ hạng.
- Dùng hệ số phát thải 2024 khi chưa đối chiếu văn bản gốc.
