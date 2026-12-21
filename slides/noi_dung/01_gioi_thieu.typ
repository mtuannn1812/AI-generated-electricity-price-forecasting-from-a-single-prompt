#import "common.typ": *

#slide-outline(sections: sections, current-section: 1)

#slide-content(bt("Giới thiệu", "Một truy vấn AI tốn bao nhiêu điện?"), [
  #two-col(widths: (1.1fr, 1fr), [
    #tile([Bài toán])[
      - Một truy vấn tốn bao nhiêu Wh?
      - Yếu tố nào quyết định?
      - Có dự đoán được trước khi chạy không?
    ]
    #v(6pt)
    #tile([Cách làm])[
      - Tự đo 12 mô hình, 5 tác vụ trên Tesla T4
      - Làm sạch và khám phá bằng Python
      - Dự đoán bằng hồi quy đa thức
      - Dashboard Power BI có mô phỏng chi phí
    ]
  ], [
    #callout(title: [Cam kết minh bạch])[
      - Dữ liệu do nhóm *tự đo* trên Google Colab ngày 10/11/2026
      - Bài báo Luccioni (2024): chỉ lấy cách đo, tên tác vụ và mốc so sánh
      - Có dùng công cụ AI tạo sinh hỗ trợ code, dashboard, báo cáo và slide
      - #can-xac-nhan[Chưa dùng làm đồ án ở môn khác (nhóm xác nhận)]
    ]
  ])
])
