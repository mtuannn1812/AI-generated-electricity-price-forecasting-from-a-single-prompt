# Slide đồ án DS111 (Typst)

`Nhom20_Slide.pdf` là bản để thuyết trình (16 trang, 16:9). Nội dung bám theo `reports/Template_Slide_DS111.pptx` của giảng viên: giới thiệu 1 slide, mô tả dữ liệu 2 slide, nội dung 8 slide, kết quả 2 slide, Q&A; thuyết trình 10 phút, demo 5 phút.

## Biên dịch

**Trên typst.app:** tạo project trống, tải cả thư mục `slides/` lên, mở `main.typ`.

**Trên máy** (cần Typst 0.15 trở lên), chạy từ thư mục gốc của repo:

```bash
typst compile slides/main.typ slides/Nhom20_Slide.pdf
```

Không cần cài package hay font: font New Computer Modern có sẵn trong Typst.

## Cấu trúc

```
slides/
├── main.typ                   bìa và thứ tự các phần
├── noi_dung/                  NỘI DUNG ĐỒ ÁN, sửa ở đây
│   ├── common.typ             tên các phần, thẻ số lớn, lưới minh hoạ cách chia
│   ├── 01_gioi_thieu.typ
│   ├── 02_du_lieu.typ
│   ├── 03_noi_dung.typ
│   └── 04_ket_qua.typ
├── assets/                    hình, do reports/ve_hinh_bao_cao.py tạo (bc_05 là ảnh chụp dashboard)
├── lib.typ                    TEMPLATE: gom các file bên dưới
├── core/theme.typ             màu: xanh thẫm trùng dashboard Power BI, sửa `primary` để đổi cả bộ
├── templates/presentation.typ khung slide, chân trang, bảng, hai cột, ô, luồng, khung nhấn mạnh
├── pages/cover.typ            trang bìa
└── pages/front.typ            trang nội dung
```

## Dùng lại template

```typst
#import "lib.typ": *
#show: presentation.with(title: "Tên đề tài", author: ("SV 1", "SV 2"))

#slide-cover("Mã môn", "Tên môn", [Tên đề tài], [Tên nhóm], [Trường], "Khoa", "2026", footer: "Chữ giữa chân trang")

#slide-content([Tiêu đề], [
  #two-col([Cột trái], [Cột phải])
  #callout(title: [Ý chính])[Nội dung cần nhấn mạnh]
], source: [Nguồn số liệu])
```

Các khối có sẵn: `data-table`, `two-col`, `tile`, `callout`, `flow`, `slide-outline`.

## Trước khi nộp

Chỗ tô vàng ở slide 3 (hàm `can-xac-nhan`) là câu nhóm phải tự xác nhận. Sửa lại câu đó rồi bỏ hàm đi.

## Nguồn template

Template lấy từ project Typst của Lê Gia Bảo và Ngô Minh Tuấn (môn CS431), dựa trên kiểu dáng `tbaouit` của Nguyễn Thái Bảo. So với bản gốc, bản này chuyển tông đỏ sang xanh thẫm, đổi tên môn ở chân trang thành tham số `footer`, căn giữa tiêu đề theo chiều dọc, hiện lại dòng nguồn, thêm `valign` cho `two-col` và `height` cho `flow`. Nội dung của đồ án CS431 không được sao chép vào đây.
