# Hướng dẫn Dashboard Power BI (Bài 3) · DS111 Điện năng Suy luận AI

Dashboard Bài 3 của đồ án DS111 được thiết kế và triển khai hoàn toàn nguyên bản trên **Microsoft Power BI Desktop** (độc lập từ `data/processed/`, `data/reference/`, `models/` và `reports/` thông qua script `dashboard/build_powerbi.py`).

- **File đóng gói sẵn dữ liệu (mở ngay 1 cú nhấp):** `dashboard/powerbi/DS111_AI_Energy.pbix` (`617 KB`) — mở trực tiếp trên Power BI Desktop, không cần cấu hình lại đường dẫn CSV.
- **Dự án mã nguồn Power BI Project (`.pbip`):** `dashboard/powerbi/DS111_AI_Energy/DS111_AI_Energy.pbip` (định dạng TMDL v4.2 + PBIR v4.0, dữ liệu CSV nhúng Base64 với chuẩn số `"en-US"`).

---

## 1. Mục tiêu & Chỉ số (Goal · Metric · Key Result)

| Thành phần | Nội dung cho đồ án DS111 |
|---|---|
| **Goal** | **Giảm ít nhất 80% điện, chi phí và CO₂ trên mỗi truy vấn của nhóm sinh nội dung** khi triển khai mô hình AI (hiện ở dải mục tiêu đầu Trang 1) |
| **Người xem** | Kỹ sư triển khai mô hình AI, giảng viên đánh giá đồ án |
| **KPI chính** | Trung vị `Wh / truy vấn`, `VND / 1 triệu truy vấn` (EVN 2.159,9037 VND/kWh, chưa VAT), `kgCO₂ / 1 triệu truy vấn` (659,2 gCO₂/kWh), hệ số giảm `Batch 1 → 8` (theo cặp đối chứng), biên độ `Đắt nhất / Rẻ nhất` |
| **Key Result 1** (ngưỡng ≥ 5×) | Gộp `batch 1 → 8` giảm điện trung vị **6,14×** ở nhóm task sinh nội dung và **1,64×** ở nhóm không sinh |
| **Key Result 2** (ngưỡng ≥ 4×) | Kiểm soát độ dài output: tăng `20 → 100 token` làm điện tăng **4,75×** (gần tỉ lệ thuận trên cả 5 mô hình sinh) |
| **Key Result 3** (ngưỡng sai số ≤ 20%) | Đo trước 1 cấu hình của mô hình mới giúp mô hình Đa thức bậc 2 (Poly2) đạt `R² = 0,988`, sai số trung vị cân bằng **15,6%** (so với **51,3%** khi không đo) |

Trạng thái `✓ Đạt / ✗ Chưa đạt` ở Trang 1 do 3 measure `KR1 Batch`, `KR2 Output`, `KR3 Sai so` tính trực tiếp từ dữ liệu và không đổi theo slicer. Muốn đổi ngưỡng, sửa `KR_BATCH_MIN`, `KR_OUTPUT_MIN`, `KR_PRED_ERR_MAX` ở đầu `dashboard/build_powerbi.py` rồi chạy lại script.

---

## 2. Mô hình dữ liệu Star Schema & What-If Parameters

Tất cả bảng và quan hệ được sắp xếp sẵn trong **Model View (`DS111 Star Schema`)**:

```
┌───────────────────────────────┐  ┌──────────────────────────────┐  ┌──────────────────────┐
│ DimTask                       │  │ DimModel                     │  │ DimBatch             │
│ 5 task, nhóm sinh / không sinh│  │ 12 mô hình, kiến trúc        │  │ batch size 1, 8, 32  │
└───────────────┬───────────────┘  └──────────────┬───────────────┘  └──────────┬───────────┘
                │ 1 : *                           │ 1 : *                       │ 1 : *
                └───────────────┬─────────────────┴──────────────┬──────────────┘
                                │                                │
                 ┌──────────────┴─────────────┐   ┌──────────────┴─────────────┐
                 │ FactByConfig               │   │ FactRuns                   │
                 │ 93 cấu hình, mọi KPI       │   │ 1.019 lần đo, GPU/RAM/CPU  │
                 └────────────────────────────┘   └────────────────────────────┘

Bảng độc lập: ModelBenchmark (so sánh 5 mô hình Bài 5), DimConstants (giá EVN, hệ số phát thải VN)
```

- **Quy tắc quan hệ:** `1 : *` một chiều (`Single direction`) từ `DimTask[task]`, `DimModel[model]` và `DimBatch[batch_size]` sang **cả hai** bảng `FactByConfig` và `FactRuns`. Slicer Batch lấy từ `DimBatch`, nên số lần đo ở đầu trang và biểu đồ GPU/RAM/CPU đổi theo (kiểm tra nhanh: chọn Batch 8 phải ra `41/93 cấu hình (450 lần đo sạch)`).
- **Đơn vị phân tích chính:** mọi KPI và biểu đồ tổng hợp đều tính trên **`FactByConfig` (93 cấu hình)** để tránh giả lặp 11 lần đo; `FactRuns` chỉ dùng cho cơ cấu GPU/RAM/CPU.
- **Bảng tham số What-If (Trang 5):** `Sim_Task`, `Sim_Params`, `Sim_Batch`, `Sim_InputLen`, `Sim_OutputLen`, `Sim_VolumeM`, `Sim_PUE`, `Sim_BatchAxis`, `Sim_PUEAxis` (các bảng DAX độc lập phục vụ mô phỏng kịch bản theo thời gian thực). `Sim_Params` lấy đúng số tham số của 12 mô hình từ `dataset_by_config.csv` (2 chữ số thập phân, không làm tròn) để khớp với vùng đo trong `models/poly2_log10_wh.json`; mốc `500` cố ý nằm ngoài vùng đo để minh hoạ cảnh báo ngoại suy.

---

## 3. Hệ thống màu sắc & Thiết kế Power BI (Executive Navy)

Áp dụng nguyên tắc **60 – 30 – 10** kết hợp bảng màu 5 task đồng bộ với notebook EDA (`04_eda.ipynb`):

| Vai trò / Task | Mã HEX | Ứng dụng trong Power BI |
|---|---|---|
| Thanh điều hướng trái (Left Nav Rail) | `#0F243E` | Giữ cố định 6 trang, nút điều hướng `PageNavigation` + `ClearAllSlicers` |
| Nền canvas / Nền thẻ | `#F4F6FA` / `#FFFFFF` | Viền mảnh `#E2E8F0`, không đổ bóng nặng |
| Chủ đạo / Chi phí / Carbon / Hiệu quả | `#1F3A5F` / `#F18F01` / `#0D9488` / `#257DE0` | Thanh nhấn trái `accentBar` trên từng KPI card và màu biểu đồ chính |
| Bảng màu 5 task cố định | `#257de0`, `#f47230`, `#00b894`, `#f2a600`, `#ee7fac` | Thống nhất trên biểu đồ đường, cột nhóm và scatter |

Custom theme được đăng ký sẵn bên trong file `.pbix` / `.pbip` và xuất riêng tại `dashboard/powerbi/ds111_theme.json`.

---

## 4. Bộ Measures DAX (`_Measures`, 30+ measures)

Toàn bộ measures được tổ chức trong 6 Display Folders (xem chi tiết tại `dashboard/powerbi/measures.dax`):
- **`01. KPI Tong quan`:** `Wh Trung vi`, `VND 1M Trung vi`, `kgCO2 1M Trung vi`, `Bien do Dat Re`, `ms per Query`, `So cau hinh`, `So lan do sach`.
- **`02. Toi uu Batch & Cau hinh`:** tính trung vị theo **cặp đối chứng chuẩn (`MEDIANX`)** cho `He so giam Batch 1-8` (`5,80×`), `Giam Batch 1-8 Sinh` (`6,14×`), `Giam Batch 1-8 Khong sinh` (`1,64×`) và `Tang Output 20-100` (`4,75×`).
- **`03. Co cau & Do luong`:** `GPU Share`, `RAM Share`, `CPU Share`, `CV Trung vi` (`1,52%`), `Ti so CC NVML` (`1,155`, GPU CodeCarbon / GPU NVML), `GPU NVML W` (`65,2 W`).
- **`04. So sanh Luccioni`:** `T4 kWh 1000q`, `Luccioni kWh 1000q`, `Ti so Luccioni`, `Poly2 B Sai TV` (`15,6%`).
- **`05. Mo phong Poly2 (DAX)`:** thực thi trực tiếp trọng số mô hình Đa thức bậc 2 (`StandardScaler` + 54 hạng tử bậc 2 từ `models/poly2_log10_wh.joblib`, sai lệch so với scikit-learn `< 10⁻¹⁴`) để tính `Sim Wh Du doan`, `Sim Chi phi Thang VND`, `Sim CO2 Thang kg`, `Sim Tiet kiem Batch 8 VND`, kịch bản `Batch 1 → 32`, `PUE 1.0 → 2.0` và kiểm tra tự động vùng áp dụng `Sim Canh bao mien`.
- **`06. Chu thich dong`:** `Tom tat bo loc dong` — phụ đề tự động cập nhật số cấu hình, số lần đo và chi phí trung vị mỗi khi người dùng thay đổi slicer.

---

## 5. Cấu trúc 6 trang Dashboard trong Power BI (`1280 × 720`)

Cả 6 trang dùng chung **Left Navigation Rail** bên trái (trong Power BI Desktop phải giữ `Ctrl` rồi bấm, vì bấm thường ở chế độ chỉnh sửa chỉ chọn nút; sau khi publish lên Power BI Service thì bấm thường là chuyển trang. Nút đặt lại bộ lọc cũng vậy) cùng **4 Slicer đồng bộ (`syncGroup`)** ở Trang 1–4 và Trang 6, cùng nút **`↺ Đặt lại bộ lọc`** (`ClearAllSlicers`):

1. **`1. Tổng quan`:** dải **Goal + 3 Key Result** (`✓ Đạt / ✗ Chưa đạt`), 4 KPI accent-bar, biểu đồ thanh ngang thang log Wh/truy vấn, cơ cấu GPU/RAM/CPU (đủ 5 task), **Combo Chart** `VND/1M + thời gian GPU mỗi truy vấn (ms)`, và bảng tổng hợp 5 task có **Data Bars** (`Wh/Q`) + **Gradient** (`VND/1M`).
2. **`2. Batch & Độ dài`:** 4 KPI đối chứng cặp (`6,14×`, `1,64×`, `4,75×`, `1.474×`), đường log `Batch 1 → 8 → 32`, đường `Output 20 → 50 → 100` đã lọc `Output > 0` tách riêng 5 mô hình sinh, cột phân loại `Input 0 / 32 / 128`, và scatter log-log `Tham số (M) vs Wh` (ngoại lệ `T5-small`).
3. **`3. Đo lường & Bài 5`:** 4 KPI chất lượng đo & Bài 5 (`1,52%`, `1,155`, `65,2 W`, `15,6%`), đối chiếu `Nhóm đo T4 vs Luccioni 2024 A100` (`kWh/1.000q`, thang log), scatter `CodeCarbon/NVML vs GPU NVML (W)`, và bảng so sánh 5 mô hình Bài 5 có tô màu **Gradient** (`B R²`, `B Sai TV %`).
4. **`4. Chi tiết mô hình`:** xếp hạng trọn vẹn **12/12 mô hình** theo trung vị Wh/truy vấn (thang log, không thanh cuộn) và bảng tra cứu 93 cấu hình (`FactByConfig`) tích hợp **Data Bars** (`Wh/Q`, `VND/1M`) và **Traffic-Light Icons** cảnh báo cột `CV %` (`< 2%` xanh, `2–5%` vàng, `≥ 5%` đỏ).
5. **`5. Mô phỏng Poly2`:** công cụ **What-If Calculator nguyên bản bằng DAX** với 7 slicer tham số (`Task`, `Tham số M`, `Batch`, `Input`, `Output`, `Triệu Q/tháng`, `PUE`), cảnh báo ngoại suy vùng đo T4 tự động, 4 KPI dự đoán chi phí/CO₂/tiết kiệm Batch 8, cùng 2 biểu đồ so sánh trực tiếp kịch bản `Batch 1 → 32` và `PUE 1.0 → 2.0`. Với task sinh nội dung, `Batch 16` và `32` là ngoại suy vì chỉ đo đến `Batch 8`.
6. **`6. Phân bố (Python)`:** 2 **Python Visual** vẽ bằng `matplotlib` / `seaborn` (mã ở `dashboard/python_visuals/`): histogram + KDE theo nhóm task và violin + box plot theo 5 task (thang log). Cả hai lọc theo 4 slicer.

> **Thời gian GPU / truy vấn không phải độ trễ người dùng chờ.** Số này là thời gian chạy cả lô chia cho số truy vấn trong lô, nên giảm khi tăng batch, trong khi thời gian chờ của cả lô lại tăng.

---

## 6. Cách mở và tạo lại bằng code

- **Mở nhanh để xem / thuyết trình:** mở trực tiếp `dashboard/powerbi/DS111_AI_Energy.pbix` bằng Microsoft Power BI Desktop. Khi được hỏi **Enable script visuals**, bấm **Enable** để Trang 6 vẽ được. Trang 6 cần máy có Python với `pandas`, `matplotlib`, `seaborn` (**File → Options → Python scripting** chọn thư mục Python); 5 trang còn lại không cần.
- **Mở bản mã nguồn `.pbip`:** mở `dashboard/powerbi/DS111_AI_Energy/DS111_AI_Energy.pbip` (nếu mới clone từ Git, bấm **Home → Refresh** 1 lần để nạp dữ liệu từ bảng CSV nhúng sẵn).
- **Tạo lại toàn bộ bảng CSV, theme, DAX và dự án `.pbip` từ code:**
  ```bash
  python dashboard/build_powerbi.py
  ```
