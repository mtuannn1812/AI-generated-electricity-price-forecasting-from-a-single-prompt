# Hướng dẫn Dashboard (Bài 3) · DS111 Điện năng Suy luận AI

Tài liệu này mô tả thiết kế dashboard cho đồ án DS111, gồm hai bản đồng bộ:
1. **Dashboard Power BI Desktop (`dashboard/powerbi/DS111_AI_Energy.pbix` & dự án `.pbip`)**: file Power BI hoàn chỉnh gồm Star Schema 7 bảng, 20 measures DAX, theme Corporate Navy và 4 trang phân tích tương tác (sinh từ `dashboard/build_pbip.py` và đóng gói sẵn dữ liệu trong `.pbix`).
2. **Dashboard tương tác ngoại tuyến (`dashboard/index.html`)**: bản web bổ trợ (sinh từ `dashboard/build_dashboard.py`), mở trực tiếp bằng trình duyệt không cần cài đặt, có thêm Trang 5 mô phỏng trực tiếp mô hình Poly2.

---

## 1. Mục tiêu & Chỉ số (Goal · Metric · Key Result)

| Thành phần | Nội dung cho đồ án DS111 |
|---|---|
| **Goal** | Giảm chi phí điện và phát thải CO₂ trên mỗi 1.000 / 1 triệu truy vấn khi triển khai mô hình AI |
| **Người xem** | Kỹ sư triển khai mô hình AI, giảng viên đánh giá đồ án |
| **KPI chính** | Trung vị `Wh / truy vấn`, `VND / 1 triệu truy vấn` (EVN 2.159,9037 VND/kWh, chưa VAT), `kgCO₂ / 1 triệu truy vấn` (659,2 gCO₂/kWh), biên độ `Đắt nhất / Rẻ nhất`, hệ số giảm `Batch 1 → 8` |
| **Key Result 1** | Gộp `batch 1 → 8` giảm trung vị **6,14×** ở task sinh nội dung (tiết kiệm 17.397–78.023 VND và 5,31–23,81 kg CO₂ mỗi triệu truy vấn text generation) |
| **Key Result 2** | Kiểm soát độ dài output: tăng `20 → 100 token` làm điện tăng **4,75×** (độ co giãn 0,93–1,02) |
| **Key Result 3** | Đo trước 1 cấu hình của mô hình mới giúp mô hình Poly2 dự đoán các cấu hình còn lại với sai trung vị cân bằng **15,6%** (so với **51,3%** khi không đo) |

---

## 2. Mô hình dữ liệu Star Schema (`dashboard/powerbi/`)

Tạo lại bất cứ lúc nào bằng lệnh `python dashboard/build_dashboard.py`.

```
                  ┌──────────────┐
                  │   DimTask    │  (5 task, nhóm sinh/không sinh, màu cố định, mốc Luccioni)
                  └──────┬───────┘
                         │ 1 : *
┌──────────────┐  ┌──────┴───────┐  ┌──────────────┐
│   DimModel   ├──┤ FactByConfig │  │ DimConstants │  (giá EVN, hệ số phát thải VN)
│  (12 mô hình)│1 │ (93 cấu hình)│  └──────────────┘
└──────┬───────┘  └──────────────┘
       │ 1 : *
┌──────┴───────┐
│   FactRuns   │  (1.019 lần đo sạch, dùng khi cần xem phân phối từng lần lặp)
└──────────────┘
```

- **Quy tắc quan hệ:** 1 – nhiều (`Single direction`) từ `DimTask[task]` và `DimModel[model]` sang `FactByConfig` (và `FactRuns`).
- **Đơn vị phân tích chính:** ưu tiên tính KPI và biểu đồ từ **`FactByConfig` (93 cấu hình)** để tránh giả lặp 11 lần đo.

---

## 3. Hệ thống màu sắc & Theme JSON (`dashboard/powerbi/ds111_theme.json`)

Áp dụng nguyên tắc **60 – 30 – 10** (Corporate Navy) kết hợp **bảng màu 5 task cố định** đồng bộ với notebook EDA (`04_eda.ipynb`):

| Vai trò / Task | Mã HEX | Ghi chú |
|---|---|---|
| Nền trang / Nền thẻ | `#F5F7FA` / `#FFFFFF` | Trung tính, không bóng đổ nặng |
| Chủ đạo (Header, đường chính) | `#1F3A5F` | Corporate Navy |
| Nhấn / Cảnh báo / Tốt | `#F18F01` / `#C62828` / `#2E7D32` | Luôn kèm ký hiệu ▲ / ▼ cho người mù màu |
| `text classification` | `#257de0` | Xanh dương |
| `question answering` | `#f47230` | Cam |
| `image classification` | `#00b894` | Xanh ngọc |
| `text generation` | `#f2a600` | Vàng hổ phách |
| `summarization` | `#ee7fac` | Hồng |

**Cách nạp theme trong Power BI Desktop:** `View → Themes → Browse for themes` → chọn `dashboard/powerbi/ds111_theme.json`.

---

## 4. Bộ Measures DAX (`dashboard/powerbi/measures.dax`)

Tạo bảng rỗng `_Measures` trong Power BI Desktop và dán các measures trong `dashboard/powerbi/measures.dax`. Các nhóm chính gồm:
- **KPI nền tảng:** `Wh/truy vấn (Trung vị)`, `Wh/truy vấn NVML (Trung vị)`, `VND / 1 triệu truy vấn (Trung vị)`, `kgCO2 / 1 triệu truy vấn (Trung vị)`, `Tỉ số Đắt nhất / Rẻ nhất`.
- **Tối ưu cấu hình:** `Wh Batch 1`, `Wh Batch 8`, `Hệ số giảm Batch 1 -> 8`, `Tiết kiệm VND / 1M (Batch 1 -> 8)`, `Nhãn tiết kiệm Batch 1 -> 8` (kèm ký hiệu `▼`).
- **Đối chiếu & Chất lượng:** `Luccioni kWh / 1.000 truy vấn`, `Tỉ số Luccioni / Nhóm đo`, `Tỉ số CodeCarbon / NVML`, `CV % lặp lại (Trung vị)`, `Công suất GPU NVML (W)`.
- **Định dạng động:** `Màu theo Task` (đọc từ `DimTask[color_hex]`), `Màu cảnh báo CV %`.

---

## 5. Thiết kế 5 trang Dashboard (luồng đọc tổng quan → chi tiết → hành động)

Canvas chuẩn **16:9 (1280 × 720)**, thanh Slicer đồng bộ ở trên cùng (`Nhóm task`, `Task`, `Batch size`, `Kiến trúc` + nút `Đặt lại bộ lọc`):

1. **Trang 1 · Tổng quan KPI:**
   - 5 KPI Card hàng trên: Trung vị Wh/truy vấn, VND/1M truy vấn, kgCO₂/1M truy vấn, Biên độ Đắt/Rẻ, Hiệu quả Batch 1 → 8.
   - Bar ngang thang log theo task (kèm khoảng min–max) · Stacked Bar cơ cấu GPU/RAM/CPU · Dot plot chi phí VND/1M · Khung Goal/KR.
2. **Trang 2 · Tác động Batch & Độ dài:**
   - Biểu đồ đường log-log `Wh vs Batch` (5 task) · `Wh vs Output` (Batch 1 liền / Batch 8 đứt) · Bar ngang tỉ số cặp cấu hình (tương tác yếu tố × task) · Scatter `Tham số (M) vs Wh` (nổi bật ngoại lệ `t5-small`).
3. **Trang 3 · So sánh Luccioni (2024) & Chất lượng đo:**
   - Dumbbell chart thang log `Nhóm đo (T4) vs Luccioni (A100)` kèm tỉ số `6×–36×` · Scatter `CodeCarbon/NVML vs Công suất GPU NVML` kèm đường lý thuyết $1 + 10{,}1 / P_{\text{NVML}}$ và mốc TDP 70 W · So sánh mô hình Bài 5 (Cách A, Cách B cân bằng 12 MH, Macro 12 MH, Cách C).
4. **Trang 4 · Chi tiết 12 Mô hình & 93 Cấu hình:**
   - Xếp hạng 12 mô hình theo trung vị Wh & VND/1M · Bảng ma trận 93 cấu hình có thanh dữ liệu (data bar), tô màu điều kiện cột `CV %`, hỗ trợ tìm kiếm, sắp xếp và xuất CSV.
5. **Trang 5 · Mô phỏng Dự đoán (chỉ có trên `dashboard/index.html`):**
   - Nhập `task`, `params_million`, `batch_size`, `input_len`, `output_len`, số truy vấn và hệ số `PUE` → chạy trực tiếp trọng số trích xuất từ `models/poly2_log10_wh.joblib` (sai số so với scikit-learn `< 1e-15`), tự động cảnh báo ngoại suy ngoài vùng dữ liệu và so sánh kịch bản Batch kèm 3 cấu hình đo thật gần nhất.

---

## 6. Mở và tạo lại trên Power BI Desktop

- **Cách mở nhanh nhất (đã kèm sẵn dữ liệu):** mở trực tiếp **`dashboard/powerbi/DS111_AI_Energy.pbix`** bằng Microsoft Power BI Desktop. Tất cả 7 bảng (1.019 lần đo, 93 cấu hình, bảng so sánh Bài 5), 20 measures DAX và 4 trang biểu đồ đều sẵn sàng tương tác ngay mà không cần cấu hình đường dẫn CSV.
- **Bản mã nguồn Power BI Project (`.pbip`):** mở `dashboard/powerbi/DS111_AI_Energy/DS111_AI_Energy.pbip` (định dạng TMDL + PBIR, dữ liệu CSV nhúng Base64 trong Power Query M). Lần đầu mở sau khi clone repo, bấm **Refresh** trên thanh Home để nạp dữ liệu vào bộ nhớ đệm cục bộ.
- **Tạo lại từ đầu bằng code:**
  ```bash
  python dashboard/build_dashboard.py   # xuất CSV Star Schema, theme, DAX và dashboard/index.html
  python dashboard/build_pbip.py        # sinh lại dự án Power BI (.pbip / TMDL / PBIR)
  ```

---

## 7. Dashboard dự toán (`dashboard/du_toan_dien_ai.html`)

Bản web thứ hai, trả lời thẳng câu hỏi của đồ án: một cấu hình tốn bao nhiêu tiền điện và đổi gì thì rẻ hơn. Đọc cùng bộ Star Schema ở mục 2 và cùng bảng màu ở mục 3; `build_web.py` dừng và báo lỗi nếu `style.css` lệch với `ds111_theme.json`.

| Màn hình | Nội dung |
|---|---|
| Dự toán | Chọn task, mô hình, batch, độ dài, số truy vấn → VND, kWh, kg CO₂. Biểu đồ "đổi một thứ" và vị trí trong 93 cấu hình |
| Yếu tố | Tỉ số cặp cấu hình theo từng yếu tố, điện giảm so với thời gian mỗi lô khi batch 1 → 8, độ dài output, kích thước mô hình |
| Số đo | Khoảng chi phí của 12 mô hình, bảng 93 cấu hình có lọc, tìm, sắp xếp, tải CSV |
| Độ tin cậy | Sai số theo 3 tình huống A, B, C; CodeCarbon so với NVML; so với Luccioni; cơ cấu điện |

**Nguồn của con số ở màn hình Dự toán:**

| Cấu hình người dùng chọn | Trang hiển thị | Khoảng 90% |
|---|---|---|
| Có trong 93 cấu hình | Số đo thật, trung bình 11 lần lặp | Không cần, ghi hệ số biến thiên |
| Mô hình đã đo, độ dài khác mức đã đo | Dự đoán đa thức bậc 2 (cách A) | ÷/× 1,31 |
| Mô hình mới, có 1 số đo | Dự đoán, dịch theo số đo đó | ÷/× 1,42 |
| Mô hình mới, chưa đo | Dự đoán (cách C) | ÷/× 2,30 |

Trang không huấn luyện lại mô hình như cách B trong notebook 05 mà cộng độ lệch (log10) của cấu hình đo trước. `build_web.py` kiểm tra cách này với cùng cách chia và cùng trọng số cân bằng 12 mô hình: sai trung vị 15,6% (bằng notebook), 90% dự đoán sai dưới 41,7% (notebook: 39,5%). Ngoài vùng đã đo, trang không dự đoán.

**Thời gian mỗi lô** = `ms_per_query_mean × batch_size`, chỉ tính lúc GPU chạy, chưa gồm lúc chờ gom đủ truy vấn.
