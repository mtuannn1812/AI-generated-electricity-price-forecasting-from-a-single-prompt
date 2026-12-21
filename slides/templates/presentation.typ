#import "../core/theme.typ": *

#let presentation(title: "", author: "", keywords: (), body) = {
  set document(title: title, author: author, keywords: keywords)
  set page(paper: "presentation-16-9", margin: 0pt, header: none, footer: none)
  set text(font: ("New Computer Modern", "Libertinus Serif"), size: 17pt, fill: ink, lang: "vi")
  set par(leading: 0.65em, justify: false)
  set list(indent: 13pt, body-indent: 8pt, spacing: 10pt)
  set enum(indent: 15pt, body-indent: 8pt, spacing: 9pt)
  set math.equation(numbering: none)
  set table(stroke: 0.4pt + rgb("#d9dfe5"), inset: 7pt, align: left)
  body
}

#let slide-footer() = context {
  let info = paper-info.get()
  grid(
    columns: (1.25fr, 1fr, 0.7fr),
    block(width: 100%, height: 29pt, fill: dark-red, inset: (x: 12pt, y: 7pt))[
      #text(size: 17pt, fill: white)[University of Information Technology (UIT)]
    ],
    block(width: 100%, height: 29pt, fill: light-gray, inset: (x: 12pt, y: 7pt))[
      #align(center)[#text(size: 17pt, fill: dark-red)[#info.course]]
    ],
    block(width: 100%, height: 29pt, fill: rgb("#e1e1e1"), inset: (x: 12pt, y: 7pt))[
      #align(center)[#text(size: 17pt, fill: dark-red)[#info.term #h(12pt) #counter(page).display() / #counter(page).final().first()]]
    ],
  )
}

#let slide-content(title, body, source: none) = {
  pagebreak(weak: true)
  block(width: 100%, height: 100%)[
    #grid(
      rows: (58pt, 1fr, 29pt), columns: (1fr,),
      rect(width: 100%, height: 58pt, fill: rgb("#f5f5f5"), stroke: none, inset: (x: 28pt, y: 0pt))[
        #align(left + horizon, text(size: 24pt, weight: "bold", fill: dark-red)[#title])
      ],
      block(width: 100%, height: 100%, inset: (x: 32pt, top: 17pt, bottom: 10pt))[
        #align(horizon)[#body]
        // Dòng nguồn nhỏ ở góc dưới (bản gốc của template ẩn dòng này).
        #if source != none { place(bottom + left, dy: 4pt, text(size: 11pt, fill: muted)[Nguồn: #source]) }
      ],
      slide-footer(),
    )
  ]
}

#let callout(body, title: none) = block(
  width: 100%, fill: rgb("#f8eeee"), radius: 5pt, inset: 12pt,
)[
  #if title != none { text(weight: "bold", fill: dark-red)[#title]; v(5pt) }
  #body
]

#let two-col(left, right, widths: (1fr, 1fr), valign: top) = grid(
  columns: widths, gutter: 24pt, align: valign, left, right,
)

#let tile(title, body) = block(width: 100%, inset: 12pt, fill: light-gray, radius: 5pt)[
  #text(weight: "bold", fill: dark-red)[#title]
  #v(7pt)
  #body
]

#let data-table(columns: (1fr, 1fr, 1fr), size: 14pt, ..cells) = {
  set text(size: size)
  table(columns: columns, fill: (x, y) => if y == 0 { light-gray } else { white }, ..cells)
}

// height: đặt một chiều cao chung để các ô bằng nhau.
#let flow(height: auto, ..items) = {
  let cells = ()
  for (i, item) in items.pos().enumerate() {
    if i > 0 { cells.push(align(center + horizon)[#text(fill: dark-red)[→]]) }
    cells.push(block(width: 100%, height: height, fill: light-gray, radius: 4pt, inset: 9pt)[#align(center + horizon)[#item]])
  }
  grid(columns: cells.enumerate().map(((i, _)) => if calc.rem(i, 2) == 0 { 1fr } else { 15pt }), gutter: 3pt, ..cells)
}
