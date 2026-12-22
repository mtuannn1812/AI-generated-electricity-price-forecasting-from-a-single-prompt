#import "common.typ": *

#slide-content(bt("Phương pháp", "Sáu bước, có một lần quay lại"), [
  #let buoc(n, ten, mo-ta) = [#text(size: 14pt, weight: "bold", fill: dark-red)[#n. #ten] \ #v(1pt) #text(size: 12.5pt)[#mo-ta]]
  #flow(height: 92pt,
    buoc(1, [Bài toán], [Wh mỗi truy vấn và yếu tố quyết định]),
    buoc(2, [Thu thập], [Colab T4, 1.023 lần đo]),
    buoc(3, [Xử lý], [Bỏ 4 lần lệch, lấy log, mã hoá]),
    buoc(4, [EDA], [So cặp, kiểm định trên 93 cấu hình]),
    buoc(5, [Dự đoán], [Hồi quy bậc 1–4, ba cách chia]),
    buoc(6, [Ứng dụng], [Dashboard, mô phỏng, đề xuất]),
  )
  #v(18pt)
  #callout(title: [Vòng lặp từ bước 5 về bước 3])[
    Lần đầu đưa số tham số và batch size ở dạng gốc: R² trên mô hình AI mới chỉ 0,508. \
    Lấy $log_10$(số tham số) và $log_2$(batch): R² lên *0,933*.
  ]
])

#slide-content(bt("Tiền xử lý", "Lấy log để biến mục tiêu gần đối xứng"), [
  #two-col(widths: (1fr, 1.05fr), valign: horizon, [
    #image("../assets/bc_06_phan_phoi.png", width: 100%, alt: "Hai biểu đồ tần suất: Wh mỗi truy vấn lệch phải mạnh, sau khi lấy log gần đối xứng")
  ], [
    $ y = log_10 ("kwh" times 1000 / "n_queries") $
    #v(6pt)
    - Bỏ 4 lần đo lệch quá 10% so với trung vị của cấu hình, còn *1.019*
    - Ô trống của input_len, output_len điền *0* (không có token)
    - *9 đặc trưng* đều biết trước khi chạy: 5 cột one-hot của task, #box[$log_10$(số tham số)], #box[$log_2$(batch)], input, output
    - Loại các cột chỉ có sau khi đo: thêm một cột là R² nhảy từ 0,788 lên trên 0,99 (*lộ đáp án*)
  ])
])

#slide-content(bt("EDA", "Sinh nội dung tốn điện gấp 27–32 lần"), [
  #align(center, image("../assets/bc_02_wh_theo_task.png", height: 262pt, alt: "Biểu đồ hộp điện năng mỗi truy vấn của 5 tác vụ, thang log"))
  #v(4pt)
  #callout[Riêng loại tác vụ giải thích khoảng *72%* biến thiên (ANOVA trên 93 cấu hình, F~=~55,5). \ Bên trong mỗi nhóm không thấy khác biệt có ý nghĩa thống kê.]
])

#slide-content(bt("EDA", "Batch và độ dài output đổi lượng điện nhiều lần"), [
  #align(center, image("../assets/bc_03_yeu_to.png", height: 272pt, alt: "Ba biểu đồ đường: tác dụng của batch size, độ dài output và độ dài input"))
  #v(2pt)
  #align(center)[Batch và input tác động *khác nhau tuỳ tác vụ*, nên mô hình cần tích chéo giữa hai yếu tố. \ #text(size: 13pt, fill: muted)[TC: text classification; QA: question answering]]
])

#slide-content(bt("Dự đoán", "Chia dữ liệu giống tình huống dùng thật"), [
  #let cach(ten, mo-ta, mau) = align(center)[
    #text(weight: "bold", fill: dark-red)[#ten]
    #v(2pt)
    #luoi(mau)
    #v(3pt)
    #text(size: 14.5pt)[#mo-ta]
  ]
  #let test-a = ((0, 2), (1, 5), (2, 0), (2, 4), (3, 3), (4, 1), (4, 6))
  #grid(columns: (1fr,) * 3, column-gutter: 20pt,
    cach([A. Cấu hình mới], [Mô hình AI đã được đo], (i, j) => if (i, j) in test-a { c-test } else { c-train }),
    cach([B. Đo trước 1 cấu hình], [Mô hình AI mới; *thước đo chính*], (i, j) => if i == 2 { if j == 3 { c-ref } else { c-test } } else { c-train }),
    cach([C. Không đo gì], [Mô hình AI mới; khó nhất], (i, j) => if i == 2 { c-test } else { c-train }),
  )
  #v(6pt)
  #align(center)[#chu-giai(c-train)[huấn luyện] #h(18pt) #chu-giai(c-ref)[cấu hình đo trước (huấn luyện)] #h(18pt) #chu-giai(c-test)[kiểm tra] #h(18pt) #text(size: 14pt, fill: muted)[hàng: mô hình AI, cột: cấu hình]]
  #v(8pt)
  #callout[Chia ngẫu nhiên theo dòng cho R² *0,997* nhưng là số ảo: cùng một cấu hình nằm ở cả hai tập.]
])

#slide-content(bt("Dự đoán", "Chọn đa thức bậc 2 vì ổn định"), [
  #let d(..x) = x.pos().map(c => text(weight: "bold", fill: dark-red)[#c])
  #data-table(columns: (2.2fr, 1fr, 1fr, 1fr, 1fr, 1.15fr, 1.15fr), size: 16pt,
    [*Mô hình*], [*Số biến*], [*R² A*], [*R² B*], [*R² C*], [*Sai số B*], [*Sai số C*],
    [Tuyến tính bội (cơ sở)], [9], [0,913], [0,836], [0,795], [84,3%], [95,9%],
    ..d([Đa thức bậc 2], [54], [0,992], [0,988], [0,933], [15,6%], [51,3%]),
    [Đa thức bậc 3], [219], [0,996], [0,988], [0,927], [12,9%], [50,3%],
    [Đa thức bậc 4], [714], [0,993], [0,980], [0,889], [16,9%], [82,3%],
    [Random forest], [9], [0,993], [0,912], [0,909], [44,7%], [61,4%],
  )
  #text(size: 13pt, fill: muted)[Sai số: trung vị của sai số phần trăm trên thang Wh.]
  #v(4pt)
  - Bậc 3 sai ít hơn một chút ở cách B, nhưng 219 biến chỉ có hạng 59 và phép giải thất bại 2 lần
  - Random forest ngang bậc 2 ở cách A, kém hẳn khi gặp mô hình AI mới
])

#slide-content(bt("Dự đoán", "Đo trước một cấu hình, sai số từ 51,3% còn 15,6%"), [
  #align(center, image("../assets/bc_04_mo_hinh.png", height: 262pt, alt: "Trái: sai số trung vị của ba mô hình theo ba cách chia. Phải: dự đoán so với đo được"))
  #v(2pt)
  - Cách B: 90% dự đoán sai dưới 39,5%; summarization 8,4%, phân loại ảnh 26,4%
  - Chỉ dùng trong vùng đã đo: 5 tác vụ, 12–355 triệu tham số, GPU T4
])

#slide-content(bt("Dashboard", "Sáu trang Power BI, có trang mô phỏng chi phí"), [
  #two-col(widths: (1.75fr, 1fr), valign: horizon, [
    #box(stroke: 0.6pt + rgb("#cfd6dc"), image("../assets/bc_05_dashboard.png", width: 100%, alt: "Trang tổng quan của dashboard Power BI"))
  ], [
    - *Mục tiêu:* giảm ít nhất 80% điện của nhóm sinh nội dung
    - *Ba kết quả then chốt:* điện giảm 6,14 lần nhờ batch, 4,75 lần nhờ rút output; dự đoán sai 15,6%
    - *Mô phỏng:* chọn tác vụ, số tham số, batch, độ dài, số truy vấn; xem ngay Wh, VND, CO#sub[2]
    #v(8pt)
    #callout[*Demo 5 phút*: lọc theo batch, rồi mở trang mô phỏng.]
  ])
])
