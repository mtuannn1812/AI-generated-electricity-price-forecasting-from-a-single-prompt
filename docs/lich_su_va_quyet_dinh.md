# Lịch sử và quyết định

Ghi lại những gì đã làm, vì sao, và các phương án đã bỏ. Giờ là giờ Việt Nam.

---

## 1. Dòng thời gian

| Thời điểm | Việc | Kết quả |
|---|---|---|
| 10/11 12:00 | Kế hoạch ban đầu: chép và digitize số từ 3 bài báo (Luccioni, Microsoft, Epoch), sinh 10–20 nghìn dòng mô phỏng | Bị đánh giá là không đạt (mục 3) |
| 10/11 12:10 | Đổi hướng: **tự đo** điện năng trên Colab, ghép với bài báo | Hướng hiện tại |
| 10/11 12:40 | Viết notebook đo: 12 mô hình, 93 cấu hình × 11 lần lặp | `notebooks/01_do_dien_colab.ipynb` |
| 10/11 12:50 | Chia việc 3 người: A đo, B tham chiếu, C ghép và mô tả | `docs/phan_cong/` |
| 10/11 13:40 | B: chép Bảng 2 Luccioni, tra giá điện EVN và hệ số phát thải | `data/reference/` |
| 10/11 13:05–13:25 | Chạy thử 93 dòng (`REPEATS = 1`) | 16 lần đo < 2 giây; `kwh` cao hơn NVML ~15–18% |
| 10/11 14:20 | Đề xuất notebook đo bản 2 (tăng số batch) | **Nhóm không dùng**; chạy bản 1 |
| 10/11 18:05–21:20 | Chạy thật bản 1 với `REPEATS = 11` | 1.023 dòng, không bị ngắt |
| 10/11 21:45 | Đánh giá dataset đầy đủ theo slide Bài 2–5 | Dataset đạt; quy tắc flag cũ quá chặt; lập kế hoạch ML |
| 10/11 22:00 | Sửa quy tắc flag: 10% quanh median, không loại lần đo ngắn | `keep` 804 → 1.019 dòng, 81 → 93 cấu hình |
| 10/11 22:04 | Tách bước thu thập khỏi tiền xử lý: dataset nộp chỉ gồm số đo + cột ghép | `Dataset_raw.csv` 17 cột, notebook thu thập |
| 10/11 22:11 | Báo cáo PDF bước thu thập (7 trang) | `bao_cao_thu_thap_du_lieu.pdf` (không có trong project, xem mục 4) |
| 11/12 | Sắp xếp tài liệu dự án | File này, `docs/` |
| 11/12 | Tiền xử lý + trực quan hoá trong một notebook | `03_tien_xu_ly_eda.ipynb` (đã thay, xem mục 5) |
| 16/12 | Tách tiền xử lý thành notebook riêng: bỏ cột chỉ báo `is_image`/`is_generative`, chứng minh rò rỉ bằng dữ liệu, bỏ 4 lần đo ngoại lệ, xuất X/y/groups | `notebooks/03_tien_xu_ly.ipynb`, `data/processed/` |
| 16/12 | EDA (Bài 4): kiểm định trên 93 cấu hình, tỉ số cặp cấu hình, so với Luccioni, quy ra VND/CO2 | `notebooks/04_eda.ipynb`, `reports/figures/eda_01–07` |
| 16/12 | Sắp xếp lại repo: `raw/` = dữ liệu thô (`runs.csv`, `Dataset_raw.csv`), `processed/` = dữ liệu đã xử lý; đánh số notebook 01–04; gộp các thư mục `legacy/` vào `archive/` | `README.md` |
| 16/12 | Dự đoán (Bài 5): hồi quy đơn, bội, đa thức bậc 1–4, đối chứng random forest; ba cách chia; mô hình cuối đa thức bậc 2 | `notebooks/05_du_doan.ipynb`, `models/`, `reports/ket_qua_mo_hinh.csv` |

---

## 2. Quyết định và lý do

| # | Quyết định | Lý do | Phương án đã bỏ |
|---|---|---|---|
| 1 | Tự đo bằng CodeCarbon trên Colab | Dữ liệu tự tạo; mỗi dòng trả lời được "đo ở đâu" | Digitize hình; sinh dữ liệu từ mean/std |
| 2 | Thiết kế nhân tố đầy đủ + 11 lần lặp | Có biến thiên thật để phân tích; lặp để đo độ nhiễu | Mọi lần chạy cùng cấu hình |
| 3 | Đo đối chiếu bằng NVML | Kiểm chứng bằng dụng cụ thứ hai | Chỉ tin CodeCarbon |
| 4 | Ghép bài báo theo cột, khoá `task` | Khác GPU/mô hình, không cùng bản chất với một lần đo | Nối 10 dòng paper vào dataset |
| 5 | Dataset nộp = 16 cột đo + 1 cột ghép | Thu thập không mang quyết định phân tích; phần flag thành nội dung EDA | Dataset 24 cột có sẵn flag |
| 6 | Ngoại lệ = lệch > 10% median cấu hình | Lần lặp chỉ lệch ~1,5% | 3×MAD (đánh dấu 85 dòng lệch ~3%) |
| 7 | Không loại lần đo < 2 giây | Nhiễu 2,7% so với 1,7%; loại thì mất 13 cấu hình | Loại 151 dòng |
| 8 | Mục tiêu `log10(wh_per_query)` | Lệch phải mạnh, trải 1.767 lần | Mục tiêu gốc |
| 9 | Chia theo nhóm (cấu hình/mô hình) | Lần lặp không độc lập | Chia ngẫu nhiên theo dòng |
| 10 | Hệ số phát thải năm 2023 | Đã đối chiếu nhiều nguồn | Số 2024 chưa đối chiếu |
| 11 | Không thêm `is_image`, `is_generative` | Trùng tuyệt đối với one-hot `task` → đa cộng tuyến hoàn toàn | Điền 0 + cột chỉ báo |
| 12 | Kiểm định và tương quan ở EDA chạy trên 93 cấu hình | Lần lặp không độc lập; trên 1.019 dòng F phình 11,5 lần | Kiểm định trên từng lần đo |
| 13 | So tác dụng một yếu tố bằng cặp cấu hình chỉ khác yếu tố đó | Mức của batch/output/input không trực giao giữa các task | So thô theo nhóm trên toàn bộ dữ liệu |
| 14 | Chênh CodeCarbon/NVML giải thích bằng GPU chạy dưới tải | EDA mục 7.1: tỉ số theo công suất rõ hơn theo thời gian đo | Giả thuyết cũ: do lần đo ngắn |
| 15 | Thước đo chính của Bài 5: bỏ-một-mô-hình + 1 cấu hình đo trước | Khớp cách dùng thật (đo 1 lần rồi suy ra phần còn lại); GroupKFold theo cấu hình quá lạc quan | Chỉ báo GroupKFold theo cấu hình |
| 16 | Mô hình chính: đa thức bậc 2; baseline: hồi quy tuyến tính bội | Bậc 2 tốt nhất ngoài mẫu; bậc 3–4 quá khớp | Bậc 3 (tốt hơn chút ở cách A nhưng kém ở cách B, C) |
| 17 | Random forest chỉ làm đối chứng | Không thắng bậc 2; không ngoại suy được; không nằm trong các bước Bài 5 của kế hoạch | Random forest làm mô hình chính |
| 18 | Mô hình chỉ dùng trong vùng dữ liệu đã đo | Ngoài vùng, các mô hình mâu thuẫn nhau; không có số đo để kiểm chứng | Ngoại suy sang LLM lớn |

---

## 3. Vì sao bỏ kế hoạch ban đầu

| Vấn đề | Chi tiết |
|---|---|
| Không phải dữ liệu tự tạo | Bảng 2 chép thẳng; nhóm Luccioni đã công khai dữ liệu qua demo tương tác, nên digitize hình chỉ tạo bản sao kém hơn |
| ML trên 10–20 dòng | Không đánh giá được mô hình |
| Mục tiêu là phép nhân | `energy = Wh/query × query_volume` → mô hình chỉ học lại công thức |
| Nhiễu Gauss quanh mean | Ra giá trị âm khi std ≈ mean (ví dụ image generation: std 3,31 > mean 2,907) |
| Hiểu sai số Epoch | ×2,2–2,9/năm là nhu cầu điện cho **training** mô hình frontier, không phải năng lực AI hay điện suy luận |
| Hiểu sai số Microsoft | 0,34 Wh là **trung vị ước lượng** bằng mô hình (H100, > 200 tỷ tham số), không phải số đo production; "4,32 Wh" là kịch bản test-time scaling |
| Đính chính nhỏ | Bảng 2 của Luccioni nằm ở **mục 4.1**, không phải 4.2 |

---

## 4. File không có trong project (cần thì tự thêm vào `docs/`)

| File | Ghi chú |
|---|---|
| `bao_cao_thu_thap_du_lieu.pdf` | Báo cáo bước thu thập đã gửi ngày 10/11; nội dung tương đương `docs/mo_ta_du_lieu.md` |
| `khung_lam_viec_do_dien_ai.html` | Sơ đồ phối hợp 3 người; không cần cho các bước sau |
| `do_dien_ai_colab_v2.ipynb` | Bản đo đề xuất, nhóm không dùng |
| `runs.csv` gốc của thành viên A | `data/raw/runs.csv` hiện là bản dựng lại từ 16 cột đầu của dataset nhóm, giá trị giống hệt; có file gốc thì thay vào |

---

## 5. Thư mục `archive/` (bản cũ, không dùng nữa)

| File | Là gì | Vì sao không dùng |
|---|---|---|
| `archive/data/Dataset_Nhom_24cot_flag_cu.csv` | Dataset đầy đủ + cột tính toán + flag theo quy tắc 3×MAD | Quy tắc flag cũ; trộn bước thu thập với tiền xử lý |
| `archive/data/dataset_final_chay_thu_93dong.csv` | Kết quả lượt chạy thử 93 dòng | Chỉ để tham khảo lượt thử |
| `archive/notebooks/finallll_ghep_va_flag_cu.ipynb` | Notebook ghép + flag của nhóm (đường dẫn Kaggle) | Thay bằng `02_thu_thap_va_ghep.ipynb`; flag chuyển sang bước tiền xử lý |
| `archive/data/dataset_clean_cu.csv`, `archive/data/dataset_by_config_cu.csv` | Kết quả của notebook cũ `03_tien_xu_ly_eda.ipynb` (1.023 dòng, có `is_image`/`is_generative`) | Thay bằng `data/processed/` |
| `archive/figures/01–06` | Hình của notebook cũ `03_tien_xu_ly_eda.ipynb` | Thay bằng `reports/figures/eda_01–07` |
| `notebooks/03_tien_xu_ly_eda.ipynb` | Notebook cũ gộp tiền xử lý + trực quan hoá, đã xoá (còn trong lịch sử git) | Thay bằng `03_tien_xu_ly.ipynb` + `04_eda.ipynb` |
