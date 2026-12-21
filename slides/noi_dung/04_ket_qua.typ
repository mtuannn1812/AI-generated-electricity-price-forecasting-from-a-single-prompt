#import "common.typ": *

#slide-content(bt("Kết quả", "Ba phát hiện và ba việc nên làm"), [
  #let the(so, phat-hien, viec) = block(width: 100%, height: 205pt, fill: light-gray, radius: 5pt, inset: 13pt)[
    #text(size: 31pt, weight: "bold", fill: dark-red)[#so]
    #v(-4pt)
    #phat-hien
    #v(1fr)
    #line(length: 100%, stroke: 0.6pt + rgb("#cfd6dc"))
    #text(weight: "bold")[#viec]
  ]
  #grid(columns: (1fr,) * 3, gutter: 14pt,
    the([6,14 lần], [Batch 1 → 8 giảm điện ở nhóm sinh nội dung (84%)], [Gom 8 truy vấn thành một batch]),
    the([4,75 lần], [Output 20 → 100 token làm điện tăng gần tỉ lệ thuận], [Giới hạn độ dài câu trả lời]),
    the([15,6%], [Sai số dự đoán cho mô hình AI mới khi đã đo một cấu hình], [Đo một cấu hình trước khi triển khai]),
  )
  #v(10pt)
  #callout[Một triệu truy vấn tốn khoảng *242 VND* (không sinh) so với *6.596–7.780 VND* (sinh nội dung). Với text generation, batch 8 tiết kiệm 17.397 VND và 5,3 kg CO#sub[2] mỗi triệu truy vấn (trung vị).]
], source: [Giá điện 2.159,9 VND/kWh (EVN, 11/2026); 659,2 gCO#sub[2]/kWh (lưới điện Việt Nam 2023).])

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
    #text(size: 32pt, weight: "bold", fill: dark-red)[Cảm ơn thầy và các bạn đã lắng nghe]
    #v(16pt)
    #text(size: 15pt, fill: muted)[Code, dữ liệu, dashboard và báo cáo: \ github.com/mtuannn1812/AI-generated-electricity-price-forecasting-from-a-single-prompt]
  ]
])
