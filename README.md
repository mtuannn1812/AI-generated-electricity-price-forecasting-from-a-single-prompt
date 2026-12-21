# DS111 · Điện năng suy luận của mô hình AI

Đồ án nhóm 3 người, môn DS111 (Phân tích dữ liệu), UIT, HK1 2026–2027.

> Một truy vấn AI tốn bao nhiêu điện (Wh), và yếu tố nào quyết định: loại task, kích thước mô hình, batch size, độ dài input, độ dài output? Quy ra VND và gCO2 theo số liệu Việt Nam.

Nhóm **tự đo** điện năng trên Google Colab (GPU Tesla T4) bằng CodeCarbon, đối chiếu bằng NVML: 12 mô hình, 5 task, 93 cấu hình × 11 lần lặp = 1.023 lần đo. Bài báo Luccioni và cộng sự (2024) chỉ dùng làm phương pháp và mốc so sánh.

## Luồng xử lý

| Bước | Notebook | Vào | Ra | Trạng thái |
|---|---|---|---|---|
| 0. Đo | `notebooks/01_do_dien_colab.ipynb` (chỉ chạy trên Colab GPU) | | `data/raw/runs.csv` | Xong |
| 1. Thu thập và ghép | `notebooks/02_thu_thap_va_ghep.ipynb` | `data/raw/`, `data/reference/` | `data/raw/Dataset_raw.csv` (1.023 × 17) | Xong |
| 2. Tiền xử lý (Bài 2) | `notebooks/03_tien_xu_ly.ipynb` | `Dataset_raw.csv` | `data/processed/` | Xong |
| 3. EDA (Bài 4) | `notebooks/04_eda.ipynb` | `data/processed/` | `reports/figures/eda_01–07` | Xong |
| 4. Dự đoán (Bài 5) | `notebooks/05_du_doan.ipynb` | `data/processed/X.csv`, `y.csv`, `groups.csv` | `models/poly2_log10_wh.joblib`, `reports/ket_qua_mo_hinh.csv` | Xong |
| 5. Dashboard (Bài 3) | `dashboard/build_powerbi.py` | `data/processed/`, `data/reference/`, `models/`, `reports/` | `dashboard/powerbi/DS111_AI_Energy.pbix` & `.pbip` (6 trang) | Xong |
| 6. Slide | `slides/main.typ` (Typst) | `slides/assets/` | `slides/Nhom20_Slide.pdf` (16 trang) | Xong |
| 7. Báo cáo cuối | | `data/processed/`, `reports/figures/` | `reports/Nhom20_Bao_cao.docx` | Bản nháp |

## Cấu trúc thư mục

```
├── README.md                    file này
├── requirements.txt
├── data/
│   ├── raw/                     DỮ LIỆU THÔ (chưa làm sạch)
│   │   ├── runs.csv             số đo gốc từ Colab, 1.023 × 16. Không sửa tay
│   │   └── Dataset_raw.csv      runs.csv + cột ghép từ bài báo, 1.023 × 17 (do notebook 02 tạo)
│   ├── reference/               SỐ LIỆU TRA CỨU BÊN NGOÀI. Không sửa tay
│   │   ├── luccioni_table2.csv  Bảng 2 của Luccioni và cộng sự (2024)
│   │   └── constants.csv        giá điện EVN, hệ số phát thải lưới điện Việt Nam
│   └── processed/               DỮ LIỆU ĐÃ XỬ LÝ (do notebook 03 tạo)
│       ├── dataset_clean.csv    1.019 lần đo sau làm sạch, 34 cột → EDA, dashboard
│       ├── dataset_by_config.csv  93 cấu hình (gộp các lần lặp) → kiểm định, dashboard
│       ├── X.csv, y.csv         9 đặc trưng và biến mục tiêu → Bài 5
│       └── groups.csv           tên mô hình của từng dòng → chia nhóm khi đánh giá ở Bài 5
├── notebooks/                   chạy theo thứ tự số
│   ├── 01_do_dien_colab.ipynb   đo điện trên Colab GPU          → data/raw/runs.csv
│   ├── 02_thu_thap_va_ghep.ipynb  ghép số đo với bài báo        → data/raw/Dataset_raw.csv
│   ├── 03_tien_xu_ly.ipynb      tiền xử lý (Bài 2)              → data/processed/
│   ├── 04_eda.ipynb             EDA (Bài 4)                     → reports/figures/
│   └── 05_du_doan.ipynb         dự đoán (Bài 5)                 → models/, reports/
├── models/                      mô hình dự đoán cuối (đa thức bậc 2) + vùng áp dụng (.json)
├── dashboard/                   dashboard Power BI Desktop 6 trang (DS111_AI_Energy.pbix, .pbip, Star Schema CSV, DAX, Python Visual)
├── reports/
│   ├── figures/                 hình EDA (eda_01–07), mô hình (model_01–07), hình cho báo cáo và slide (bc_01–06)
│   ├── ve_hinh_bao_cao.py       vẽ các hình bc_* từ data/processed/
│   ├── ket_qua_mo_hinh.csv      so sánh các mô hình theo 3 cách chia
│   ├── Nhom20_Bao_cao.docx      bản nháp báo cáo, chỗ tô vàng là phần nhóm phải điền
│   ├── Template_DS111.docx      mẫu Word để viết báo cáo đồ án
│   └── Template_Slide_DS111.pptx  hướng dẫn làm slide của giảng viên
├── slides/                      slide thuyết trình bằng Typst: template, nội dung, PDF (xem slides/README.md)
├── docs/
│   ├── mo_ta_du_lieu.md         data card: 17 cột, cách đo, kiểm tra chất lượng, hạn chế
│   ├── ke_hoach_phan_tich.md    kế hoạch và kết quả từng bước Bài 2 → 4 → 5 → 3
│   ├── lich_su_va_quyet_dinh.md dòng thời gian, quyết định và phương án đã bỏ
│   ├── huong_dan_powerbi.md     phối màu và dựng dashboard Power BI
│   └── phan_cong/               chia việc 3 thành viên ở giai đoạn thu thập
└── archive/                     BẢN CŨ, KHÔNG DÙNG NỮA (chỉ để tra cứu, xem archive/README.md)
```

Quy ước: `raw/` là dữ liệu chưa làm sạch, `processed/` là dữ liệu do code làm sạch và biến đổi, `reference/` là số liệu lấy từ nguồn ngoài. `data/raw/Dataset_raw.csv` và mọi file trong `data/processed/` đều tạo lại được bằng cách chạy notebook.

## Kết quả EDA chính

Chi tiết và bảng tổng kết: `notebooks/04_eda.ipynb` mục 10.

- 5 task chia thành **2 nhóm**: task sinh nội dung (text generation, summarization) tốn điện gấp 22–39 lần task không sinh theo trung bình nhân, 27–32 lần theo trung vị (ANOVA η² = 0,716 trên 93 cấu hình).
- Batch 1 → 8 giảm điện trung vị 6,1 lần ở task sinh nội dung, nhưng chỉ 1,6 lần ở task không sinh.
- Điện gần tỉ lệ thuận với số token output: output dài gấp 5 lần thì điện tăng 4,75 lần.
- Chi phí điện cho 1 triệu truy vấn trên T4: khoảng 242 VND (task không sinh) so với 6.596–7.780 VND (task sinh), trung vị theo cấu hình.

## Kết quả dự đoán (Bài 5)

Chi tiết: `notebooks/05_du_doan.ipynb` mục 9. Mô hình chính: hồi quy đa thức bậc 2 trên `log10(wh_per_query)`; baseline: hồi quy tuyến tính bội.

| Tình huống dùng | R² | Sai trung vị |
|---|---|---|
| Cấu hình mới của mô hình AI đã đo | 0,992 | 11,2% |
| **Mô hình AI mới, đo trước 1 cấu hình (cân bằng 12 MH)** | **0,988** | **15,6%** *(macro 12 MH: 16,4%; macro 5 task: 16,1%; gộp thô: 11,9%)* |
| Mô hình AI mới, không đo gì | 0,933 | 51,3% |

Mục 6.2 của notebook có confusion matrix theo 4 mức điện (đa thức bậc 2 đúng mức 94% ở tình huống "mô hình AI mới, đo trước 1 cấu hình" sau cân bằng trọng số 12 mô hình), residual plot và heatmap sai số theo task (`reports/figures/model_05–07`).

Chỉ dùng trong vùng dữ liệu đã đo (5 task, khoảng số tham số và độ dài đã đo của từng task, GPU T4); không ngoại suy sang LLM lớn hay GPU khác.

## Quy tắc

1. Không sửa tay `data/raw/runs.csv` và `data/reference/`. `Dataset_raw.csv` và mọi file trong `data/processed/` chỉ được tạo lại bằng notebook.
2. Giữ nguyên tên 5 task (khoá ghép): `text classification`, `question answering`, `image classification`, `text generation`, `summarization`.
3. 11 lần lặp không độc lập: kiểm định trên 93 cấu hình; mô hình đánh giá bằng `GroupKFold` và `LeaveOneGroupOut` theo `model`, không chia ngẫu nhiên theo dòng.
4. Mục tiêu: `log10(wh_per_query)`, với `wh_per_query = kwh × 1000 / n_queries`.
5. Mọi con số trong báo cáo phải chạy ra từ code.

## Chạy lại

```bash
pip install -r requirements.txt
jupyter nbconvert --to notebook --execute --inplace notebooks/02_thu_thap_va_ghep.ipynb
jupyter nbconvert --to notebook --execute --inplace notebooks/03_tien_xu_ly.ipynb
jupyter nbconvert --to notebook --execute --inplace notebooks/04_eda.ipynb
jupyter nbconvert --to notebook --execute --inplace notebooks/05_du_doan.ipynb
python dashboard/build_powerbi.py     # tạo lại Star Schema CSV, theme, DAX và dự án Power BI Desktop (.pbip)
```

`01_do_dien_colab.ipynb` cần Colab có GPU (`codecarbon`, `transformers`, `torch`, `pynvml`); không cần chạy lại vì số đo đã có trong `data/raw/runs.csv`.
