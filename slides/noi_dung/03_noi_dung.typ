#import "common.typ": *

// Quy trình: mỗi bước một hình nhỏ vẽ từ dữ liệu của nhóm, đọc từ trái sang phải, hết hàng trên rồi xuống hàng dưới.
#slide-content(bt("Phương pháp", "Quy trình thực hiện"), {
  let cao = 84pt
  let nhat = rgb("#A9BBD1")
  let o(x, y, w, h, mau, r: 0pt) = place(top + left, dx: x, dy: y, rect(width: w, height: h, fill: mau, radius: r))
  let net(day, mau, ..diem) = place(top + left, curve(stroke: day + mau, curve.move(diem.pos().first()), ..diem.pos().slice(1).map(d => curve.line(d))))
  let hinh(w, body) = block(width: w, height: cao, body)

  // 1. Câu hỏi
  let h1 = hinh(100%, align(left + horizon, text(size: 46pt, weight: "bold", fill: primary)[? Wh]))
  // 2. 93 cột = 93 cấu hình, 11 hàng = 11 lần lặp; ô cam = 4 lần đo bị bỏ ở bước 3
  let bo = ((1, 7), (2, 5), (35, 8), (33, 1))
  let h2 = hinh(100%, for c in range(93) { for r in range(1, 12) {
    let cam = (c, r) in bo
    o(c * 2.5pt - if cam { 0.6pt } else { 0pt }, (r - 1) * 7.6pt, if cam { 3pt } else { 1.7pt }, 6pt, if cam { c-ref } else { nhat })
  } })
  // 3. Phân phối trước và sau khi lấy log (12 khoảng, 1.019 lần đo)
  let phan-phoi(x, cot, mau) = for (k, n) in cot.enumerate() { let h = calc.max(n / calc.max(..cot) * 76pt, 0.8pt); o(x + k * 7.6pt, 82pt - h, 6.6pt, h, mau) }
  let h3 = hinh(100%, {
    phan-phoi(0pt, (726, 73, 88, 22, 44, 38, 6, 0, 0, 0, 0, 22), nhat)
    phan-phoi(136pt, (65, 44, 120, 98, 88, 51, 99, 171, 58, 104, 99, 22), primary)
    place(top + left, dx: 101pt, dy: 34pt, text(size: 14pt, fill: muted)[log])
    net(1.2pt, muted, (100pt, 56pt), (122pt, 56pt)); place(top + left, polygon(fill: muted, (121pt, 52.5pt), (128pt, 56pt), (121pt, 59.5pt)))
  })
  // 4. Biểu đồ hộp 5 tác vụ, thang log: min, Q1, trung vị, Q3, max của log10(Wh)
  let hop = ((-3.40, -2.74, -2.44, -2.03, -1.38), (-3.35, -2.91, -2.52, -2.09, -1.77), (-4.55, -4.20, -3.95, -3.71, -3.54), (-4.54, -4.21, -3.95, -3.70, -3.55), (-4.51, -4.01, -3.95, -3.45, -3.32))
  let h4 = hinh(100%, for (k, b) in hop.enumerate() {
    let (a, q1, m, q3, z) = b.map(v => (v + 4.6) * 71pt)
    let y = k * 17pt
    net(1pt, muted, (a, y + 6pt), (z, y + 6pt))
    o(q1, y, q3 - q1, 12pt, if k < 2 { primary } else { nhat })
    net(1.6pt, white, (m, y), (m, y + 12pt))
  })
  // 5. Đo được (ngang) và dự đoán (dọc) của 93 cấu hình, log10(Wh), đa thức bậc 2, cách chia B
  let khong-sinh = ((-3.32, -3.21), (-3.45, -3.53), (-3.45, -3.60), (-4.01, -4.22), (-4.34, -4.42), (-4.51, -4.39), (-3.73, -3.63), (-3.95, -3.91), (-4.00, -3.96), (-3.72, -3.86), (-3.55, -3.48), (-4.19, -4.13), (-3.64, -3.70), (-4.24, -4.21), (-3.67, -3.70), (-4.02, -4.07), (-3.84, -3.71), (-4.49, -4.38), (-3.93, -3.99), (-4.54, -4.49), (-3.97, -4.03), (-4.02, -4.09), (-3.84, -3.71), (-4.49, -4.38), (-3.94, -3.99), (-4.55, -4.49), (-3.97, -4.02), (-3.73, -3.85), (-3.54, -3.48), (-4.19, -4.12), (-3.63, -3.70), (-4.24, -4.21), (-3.67, -3.70))
  let sinh = ((-2.46, -2.41), (-2.07, -2.03), (-1.77, -1.74), (-2.45, -2.43), (-2.07, -2.07), (-1.77, -1.80), (-3.26, -3.26), (-2.90, -2.90), (-2.62, -2.65), (-3.06, -3.15), (-2.80, -2.81), (-2.55, -2.57), (-2.49, -2.50), (-2.10, -2.10), (-1.81, -1.76), (-2.48, -2.50), (-2.10, -2.12), (-1.81, -1.81), (-3.35, -3.35), (-2.96, -2.98), (-2.67, -2.69), (-3.32, -3.20), (-2.94, -2.85), (-2.66, -2.59), (-2.66, -2.54), (-2.25, -2.14), (-1.92, -1.79), (-2.62, -2.56), (-2.20, -2.18), (-1.89, -1.86), (-3.40, -3.41), (-3.00, -3.03), (-2.71, -2.72), (-3.33, -3.28), (-2.98, -2.92), (-2.69, -2.64), (-2.44, -2.43), (-2.04, -2.03), (-1.73, -1.69), (-2.39, -2.44), (-1.98, -2.06), (-1.67, -1.75), (-3.19, -3.26), (-2.79, -2.89), (-2.50, -2.59), (-3.10, -3.13), (-2.76, -2.77), (-2.48, -2.49), (-2.08, -2.10), (-1.68, -1.71), (-1.38, -1.39), (-2.08, -2.07), (-1.68, -1.69), (-1.38, -1.40), (-2.91, -2.79), (-2.54, -2.42), (-2.24, -2.13), (-2.73, -2.63), (-2.44, -2.27), (-2.17, -2.00))
  let vt(x, y) = ((x + 4.6) * 71pt, 80pt - (y + 4.6) * 24pt)
  let h5 = hinh(100%, {
    net(1.2pt, muted, vt(-4.6, -4.6), vt(-1.33, -1.33))
    for (nhom, mau) in ((khong-sinh, nhat), (sinh, primary)) { for (x, y) in nhom {
      let (a, b) = vt(x, y)
      place(top + left, dx: a - 3pt, dy: b - 3pt, circle(radius: 3pt, fill: mau, stroke: 0.5pt + white))
    } }
  })
  // 6. Ảnh dashboard
  let h6 = hinh(100%, box(stroke: 0.6pt + rgb("#CBD5E1"), image("../assets/bc_05_dashboard.png", height: cao)))

  let buoc(n, ten, mo-ta, h) = {
    h
    v(10pt, weak: true)
    block(below: 9pt, text(size: 18pt, weight: "bold", fill: primary)[#n. #ten])
    text(size: 15pt, mo-ta)
  }
  let mui-ten = block(height: cao, align(center + horizon, text(size: 20pt, fill: muted)[→]))
  grid(columns: (1fr, 34pt, 1fr, 34pt, 1fr), row-gutter: 30pt, align: top + left,
    buoc(1, [Bài toán], [Một truy vấn tốn bao nhiêu Wh, yếu tố nào quyết định], h1), mui-ten,
    buoc(2, [Thu thập], [Đo 93 cấu hình trên Colab T4, mỗi cấu hình 11 lần], h2), mui-ten,
    buoc(3, [Xử lý], [Bỏ 4 lần đo lệch (ô cam), lấy log, mã hoá tác vụ], h3),
    buoc(4, [EDA], [So sánh từng cặp, kiểm định trên 93 cấu hình], h4), mui-ten,
    buoc(5, [Dự đoán], [Hồi quy bậc 1 đến 4, kiểm tra bằng ba cách chia dữ liệu], h5), mui-ten,
    buoc(6, [Ứng dụng], [Dashboard Power BI, mô phỏng chi phí và đề xuất], h6),
  )
})

#slide-content(bt("Tiền xử lý", "Làm sạch, lấy log và chọn đặc trưng"), [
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

#slide-content(bt("EDA", "Điện năng theo tác vụ"), [
  #align(center, image("../assets/bc_02_wh_theo_task.png", height: 244pt, alt: "Biểu đồ hộp điện năng mỗi truy vấn của 5 tác vụ, thang log"))
  #v(4pt)
  #callout[Sinh nội dung tốn điện gấp *27–32 lần* ba tác vụ còn lại (trung vị). \ Riêng loại tác vụ giải thích khoảng *72%* biến thiên (ANOVA trên 93 cấu hình, F~=~55,5). \ Bên trong mỗi nhóm không thấy khác biệt có ý nghĩa thống kê.]
])

#slide-content(bt("EDA", "Ảnh hưởng của batch, độ dài output và input"), [
  #align(center, image("../assets/bc_03_yeu_to.png", height: 272pt, alt: "Ba biểu đồ đường: tác dụng của batch size, độ dài output và độ dài input"))
  #v(2pt)
  #align(center)[Batch và input tác động *khác nhau tuỳ tác vụ*, nên mô hình cần tích chéo giữa hai yếu tố. \ #text(size: 13pt, fill: muted)[TC: text classification; QA: question answering]]
])

#slide-content(bt("Dự đoán", "Chia tập huấn luyện và kiểm tra"), [
  #let cach(ten, mo-ta, mau) = align(center)[
    #text(weight: "bold", fill: primary)[#ten]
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
  
])

#slide-content(bt("Dự đoán", "So sánh các mô hình hồi quy"), [
  #let d(..x) = x.pos().map(c => text(weight: "bold", fill: primary)[#c])
  #data-table(columns: (2.2fr, 1fr, 1fr, 1fr, 1fr, 1.15fr, 1.15fr), size: 16pt,
    [*Mô hình*], [*Số biến*], [*R² A*], [*R² B*], [*R² C*], [*Sai số B*], [*Sai số C*],
    [Tuyến tính bội (cơ sở)], [9], [0,913], [0,836], [0,795], [84,3%], [95,9%],
    ..d([Đa thức bậc 2], [54], [0,992], [0,988], [0,933], [15,6%], [51,3%]),
    [Đa thức bậc 3], [219], [0,996], [0,988], [0,927], [12,9%], [50,3%],
    [Đa thức bậc 4], [714], [0,993], [0,980], [0,889], [16,9%], [82,3%],
    [Random forest], [9], [0,993], [0,912], [0,909], [44,7%], [61,4%],
  )

  #v(4pt)
  - Bậc 3 sai ít hơn một chút ở cách B, nhưng 219 biến chỉ có hạng 59 và phép giải thất bại 2 lần
  - Random forest ngang bậc 2 ở cách A, kém hẳn khi gặp mô hình AI mới
])

#slide-content(bt("Dự đoán", "Đánh giá sai số"), [
  #align(center, image("../assets/bc_04_mo_hinh.png", height: 262pt, alt: "Trái: sai số trung vị của ba mô hình theo ba cách chia. Phải: dự đoán so với đo được"))
  #v(2pt)
  - Cách B: 90% dự đoán sai dưới 39,5%; summarization 8,4%, phân loại ảnh 26,4%
  - Chỉ dùng trong vùng đã đo: 5 tác vụ, 12–355 triệu tham số, GPU T4
])

#slide-content(bt("Dashboard", "Tổng quan và mô phỏng chi phí"), [
  #two-col(widths: (1.75fr, 1fr), valign: horizon, [
    #box(stroke: 0.6pt + rgb("#CBD5E1"), image("../assets/bc_05_dashboard.png", width: 100%, alt: "Trang tổng quan của dashboard Power BI"))
  ], [
    - *Mục tiêu:* giảm ít nhất 80% điện của nhóm sinh nội dung
    - *Ba kết quả then chốt:* điện giảm 6,14 lần nhờ batch, 4,75 lần nhờ rút output; dự đoán sai 15,6%
    - *Mô phỏng:* chọn tác vụ, số tham số, batch, độ dài, số truy vấn; xem ngay Wh, VND, CO#sub[2]
    #v(8pt)
  
  ])
])
