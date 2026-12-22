#import "common.typ": *

#slide-outline(sections: sections, current-section: 1)

// Sơ đồ bài toán: đường liền là chạy rồi đo, đường cam đứt là dự đoán trước khi chạy.
// dat(x, y) đặt chữ theo toạ độ tính từ góc trên bên trái của phần thân slide.
#slide-content(bt("Giới thiệu", "Bài toán và cách làm"), {
  let xam = 1.2pt + rgb("#A9B8CB")
  let dat(x, y, w: auto, body) = place(top + left, dx: x, dy: y, block(width: w, body))
  let hoi(body) = text(size: 18pt, weight: "bold", fill: primary, body)
  let phu(body) = text(size: 15pt, fill: muted, body)
  let yeu-to = ([Tác vụ], [Số tham số], [Batch size], [Độ dài input], [Độ dài output])

  block(width: 100%, height: 336pt, {
    // Trái: các yếu tố đầu vào
    dat(0pt, 0pt, hoi[Yếu tố nào quyết định?])
    dat(0pt, 25pt, phu[so sánh từng yếu tố])
    for (i, t) in yeu-to.enumerate() {
      let y = 78pt + i * 29pt
      dat(0pt, y - 8pt, t)
      place(top + left, curve(stroke: xam, curve.move((112pt, y)), curve.cubic((190pt, y), (190pt, 136pt), (268pt, 136pt))))
    }
    // Giữa: chạy mô hình và đo
    dat(268pt, 92pt, block(width: 190pt, height: 88pt, fill: primary, radius: 8pt, align(center + horizon, text(fill: white)[
      #text(size: 20pt, weight: "bold")[12 mô hình AI] \ #v(-3pt) #text(size: 15pt)[5 tác vụ, trên Tesla T4]
    ])))
    // Phải: điện đo được
    place(top + left, line(start: (458pt, 136pt), end: (566pt, 136pt), stroke: 2pt + primary))
    place(top + left, polygon(fill: primary, (564pt, 129pt), (578pt, 136pt), (564pt, 143pt)))
    dat(458pt, 111pt, w: 108pt, align(center, phu[chạy và đo]))
    dat(592pt, 0pt, hoi[Tốn bao nhiêu điện?])
    dat(592pt, 25pt, phu[đo bằng CodeCarbon])
    dat(592pt, 96pt, text(size: 58pt, weight: "bold", fill: primary)[Wh])
    dat(592pt, 153pt, [mỗi truy vấn])
    // Dưới: đường dự đoán
    place(top + left, curve(stroke: (paint: c-ref, thickness: 2.2pt, dash: (7pt, 4pt)),
      curve.move((50pt, 214pt)), curve.cubic((50pt, 272pt), (70pt, 282pt), (130pt, 282pt)),
      curve.line((550pt, 282pt)), curve.cubic((612pt, 282pt), (634pt, 272pt), (634pt, 200pt))))
    place(top + left, polygon(fill: c-ref, (627pt, 201pt), (634pt, 186pt), (641pt, 201pt)))
    dat(130pt, 250pt, w: 420pt, align(center, hoi[Có dự đoán được trước khi chạy không?]))
    dat(130pt, 294pt, w: 420pt, align(center, phu[hồi quy đa thức, kiểm tra trên mô hình AI mới]))
  })
})
