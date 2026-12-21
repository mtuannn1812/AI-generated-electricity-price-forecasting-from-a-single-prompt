#import "common.typ": *

#slide-content(bt("Dữ liệu", "Nhóm tự đo 1.023 lần chạy trên Tesla T4"), [
  #grid(columns: (1fr,) * 4, gutter: 12pt,
    so-lon[12][mô hình AI], so-lon[5][tác vụ], so-lon[93][cấu hình], so-lon[11][lần lặp mỗi cấu hình])
  #v(8pt)
  #data-table(columns: (2.5fr, 1fr, 1fr, 1.2fr, 1fr), size: 15pt,
    [*Nhóm tác vụ*], [*Batch size*], [*Token input*], [*Token output*], [*Cấu hình*],
    [Sinh nội dung (5 mô hình)], [1, 8], [32, 128], [20, 50, 100], [60],
    [Phân loại văn bản, hỏi đáp (4 mô hình)], [1, 8, 32], [32, 128], [–], [24],
    [Phân loại ảnh (3 mô hình)], [1, 8, 32], [–], [–], [9],
  )
  #v(6pt)
  - Đo bằng *CodeCarbon*, đối chiếu bằng bộ đếm *NVML* của card: tương quan 0,9997
  - Chạy nháp một batch trước mỗi lần đo; xáo thứ tự cấu hình để tránh lệch do máy nóng dần
])

#slide-content(bt("Dữ liệu", "17 cột, sạch, nhưng các lần lặp không độc lập"), [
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
