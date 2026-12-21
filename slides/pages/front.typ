#import "../core/theme.typ": *
#import "../templates/presentation.typ": slide-content

#let slide-outline(title: "Nội dung", sections: (), current-section: 1) = {
  slide-content(title, [
    #set text(size: 18pt)
    #grid(columns: (1fr, 1fr), column-gutter: 30pt, row-gutter: 13pt,
      ..sections.enumerate().map(((i, section)) => {
        let active = i + 1 == current-section
        block(width: 100%, inset: 11pt, radius: 4pt, fill: if active { rgb("#f8eeee") } else { light-gray })[
          #text(fill: if active { dark-red } else { muted }, weight: if active { "bold" } else { "regular" })[#(i + 1). #section]
        ]
      }),
    )
  ])
}
