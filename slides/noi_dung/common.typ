#import "../lib.typ": *

#let sections = ("Giới thiệu", "Mô tả bộ dữ liệu", "Phân tích và dự đoán", "Kết quả")

// Tiêu đề có tên khối phía trước để người xem biết đang ở khối nào.
#let bt(block, title) = [#text(fill: muted, weight: "regular")[#block ▸] #title]

// Chỗ nhóm cần xác nhận trước khi nộp. Xoá hết các chỗ gọi hàm này khi đã xong.
#let can-xac-nhan(body) = highlight(fill: rgb("#ffe45c"), body)

// Số lớn kèm chú thích
#let so-lon(so, chu, size: 30pt) = block(width: 100%, fill: light-gray, radius: 5pt, inset: (x: 8pt, y: 11pt), align(center)[
  #text(size: size, weight: "bold", fill: dark-red)[#so] \ #v(-4pt) #text(size: 14pt, fill: muted)[#chu]
])

// Lưới minh hoạ cách chia: mỗi hàng một mô hình AI, mỗi cột một cấu hình
#let c-train = rgb("#c3ccd5")
#let c-test = dark-red
#let c-ref = rgb("#f2a600")
#let luoi(mau, rows: 5, cols: 7, w: 24pt, h: 17pt) = grid(
  columns: cols, gutter: 3pt,
  ..range(rows * cols).map(k => box(width: w, height: h, radius: 2pt, fill: mau(calc.quo(k, cols), calc.rem(k, cols)))),
)
#let chu-giai(mau, chu) = box(baseline: 1pt, box(width: 12pt, height: 12pt, radius: 2pt, fill: mau)) + h(5pt) + text(size: 14pt)[#chu]
