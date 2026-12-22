#import "common.typ": *

// Thanh ngang tỉ lệ với số lần chạy, số ghi ngay cạnh thanh.
#let thanh(n, max: 660, dai: 112pt) = grid(columns: 2, column-gutter: 7pt, align: horizon,
  rect(width: dai * n / max, height: 17pt, fill: primary, radius: (right: 2pt)), [#n])

#slide-content(bt("Dữ liệu", "Cách thu thập"), {
  let nhom(ten, tac-vu) = [*#ten* \ #v(-6pt) #text(size: 12.5pt, fill: muted)[#tac-vu]]
  let dau(body) = text(size: 14pt, fill: muted, body)
  let ke = 0.6pt + rgb("#CBD5E1")
  set text(size: 16pt)
  table(columns: (1fr, 58pt, 84pt, 88pt, 91pt, 72pt, 160pt), align: (x, y) => (if x in (1, 5) { right } else { left }) + horizon,
    inset: (x, y) => (left: if x in (2, 6) { 16pt } else if x in (0, 1, 5) { 0pt } else { 5pt }, right: if x in (1, 5) { 3pt } else { 0pt }, y: 12pt), fill: none,
    stroke: (x, y) => if y == 4 { (top: 1.2pt + primary) } else if y > 0 { (top: ke) },
    dau[Nhóm tác vụ], dau[Mô hình], dau[Batch size], dau[Token input], dau[Token output], dau[Cấu hình], dau[Số lần chạy],
    nhom[Sinh nội dung][text generation, summarization], [5], [1, 8], [32, 128], [20, 50, 100], [60], thanh(660),
    nhom[Phân loại văn bản, hỏi đáp][text classification, question answering], [4], [1, 8, 32], [32, 128], [–], [24], thanh(264),
    nhom[Phân loại ảnh][image classification], [3], [1, 8, 32], [–], [–], [9], thanh(99),
    [*Cộng*], [*12*], [], [], [], [*93*], [*1.023* #text(size: 13pt, fill: muted)[\= 93 × 11 lần]],
  )
  v(6pt)
  [
    - Đo bằng *CodeCarbon*, đối chiếu bằng bộ đếm *NVML* của card: tương quan 0,9997
    - Chạy nháp một batch trước mỗi lần đo; xáo thứ tự cấu hình để tránh lệch do máy nóng dần
  ]
})

#slide-content(bt("Dữ liệu", "Mô tả cột và kiểm tra chất lượng"), [
  #two-col(widths: (1.25fr, 1fr), [
    #data-table(columns: (0.9fr, 2fr), size: 14.5pt,
      [*Nhóm cột*], [*Tên cột*],
      [Điều kiện đo (8)], [task, model, params_million, batch_size, input_len, output_len, n_queries, run_id],
      [Tự đo (6)], [seconds, *kwh*, gpu_kwh, cpu_kwh, ram_kwh, gpu_kwh_nvml],
      [Máy ghi (2)], [timestamp, device],
      [Từ bài báo (1)], [luccioni_kwh_per_1000q],
    )
  ], [
    - Ô trống chỉ có ở input_len (99) và output_len (363): *không áp dụng*, không phải mất dữ liệu
    - Không có dòng trùng, đủ 11 lần lặp ở cả 93 cấu hình
    - Các lần lặp lệch nhau trung vị 1,52%
  ])
  #v(8pt)
  #callout[1.023 dòng = *93 cấu hình đo lặp lại*, không phải 1.023 mẫu độc lập. Kiểm định dùng 93 cấu hình.]
])
