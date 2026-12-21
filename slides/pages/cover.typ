#import "../core/theme.typ": *
#import "../templates/presentation.typ": slide-footer

// footer: chữ ở giữa chân trang của mọi slide; bỏ trống thì dùng course-id.
#let slide-cover(course-id, course-name, title, author, affiliations, department, term, footer: none) = {
  paper-info.update((course: if footer == none { course-id } else { footer }, term: term))
  block(width: 100%, height: 100%)[
    #grid(rows: (1fr, 29pt), columns: (1fr,),
      align(center + horizon)[
        #block(width: 88%)[
          #text(size: 15pt, fill: dark-red, weight: "bold")[#course-id: #course-name]
          #v(16pt)
          #rect(width: 100%, fill: light-gray, stroke: 0.6pt + rgb("#d3d7dc"), radius: 8pt, inset: 18pt)[
            #text(size: 25pt, weight: "bold", fill: dark-red)[#title]
          ]
          #v(13pt)
          #text(size: 17pt, weight: "bold")[#author]
          #v(8pt)
          #text(size: 13pt)[#affiliations \ #department]
          #v(10pt)
        ]
      ],
      slide-footer(),
    )
  ]
}
