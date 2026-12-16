# archive/ · Bản cũ, không dùng nữa

Thư mục này lưu các file của những lần làm trước, đã được thay bằng bản mới. **Không dùng cho phân tích.** Giữ lại chỉ để tra cứu khi cần biết trước đây nhóm đã làm gì.

| File | Là gì | Được thay bằng |
|---|---|---|
| `data/Dataset_Nhom_24cot_flag_cu.csv` | Dataset 24 cột đầu tiên của nhóm: số đo + cột tính toán + cột đánh dấu ngoại lệ theo quy tắc 3×MAD | `data/raw/Dataset_raw.csv` (bước thu thập) và `data/processed/dataset_clean.csv` (tiền xử lý). Quy tắc 3×MAD đã bỏ |
| `data/dataset_final_chay_thu_93dong.csv` | Lượt chạy thử, mỗi cấu hình đo 1 lần (93 dòng) | Lượt đo thật, 11 lần mỗi cấu hình |
| `data/dataset_clean_cu.csv`, `data/dataset_by_config_cu.csv` | Kết quả notebook cũ `03_tien_xu_ly_eda.ipynb` (1.023 dòng, có cột `is_image`, `is_generative`) | `data/processed/dataset_clean.csv`, `dataset_by_config.csv` |
| `notebooks/finallll_ghep_va_flag_cu.ipynb` | Notebook ghép + đánh dấu ngoại lệ của nhóm (chạy trên Kaggle) | `notebooks/02_thu_thap_va_ghep.ipynb` và `03_tien_xu_ly.ipynb` |
| `figures/01–06` | Hình của notebook cũ `03_tien_xu_ly_eda.ipynb` | `reports/figures/eda_01–07` |

Lý do thay từng file: `docs/lich_su_va_quyet_dinh.md`.
