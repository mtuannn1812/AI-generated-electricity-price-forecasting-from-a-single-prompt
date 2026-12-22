#import "common.typ": *

// Cột trái: tiền điện cho 1 triệu truy vấn (nghìn đồng), trung vị nhóm sinh nội dung.
// Mỗi dòng: (số token output, chạy từng truy vấn, gom 8 truy vấn).
#let tien-dien = (("20", 7.6, 1.3), ("50", 18.5, 3.1), ("100", 36.8, 5.7))

#slide-content(bt("Kết quả", "Tóm tắt và đề xuất"), {
  let nhat = rgb("#A9BBD1")
  let so(x) = str(x).replace(".", ",")
  let cot(x, mau, dam: "regular") = stack(dir: ttb, spacing: 5pt,
    align(center, text(size: 15pt, weight: dam)[#so(x)]), rect(width: 50pt, height: x * 5.2pt, fill: mau, radius: (top: 2pt)))
  let y-chinh(body) = text(size: 18pt, weight: "bold", fill: primary, body)

  grid(columns: (420pt, 1fr), column-gutter: 40pt,
    block(width: 100%, height: 256pt, {
      place(top + left)[
        *Tiền điện cho 1 triệu truy vấn* \ #v(-5pt)
        #text(size: 14pt, fill: muted)[nghìn đồng, trung vị nhóm sinh nội dung] \ #v(4pt)
        #chu-giai(nhat)[chạy từng truy vấn (batch 1)] \ #v(-4pt)
        #chu-giai(primary)[gom 8 truy vấn (batch 8)]
      ]
      place(bottom + left, grid(columns: (1fr,) * 3, align: center + bottom,
        ..tien-dien.map(((_, a, b)) => stack(dir: ltr, spacing: 3pt, cot(a, nhat), cot(b, primary, dam: "bold"))),
        grid.hline(stroke: 0.8pt + muted),
        ..tien-dien.map(((t, _, _)) => pad(top: 8pt, text(size: 15pt)[output #t token])),
      ))
    }),
    align(horizon)[
      #y-chinh[Gom 8 truy vấn một lượt] \
      Điện giảm 6,14 lần. Với text generation là bớt 5,3 kg CO#sub[2] mỗi triệu truy vấn.
      #v(18pt)
      #y-chinh[Giới hạn độ dài câu trả lời] \
      Output từ 20 lên 100 token thì điện tăng 4,75 lần.
    ],
  )
  v(10pt)
  [#y-chinh[Đo trước một cấu hình] khi gặp mô hình AI mới. Sai số dự đoán giảm từ 51,3% còn 15,6%.]
  v(12pt)
}, source: [Giá điện 2.159,9 VND/kWh (EVN, 11/2026); 659,2 gCO#sub[2]/kWh (lưới điện Việt Nam 2023).])

#slide-content(bt("Kết quả", "Hạn chế và hướng tiếp theo"), [
  #two-col([
    #tile([Hạn chế])[
      - 12 mô hình nhỏ, một loại GPU, một phiên đo khoảng 3 giờ
      - Điện CPU và RAM là *ước lượng* của CodeCarbon
      - Input là văn bản mẫu và ảnh ngẫu nhiên
      - Nhóm sinh nội dung chưa đo ở batch 32
      - Không ngoại suy được sang mô hình ngôn ngữ lớn
    ]
  ], [
    #tile([Hướng tiếp theo])[
      - Đo thêm GPU khác và mô hình lớn hơn
      - Ghi cả độ trễ để cân giữa tiết kiệm điện và thời gian chờ
      - Đo batch 16, 32 cho nhóm sinh nội dung
      - Đo trực tiếp điện CPU và RAM
    ]
  ])
])

#slide-content([Q&A], [
  #align(center)[
    #text(size: 32pt, weight: "bold", fill: primary)[Cảm ơn thầy và các bạn đã lắng nghe]
    #v(16pt)
  ]
])
