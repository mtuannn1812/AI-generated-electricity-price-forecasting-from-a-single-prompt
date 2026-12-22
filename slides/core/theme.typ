// Bảng màu xanh thẫm, trùng với dashboard Power BI.
#let primary = rgb("#1F3A5F")   // màu chính: tiêu đề, chân trang, số nổi bật
#let light-gray = rgb("#EEF2F7")
#let ink = rgb("#1E293B")
#let muted = rgb("#52627A")
#let blue = rgb("#2a78d6")
#let aqua = rgb("#1baf7a")
// Tên môn và học kỳ in ở chân trang; slide-cover() cập nhật khi biên dịch.
#let paper-info = state("ds111-paper-info", (
  course: "DS111",
  term: "2026",
))
