#import "/book/lib.typ": *

#let chart(n, heads, ..body) = block(width: 100%, breakable: false, {
  set par(justify: false)
  set table(inset: (x: 3pt, y: 2.6pt))
  three-line(columns: (auto,) + (1fr,) * (n - 1), align: center + horizon, heads, ..body.pos())
})
#let band = step
#let key = concl
#let lesson(id, title, refs) = heading(level: 2, numbering: none)[T#id　#title]
#let number-of(h) = if h.numbering == none {
  h.body.children.at(1).text
} else {
  counter(heading).at(h.location()).map(str).join(".")
}
#let section-no(h) = if h.numbering == none { "T" + number-of(h) } else { number-of(h) }
#let running-head() = context {
  let p = here().page()
  let hs = query(heading.where(level: 2))
  let current = hs.filter(h => h.location().page() == p)
  let previous = hs.filter(h => h.location().page() < p)
  let prior = if previous.len() > 0 {previous.last()}
  let markers = current
  if prior != none and (current.len() == 0 or current.first().location().position().y > 88pt) {
    markers = (prior,) + current
  }
  let span = if markers.len() == 0 { [考场速查] } else {
    section-no(markers.first())
    if markers.len() > 1 [–#section-no(markers.last())]
  }
  grid(columns: (1fr, auto), align: horizon, text(font: sans, size: 9pt)[高性能计算机体系结构　历年真题详解],
    text(font: sans, size: 13pt, weight: "bold", span))
  v(-0.45em)
  line(length: 100%, stroke: 0.6pt)
}
#let running-foot() = context {
  if here().page() == counter(page).final().first() {text(size: 8pt)[huoyuuu\@qq.com]}
  h(1fr)
  text(font: sans, size: 11pt, weight: "bold", counter(page).display())
}
