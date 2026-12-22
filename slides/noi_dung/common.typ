#import "../lib.typ": *

#let sections = ("Giới thiệu", "Mô tả bộ dữ liệu", "Phân tích và dự đoán", "Kết quả")

// Tiêu đề có tên khối phía trước để người xem biết đang ở khối nào.
#let bt(block, title) = [#text(fill: muted, weight: "regular")[#block ▸] #title]

// Lưới minh hoạ cách chia: mỗi hàng một mô hình AI, mỗi cột một cấu hình
#let c-train = rgb("#C5D0DE")
#let c-test = primary
#let c-ref = rgb("#F18F01")
#let luoi(mau, rows: 5, cols: 7, w: 24pt, h: 17pt) = grid(
  columns: cols, gutter: 3pt,
  ..range(rows * cols).map(k => box(width: w, height: h, radius: 2pt, fill: mau(calc.quo(k, cols), calc.rem(k, cols)))),
)
#let chu-giai(mau, chu) = box(baseline: 1pt, box(width: 12pt, height: 12pt, radius: 2pt, fill: mau)) + h(5pt) + text(size: 14pt)[#chu]
