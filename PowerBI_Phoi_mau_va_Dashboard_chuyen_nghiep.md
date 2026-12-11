# Hướng dẫn phối màu & xây dựng Dashboard chuyên nghiệp trên Power BI

> Cập nhật: 12/2026 · Áp dụng cho Power BI Desktop và Power BI Service

---

## 0. Prompt đã được viết lại

> **Vai trò:** Bạn là chuyên gia thiết kế báo cáo Power BI và trực quan hoá dữ liệu.
>
> **Nhiệm vụ:** Soạn một tài liệu hướng dẫn bằng tiếng Việt, định dạng Markdown, gồm hai phần chính:
> 1. **Phối màu trong Power BI:** nguyên tắc chọn màu, các loại bảng màu (phân loại, tuần tự, phân kỳ), màu ngữ nghĩa (tốt/xấu), khả năng tiếp cận (độ tương phản, mù màu), kèm bảng màu mẫu có mã HEX và file theme JSON dùng được ngay.
> 2. **Quy trình xây dashboard chuyên nghiệp:** từ xác định mục tiêu, mô hình dữ liệu, DAX, bố cục, chọn biểu đồ, tương tác, hiệu năng đến xuất bản.
>
> **Yêu cầu:** Có ví dụ cụ thể (mã HEX, JSON, DAX, sơ đồ bố cục), bảng chọn biểu đồ theo mục đích, danh sách lỗi thường gặp và checklist trước khi xuất bản. Văn phong ngắn gọn, thực hành được ngay.

---

## Mục lục

1. [Nguyên tắc phối màu cốt lõi](#1-nguyên-tắc-phối-màu-cốt-lõi)
2. [Ba loại bảng màu và khi nào dùng](#2-ba-loại-bảng-màu-và-khi-nào-dùng)
3. [Màu ngữ nghĩa & khả năng tiếp cận](#3-màu-ngữ-nghĩa--khả-năng-tiếp-cận)
4. [Bảng màu mẫu (mã HEX)](#4-bảng-màu-mẫu-mã-hex)
5. [Theme JSON dùng ngay](#5-theme-json-dùng-ngay)
6. [Tô màu động bằng DAX](#6-tô-màu-động-bằng-dax)
7. [Quy trình 8 bước xây dashboard](#7-quy-trình-8-bước-xây-dashboard)
8. [Bố cục & typography](#8-bố-cục--typography)
9. [Chọn biểu đồ theo mục đích](#9-chọn-biểu-đồ-theo-mục-đích)
10. [Tương tác & trải nghiệm người dùng](#10-tương-tác--trải-nghiệm-người-dùng)
11. [Hiệu năng](#11-hiệu-năng)
12. [Lỗi thường gặp](#12-lỗi-thường-gặp)
13. [Checklist trước khi xuất bản](#13-checklist-trước-khi-xuất-bản)
14. [Tài liệu tham khảo](#14-tài-liệu-tham-khảo)

---

## 1. Nguyên tắc phối màu cốt lõi

### 1.1. Quy tắc 60 – 30 – 10

| Tỷ lệ | Vai trò | Ví dụ trong dashboard |
|---|---|---|
| **60%** | Màu nền trung tính | Nền trang xám rất nhạt `#F5F7FA`, nền thẻ trắng `#FFFFFF` |
| **30%** | Màu chủ đạo (thương hiệu) | Header, tiêu đề, cột/đường chính `#1F3A5F` |
| **10%** | Màu nhấn | Điểm cần chú ý, giá trị cao nhất, cảnh báo `#F18F01` |

### 1.2. "Xám trước, màu sau"

- Mặc định tô **xám** cho mọi dữ liệu, chỉ dùng **màu** cho thứ người xem cần chú ý.
- Màu là công cụ để **dẫn mắt**, không phải để trang trí. Nếu mọi thứ đều nổi bật thì không gì nổi bật cả.

### 1.3. Giới hạn số màu

- Biểu đồ phân loại: **tối đa 6–8 màu**. Nhiều hơn → gộp nhóm nhỏ thành "Khác" hoặc dùng small multiples.
- Toàn dashboard: 1 màu chủ đạo + 1–2 màu nhấn + bộ màu ngữ nghĩa (tốt/xấu/trung tính).

### 1.4. Nhất quán tuyệt đối

- **Một danh mục = một màu** trên mọi trang. Nếu "Miền Bắc" là xanh dương ở trang 1 thì phải là xanh dương ở trang 5.
- Không dùng màu ngữ nghĩa (đỏ/xanh lá) cho dữ liệu phân loại thông thường — người xem sẽ hiểu nhầm là "xấu/tốt".

### 1.5. Độ bão hoà

- Nền và phần tử phụ: màu **nhạt, ít bão hoà**.
- Dữ liệu chính: màu **đậm vừa phải**.
- Tránh màu neon, gradient sặc sỡ, nền ảnh rối mắt.

---

## 2. Ba loại bảng màu và khi nào dùng

| Loại | Đặc điểm | Dùng cho | Ví dụ |
|---|---|---|---|
| **Phân loại** (Categorical) | Các màu khác hẳn sắc độ (hue) | Danh mục không có thứ tự: vùng, sản phẩm, kênh | Bar chart theo sản phẩm |
| **Tuần tự** (Sequential) | Một sắc độ, nhạt → đậm | Giá trị tăng dần: doanh thu, số lượng | Heatmap, bản đồ tô màu |
| **Phân kỳ** (Diverging) | Hai màu đối lập, giữa trung tính | Dữ liệu có điểm giữa: % so với mục tiêu, tăng/giảm | Ma trận % YoY |

**Tuần tự (Blues):**
`#DEEBF7` → `#9ECAE1` → `#4292C6` → `#2171B5` → `#08519C`

**Phân kỳ (Đỏ – Trắng – Xanh):**
`#D7191C` → `#FDAE61` → `#F7F7F7` → `#ABD9E9` → `#2C7BB6`

> 💡 Trong Power BI: **Format → Cell elements / Colors → fx → Gradient**, chọn *Minimum / Center / Maximum* để tạo thang tuần tự hoặc phân kỳ.

---

## 3. Màu ngữ nghĩa & khả năng tiếp cận

### 3.1. Màu ngữ nghĩa

| Ý nghĩa | Màu | HEX |
|---|---|---|
| Tốt / Đạt / Tăng | Xanh lá đậm | `#2E7D32` |
| Trung tính / Cảnh báo | Vàng hổ phách | `#F9A825` |
| Xấu / Không đạt / Giảm | Đỏ đậm | `#C62828` |
| Không có dữ liệu | Xám | `#94A3B8` |

⚠️ Khoảng 8% nam giới bị mù màu đỏ–xanh lá. **Không bao giờ chỉ dùng màu để truyền tải ý nghĩa** — luôn kèm ký hiệu ▲ ▼, dấu +/−, hoặc nhãn chữ.

### 3.2. Độ tương phản (chuẩn WCAG 2.x)

| Thành phần | Tỷ lệ tối thiểu |
|---|---|
| Chữ thường | **4.5 : 1** |
| Chữ lớn (≥ 18pt hoặc ≥ 14pt đậm) | **3 : 1** |
| Thành phần đồ hoạ (cột, đường, biểu tượng) | **3 : 1** |

- Công cụ kiểm tra: WebAIM Contrast Checker, Colour Contrast Analyser (CCA).
- Mẹo nhanh: chụp màn hình dashboard, chuyển sang **thang xám** — nếu vẫn đọc hiểu được thì đạt.
- Thứ tự màu trong theme quan trọng: các màu dễ nhầm lẫn **không nên đứng cạnh nhau** trong `dataColors`, vì Power BI gán màu theo thứ tự.

### 3.3. Tính năng accessibility có sẵn

- Theme có sẵn: **View → Themes → Accessible…** (Accessible City Park, Accessible Tidal, …) và **High contrast**.
- Đặt **Alt text** cho mọi visual (Format → General → Alt text).
- Thiết lập **Tab order** (View → Selection pane → Tab order) cho người dùng bàn phím/trình đọc màn hình.

---

## 4. Bảng màu mẫu (mã HEX)

### 🎨 A. Corporate Navy — doanh nghiệp, tài chính (nền sáng)

| Vai trò | HEX |
|---|---|
| Nền trang | `#F5F7FA` |
| Nền thẻ/visual | `#FFFFFF` |
| Chữ chính | `#1E293B` |
| Chữ phụ | `#64748B` |
| Đường viền/lưới | `#E2E8F0` |
| Chủ đạo | `#1F3A5F` |
| Data 2 | `#2E86AB` |
| Nhấn | `#F18F01` |
| Data 4 | `#3BB273` |
| Data 5 | `#8E6C8A` |
| Data 6 | `#94A3B8` |

### 🌙 B. Midnight — dark mode, phòng điều hành, màn hình lớn

| Vai trò | HEX |
|---|---|
| Nền trang | `#0F172A` |
| Nền thẻ | `#1E293B` |
| Chữ chính | `#F1F5F9` |
| Chữ phụ | `#94A3B8` |
| Data | `#38BDF8` `#F59E0B` `#A78BFA` `#34D399` `#F472B6` `#FB923C` |

> Dark mode: tránh đen tuyệt đối `#000000` và trắng tuyệt đối — gây chói. Dùng xanh than đậm + trắng ngà.

### ♿ C. Okabe-Ito — an toàn cho người mù màu

`#0072B2` `#E69F00` `#009E73` `#D55E00` `#CC79A7` `#56B4E9` `#F0E442` `#000000`

> Lưu ý: `#F0E442` (vàng) có độ tương phản thấp trên nền trắng — chỉ dùng cho vùng tô lớn, không dùng cho chữ hay đường mảnh.

### 🌿 D. Fresh Green — y tế, môi trường, bền vững

`#14532D` `#16A34A` `#65A30D` `#0891B2` `#CA8A04` `#64748B` · nền `#F7FAF7`

---

## 5. Theme JSON dùng ngay

Lưu nội dung dưới đây thành file `corporate-navy.json`, rồi vào **View → Themes → Browse for themes** để áp dụng.

```json
{
  "name": "Corporate Navy",
  "dataColors": [
    "#1F3A5F", "#2E86AB", "#F18F01", "#3BB273",
    "#8E6C8A", "#94A3B8", "#C73E1D", "#5C7AEA"
  ],
  "background": "#FFFFFF",
  "foreground": "#1E293B",
  "tableAccent": "#1F3A5F",
  "good": "#2E7D32",
  "neutral": "#F9A825",
  "bad": "#C62828",
  "maximum": "#08519C",
  "center": "#9ECAE1",
  "minimum": "#DEEBF7",
  "null": "#BDBDBD",
  "textClasses": {
    "callout": { "fontSize": 28, "fontFace": "Segoe UI Semibold", "color": "#1E293B" },
    "title":   { "fontSize": 12, "fontFace": "Segoe UI Semibold", "color": "#1E293B" },
    "header":  { "fontSize": 11, "fontFace": "Segoe UI Semibold", "color": "#1E293B" },
    "label":   { "fontSize": 10, "fontFace": "Segoe UI",          "color": "#64748B" }
  },
  "visualStyles": {
    "*": {
      "*": {
        "background": [{ "show": true, "color": { "solid": { "color": "#FFFFFF" } }, "transparency": 0 }],
        "border":     [{ "show": false }],
        "dropShadow": [{ "show": false }]
      }
    },
    "page": {
      "*": {
        "background": [{ "color": { "solid": { "color": "#F5F7FA" } }, "transparency": 0 }]
      }
    }
  }
}
```

**Giải thích các khoá chính:**

| Khoá | Tác dụng |
|---|---|
| `dataColors` | Bảng màu phân loại, gán theo thứ tự cho series/danh mục |
| `good` / `neutral` / `bad` | Màu cho KPI visual, waterfall (tăng/giảm) |
| `minimum` / `center` / `maximum` | Thang màu gradient mặc định |
| `textClasses` | Font & cỡ chữ cho số lớn (callout), tiêu đề, nhãn |
| `visualStyles` | Định dạng mặc định cho visual (`*` = mọi visual) và trang (`page`) |

> 💡 Mẹo: Tuỳ chỉnh trong **View → Themes → Customize current theme**, sau đó **Save current theme** để xuất JSON — nhanh hơn viết tay từ đầu. Microsoft công bố JSON schema chính thức, có thể dùng trong VS Code để có gợi ý và kiểm tra lỗi.
>
> Từ năm 2026, báo cáo mới mặc định dùng base theme **Fluent 2** ("modern visual defaults"); Theme pane cho phép đổi base theme, bảng màu, kiểu chữ và nhập/xuất theme ngay trong Desktop hoặc trên web.

---

## 6. Tô màu động bằng DAX

### 6.1. Measures nền tảng

```DAX
Doanh thu = SUM ( Sales[Amount] )

Doanh thu LY =
CALCULATE ( [Doanh thu], SAMEPERIODLASTYEAR ( 'Date'[Date] ) )

YoY % =
DIVIDE ( [Doanh thu] - [Doanh thu LY], [Doanh thu LY] )
```

### 6.2. Màu tăng/giảm (dùng cho Font color, Background, Data colors → fx → Field value)

```DAX
Màu YoY =
SWITCH (
    TRUE (),
    ISBLANK ( [YoY %] ), "#94A3B8",
    [YoY %] >= 0,        "#2E7D32",
                         "#C62828"
)
```

### 6.3. Nhãn kèm ký hiệu (không phụ thuộc màu — thân thiện người mù màu)

```DAX
Nhãn YoY =
IF (
    ISBLANK ( [YoY %] ), "–",
    IF ( [YoY %] >= 0, "▲ ", "▼ " ) & FORMAT ( ABS ( [YoY %] ), "0.0%" )
)
```

### 6.4. Làm nổi bật cột cao nhất ("xám trước, màu sau")

```DAX
Màu cột nổi bật =
VAR MaxVal =
    MAXX ( ALLSELECTED ( 'Product'[Category] ), [Doanh thu] )
RETURN
    IF ( [Doanh thu] = MaxVal, "#F18F01", "#CBD5E1" )
```

**Cách áp dụng:** Chọn visual → Format → Columns/Bars → Color → **fx** → Format style: *Field value* → chọn measure màu.

---

## 7. Quy trình 8 bước xây dashboard

### Bước 1 — Xác định mục tiêu & người dùng

Trả lời trước khi mở Power BI:

- **Ai** xem? (CEO, quản lý vùng, nhân viên vận hành…)
- Họ cần trả lời **câu hỏi nào**? (VD: "Tháng này có đạt doanh thu mục tiêu không? Vùng nào kéo tụt?")
- Họ sẽ **hành động gì** sau khi xem?
- Xem trên **thiết bị nào**? (màn hình lớn, laptop, điện thoại)

> Nguyên tắc: mỗi trang trả lời **một nhóm câu hỏi**. Đừng nhồi mọi thứ vào một trang.

### Bước 2 — Thiết kế mô hình dữ liệu (Star Schema)

```
            ┌──────────┐
            │ DimDate  │
            └────┬─────┘
┌──────────┐ ┌───┴────────┐ ┌───────────┐
│DimProduct├─┤ FactSales  ├─┤ DimCustomer│
└──────────┘ └───┬────────┘ └───────────┘
            ┌────┴─────┐
            │ DimRegion│
            └──────────┘
```

- Bảng **Fact** (giao dịch, số đo) ở giữa, bảng **Dimension** (mô tả) xung quanh.
- Quan hệ **1 – nhiều**, lọc **một chiều** (single direction) là mặc định.
- Luôn có **bảng Date riêng**, đánh dấu *Mark as date table*.
- Làm sạch dữ liệu trong **Power Query**, không trong DAX. Xoá cột không dùng.

### Bước 3 — Viết measures (DAX)

- Dùng **measure tường minh**, không kéo cột số trực tiếp vào visual.
- Đặt tên rõ ràng, nhất quán; gom vào **bảng _Measures** và display folders.
- Định dạng số ngay trong measure: đơn vị (tr, tỷ), số thập phân, %.

### Bước 4 — Phác thảo wireframe

Vẽ trên giấy/Figma/PowerPoint trước. Xem mẫu bố cục ở [mục 8](#8-bố-cục--typography).

### Bước 5 — Áp dụng theme

Áp theme JSON (mục 5) **trước khi** thêm visual để mọi visual mới thừa hưởng định dạng.

### Bước 6 — Dựng visual theo thứ tự ưu tiên

1. **KPI cards** (tổng quan) — dùng Card visual mới, hỗ trợ nhiều callout, hình ảnh, nhãn tham chiếu.
2. **Xu hướng** theo thời gian.
3. **Phân rã** theo chiều (vùng, sản phẩm).
4. **Chi tiết** (bảng/ma trận) — đặt cuối hoặc ở trang drill-through.

### Bước 7 — Thêm tương tác

Slicer, drill-through, tooltip trang, bookmark… (xem [mục 10](#10-tương-tác--trải-nghiệm-người-dùng)).

### Bước 8 — Kiểm thử, tối ưu, xuất bản

- Kiểm tra số liệu với nguồn gốc (đối chiếu ít nhất 3 con số).
- Chạy **Performance Analyzer**.
- Thiết lập **Row-Level Security (RLS)** nếu cần phân quyền.
- Publish lên workspace → tạo **App** để phân phối, thiết lập **scheduled refresh**.

---

## 8. Bố cục & typography

### 8.1. Kích thước canvas

- Mặc định **16:9 (1280 × 720)** — phù hợp hầu hết màn hình.
- **1920 × 1080** cho màn hình lớn/TV, cần cỡ chữ lớn hơn.
- Bật **View → Gridlines** và **Snap to grid** để căn đều.

### 8.2. Mẫu bố cục chuẩn (luồng đọc chữ Z / F)

```
┌─────────────────────────────────────────────────────────────────┐
│ [Logo]  BÁO CÁO DOANH THU Q4/2026     [Năm ▾] [Vùng ▾] [Kênh ▾] │ ← Header ~60px
├────────────┬────────────┬────────────┬────────────┬─────────────┤
│ Doanh thu  │ Lợi nhuận  │ Đơn hàng   │ Biên LN %  │ KH mới      │ ← KPI cards
│ 12.4 tỷ    │ 2.1 tỷ     │ 8,532      │ 16.9%      │ 1,204       │
│ ▲ 8.2% YoY │ ▲ 3.1%     │ ▼ 1.4%     │ ▼ 0.8 đ    │ ▲ 12%       │
├────────────┴────────────┴──────────┬─┴────────────┴─────────────┤
│                                    │                            │
│  Xu hướng doanh thu theo tháng     │  Doanh thu theo vùng       │ ← Phân tích chính
│  (Line chart: năm nay vs năm trước)│  (Bar chart ngang, sắp xếp)│
│                                    │                            │
├────────────────────────────────────┼────────────────────────────┤
│  Top 10 sản phẩm (Bar + highlight) │  Bảng chi tiết / Ma trận   │ ← Chi tiết
└────────────────────────────────────┴────────────────────────────┘
```

**Nguyên tắc:**

- **Góc trên trái** = thông tin quan trọng nhất (mắt nhìn đầu tiên).
- Đi từ **tổng quan → chi tiết**, từ trên xuống dưới.
- **Khoảng trắng** đều nhau (VD: lề 16–24px, khoảng cách giữa visual 12–16px).
- Căn lề thẳng hàng; kích thước các KPI card bằng nhau.
- Tối đa **6–8 visual/trang**.

### 8.3. Typography

| Thành phần | Cỡ chữ (canvas 1280×720) | Font |
|---|---|---|
| Tiêu đề trang | 18–24 pt | Segoe UI Semibold / Bold |
| Số KPI (callout) | 24–32 pt | Segoe UI Semibold |
| Tiêu đề visual | 11–13 pt | Segoe UI Semibold |
| Nhãn, trục, chú thích | 9–10 pt | Segoe UI |

- Tối đa **2 font** trong cả báo cáo.
- Tiêu đề visual nên là **câu kết luận**, không chỉ là tên: ❌ "Doanh thu theo vùng" → ✅ "Miền Nam dẫn đầu, chiếm 42% doanh thu".
- Hiển thị số rút gọn: `12.4 tỷ` thay vì `12,412,578,920`.

---

## 9. Chọn biểu đồ theo mục đích

| Mục đích | Biểu đồ nên dùng | Tránh |
|---|---|---|
| Hiển thị một con số quan trọng | Card, KPI visual | Gauge (tốn chỗ, khó so sánh) |
| Xu hướng theo thời gian | Line chart, Area chart | Pie, Bar ngang |
| So sánh giữa các danh mục | Bar ngang (nhiều mục / nhãn dài), Column (ít mục) | Pie > 5 lát |
| Tỷ trọng một phần/tổng thể | Bar 100%, Donut (≤ 4 phần), Treemap | Pie 3D |
| Thực tế vs Mục tiêu | Bullet chart, Bar + reference line, KPI | 2 cột cạnh nhau không nhãn |
| Biến động tăng/giảm | Waterfall | Stacked column |
| Tương quan hai biến | Scatter chart | Line chart |
| Phân bố | Histogram (column theo bin), Box plot | Pie |
| Theo địa lý | Filled map, Azure Maps | Bản đồ khi chỉ có 3–4 vùng (dùng bar) |
| Chi tiết tra cứu | Table, Matrix có conditional formatting | Bảng 20 cột không định dạng |
| Phân rã nguyên nhân | Decomposition tree, Key influencers | — |
| So sánh nhiều nhóm cùng dạng | Small multiples | Một line chart 12 đường |

**Quy tắc vàng:**

- Bar/Column luôn bắt đầu từ **0**.
- **Sắp xếp** bar theo giá trị (giảm dần), trừ khi trục là thời gian.
- Bỏ đường lưới, viền, nhãn trục thừa — để **data labels** nói thay.
- Không dùng hiệu ứng 3D.

---

## 10. Tương tác & trải nghiệm người dùng

| Tính năng | Dùng khi | Cách làm |
|---|---|---|
| **Slicer** | Lọc theo thời gian, vùng, kênh | Đặt ở header hoặc panel bên; đồng bộ giữa trang bằng *Sync slicers* |
| **Filter pane** | Bộ lọc phụ, ít dùng | Ẩn/khoá bộ lọc không cần cho người xem |
| **Edit interactions** | Kiểm soát visual nào lọc visual nào | Format → Edit interactions |
| **Drill-through** | Từ tổng quan nhảy sang trang chi tiết | Tạo trang chi tiết, thêm trường vào ô *Drill-through* |
| **Tooltip trang** | Hiện mini-chart khi rê chuột | Tạo trang kích thước *Tooltip*, bật *Allow use as tooltip* |
| **Bookmark + Button** | Chuyển đổi view (biểu đồ ↔ bảng), panel lọc ẩn/hiện | View → Bookmarks, gắn vào Button |
| **Page navigator** | Điều hướng giữa các trang | Insert → Buttons → Navigator |
| **Field parameters** | Cho người dùng tự chọn chỉ số/chiều | Modeling → New parameter → Fields |
| **Reset button** | Xoá mọi lựa chọn | Bookmark trạng thái mặc định + Button |

**Mobile layout:** View → Mobile layout — sắp xếp lại visual theo chiều dọc cho điện thoại.

---

## 11. Hiệu năng

- **Performance Analyzer** (Optimize → Performance analyzer): tìm visual chậm, xem thời gian DAX query.
- Giảm số visual trên mỗi trang; mỗi visual = ít nhất một truy vấn.
- Ưu tiên **Import mode**; với dữ liệu lớn cân nhắc **Aggregations**, **Incremental refresh** hoặc Direct Lake (Fabric).
- Tránh cột tính toán (calculated column) phức tạp trên bảng Fact lớn; tránh `FILTER(ALL(bảng lớn))` khi có thể dùng `KEEPFILTERS`/lọc cột.
- Tắt *Auto date/time* (File → Options → Data load) khi đã có bảng Date riêng.
- Dùng biến `VAR` trong DAX để tránh tính lặp.
- Kiểm tra mô hình bằng **Best Practice Analyzer** (Tabular Editor) và **DAX Studio**.

---

## 12. Lỗi thường gặp

| ❌ Lỗi | ✅ Cách sửa |
|---|---|
| Quá nhiều màu, cầu vồng | Xám làm nền, 1 màu chủ đạo, 1 màu nhấn |
| Đỏ/xanh lá cho danh mục thường | Chỉ dùng cho ngữ nghĩa tốt/xấu |
| Chỉ dùng màu để báo tăng/giảm | Thêm ▲ ▼ hoặc dấu +/− |
| Pie chart 10 lát | Bar ngang sắp xếp giảm dần |
| Nhồi 15 visual vào một trang | Tách trang, dùng drill-through |
| Mỗi visual một kiểu viền, bóng, bo góc | Định nghĩa trong theme JSON |
| Tiêu đề chung chung | Viết tiêu đề dạng kết luận |
| Số không định dạng `12412578920` | `12.4 tỷ` |
| Không có ngữ cảnh (chỉ số trần) | So với kỳ trước, mục tiêu, trung bình |
| Nền ảnh, gradient rực | Nền phẳng, trung tính |
| Trục cột không bắt đầu từ 0 | Đặt Start = 0 |
| Không có ngày cập nhật dữ liệu | Thêm card "Cập nhật lúc: …" |

---

## 13. Checklist trước khi xuất bản

**Nội dung & dữ liệu**
- [ ] Mỗi trang trả lời rõ một nhóm câu hỏi
- [ ] Số liệu đã đối chiếu với nguồn
- [ ] Có so sánh ngữ cảnh (kỳ trước / mục tiêu)
- [ ] Hiển thị thời điểm cập nhật dữ liệu

**Màu sắc**
- [ ] Áp dụng theme JSON thống nhất
- [ ] ≤ 6–8 màu phân loại; danh mục cùng màu trên mọi trang
- [ ] Màu ngữ nghĩa chỉ dùng cho tốt/xấu, có kèm ký hiệu
- [ ] Độ tương phản chữ ≥ 4.5:1, đồ hoạ ≥ 3:1
- [ ] Kiểm tra ở chế độ thang xám / mô phỏng mù màu

**Bố cục**
- [ ] Căn lưới, khoảng cách đều, kích thước KPI đồng nhất
- [ ] Thông tin quan trọng nhất ở góc trên trái
- [ ] ≤ 6–8 visual mỗi trang
- [ ] Tiêu đề visual dạng kết luận; số đã rút gọn

**Tương tác & accessibility**
- [ ] Slicer đồng bộ đúng; edit interactions hợp lý
- [ ] Có nút reset bộ lọc
- [ ] Alt text cho mọi visual; tab order hợp lý
- [ ] Đã thiết kế mobile layout (nếu xem trên điện thoại)

**Kỹ thuật**
- [ ] Mô hình star schema, bảng Date đánh dấu
- [ ] Performance Analyzer: không visual nào quá chậm
- [ ] RLS đã kiểm thử bằng *View as role*
- [ ] Scheduled refresh & gateway đã cấu hình

---

## 14. Tài liệu tham khảo

- [Use report themes in Power BI — Microsoft Learn](https://learn.microsoft.com/power-bi/create-reports/desktop-report-themes)
- [Create custom report themes (JSON) — Microsoft Learn](https://learn.microsoft.com/power-bi/create-reports/report-themes-create-custom)
- [Design Power BI reports for accessibility — Microsoft Learn](https://learn.microsoft.com/power-bi/create-reports/desktop-accessibility-creating-reports)
- [Create a card visual in Power BI — Microsoft Learn](https://learn.microsoft.com/power-bi/visuals/power-bi-visualization-card)
- [What's new in Power BI — Microsoft Learn](https://learn.microsoft.com/power-bi/fundamentals/whats-new)
- [WebAIM Contrast Checker](https://webaim.org/resources/contrastchecker/)
- [ColorBrewer — bảng màu tuần tự/phân kỳ](https://colorbrewer2.org/)
