# DS111 · Điện năng suy luận của mô hình AI

Đồ án nhóm 3 người, môn DS111 (Phân tích dữ liệu), UIT, HK1 2026–2027.

> Một truy vấn AI tốn bao nhiêu điện (Wh), và yếu tố nào quyết định: loại task, kích thước mô hình, batch size, độ dài input, độ dài output? Quy ra VND và gCO2 theo số liệu Việt Nam.

Nhóm **tự đo** điện năng trên Google Colab (GPU Tesla T4) bằng CodeCarbon, đối chiếu bằng NVML: 12 mô hình, 5 task, 93 cấu hình × 11 lần lặp = 1.023 lần đo. Bài báo Luccioni và cộng sự (2024) chỉ dùng làm phương pháp và mốc so sánh.

## Luồng xử lý

| Bước | Notebook | Vào | Ra | Trạng thái |
|---|---|---|---|---|
| 0. Đo | `notebooks/01_do_dien_colab.ipynb` (chỉ chạy trên Colab GPU) | | `data/raw/runs.csv` | Xong |
| 1. Thu thập và ghép | `notebooks/02_thu_thap_va_ghep.ipynb` | `data/raw/`, `data/reference/` | `data/processed/Dataset_raw.csv` (1.023 × 17) | Xong |
| 2. Tiền xử lý (Bài 2) | `notebooks/tien_xu_ly.ipynb` | `Dataset_raw.csv` | `data/processed/prep/` | Xong |
| 3. EDA (Bài 4) | `notebooks/eda.ipynb` | `data/processed/prep/` | `reports/figures/eda_01–07` | Xong |
| 4. Dự đoán (Bài 5) | | `prep/X.csv`, `y.csv`, `groups.csv` | | Chưa làm |
| 5. Dashboard Power BI (Bài 3) | | `prep/dataset_clean.csv`, `dataset_by_config.csv` | | Chưa làm |
| 6. Báo cáo cuối | | | | Chưa làm |

## Cấu trúc thư mục

```
├── data/
│   ├── raw/runs.csv                 số đo gốc (không sửa)
│   ├── reference/                   bảng 2 của Luccioni, giá điện EVN, hệ số phát thải (không sửa)
│   ├── processed/Dataset_raw.csv    dataset bước thu thập
│   ├── processed/prep/              kết quả tiền xử lý: dataset_clean, dataset_by_config, X, y, groups
│   └── legacy/                      bản cũ, chỉ để tra cứu
├── notebooks/                       01 → 02 → tien_xu_ly → eda
├── reports/figures/                 hình của EDA (legacy/: hình cũ)
├── docs/
│   ├── mo_ta_du_lieu.md             data card: 17 cột, cách đo, kiểm tra chất lượng, hạn chế
│   ├── ke_hoach_phan_tich.md        kế hoạch và kết quả từng bước Bài 2 → 4 → 5 → 3
│   ├── lich_su_va_quyet_dinh.md     dòng thời gian, quyết định và phương án đã bỏ
│   └── phan_cong/                   chia việc giai đoạn thu thập
├── PowerBI_Phoi_mau_va_Dashboard_chuyen_nghiep.md
└── requirements.txt
```

## Kết quả EDA chính

Chi tiết và bảng tổng kết: `notebooks/eda.ipynb` mục 10.

- 5 task chia thành **2 nhóm**: task sinh nội dung (text generation, summarization) tốn điện gấp 22–39 lần task không sinh (ANOVA η² = 0,716 trên 93 cấu hình).
- Batch 1 → 8 giảm điện trung vị 6,1 lần ở task sinh nội dung, nhưng chỉ 1,6 lần ở task không sinh.
- Điện gần tỉ lệ thuận với số token output: output dài gấp 5 lần thì điện tăng 4,75 lần.
- Chi phí điện cho 1 triệu truy vấn trên T4: khoảng 242 VND (task không sinh) so với 6.596–7.780 VND (task sinh), trung vị theo cấu hình.

## Quy tắc

1. Không sửa `data/raw/` và `data/reference/`. Mọi biến đổi làm bằng code, ghi ra file mới.
2. Giữ nguyên tên 5 task (khoá ghép): `text classification`, `question answering`, `image classification`, `text generation`, `summarization`.
3. 11 lần lặp không độc lập: kiểm định trên 93 cấu hình; mô hình đánh giá bằng `GroupKFold` và `LeaveOneGroupOut` theo `model`, không chia ngẫu nhiên theo dòng.
4. Mục tiêu: `log10(wh_per_query)`, với `wh_per_query = kwh × 1000 / n_queries`.
5. Mọi con số trong báo cáo phải chạy ra từ code.

## Chạy lại

```bash
pip install -r requirements.txt
jupyter nbconvert --to notebook --execute --inplace notebooks/02_thu_thap_va_ghep.ipynb
jupyter nbconvert --to notebook --execute --inplace notebooks/tien_xu_ly.ipynb
jupyter nbconvert --to notebook --execute --inplace notebooks/eda.ipynb
```

`01_do_dien_colab.ipynb` cần Colab có GPU (`codecarbon`, `transformers`, `torch`, `pynvml`); không cần chạy lại vì số đo đã có trong `data/raw/runs.csv`.
