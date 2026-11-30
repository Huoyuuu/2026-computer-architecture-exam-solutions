#import "/book/lib.typ": *

#v(pc(0.3cm, 2.5cm))
#align(center)[
  #text(font: sans, size: pc(16pt, 22pt), weight: "bold")[高性能计算机体系结构#h(0.8em)历年试题参考解析]
  #v(0.4em)
  #text(size: pc(9pt, 11pt))[2007–2023 年期末试题参考解析]
  #v(pc(0.8em, 1.2em))
  #set text(size: pc(8.5pt, 10pt))
  资料个人整理，难免疏漏，欢迎大家私聊指正，或者提 Issue/PR。祝大家期末顺利！
  #v(pc(0.8em, 1.2em))
  邮箱：#text(fill: rgb("#1f5fa8"), link("mailto:huoyuuu@gmail.com")[huoyuuu\@gmail.com])
  #v(pc(0.8em, 1.2em))
  GitHub：#text(fill: rgb("#1f5fa8"), link("https://github.com/Huoyuuu/2026-computer-architecture-exam-solutions")[https://github.com/Huoyuuu/2026-computer-architecture-exam-solutions])
]
#v(pc(0.5cm, 2cm))

#{
  show outline.entry.where(level: 1): it => {
    set block(above: pc(0.9em, 1.3em))
    strong(it)
  }
  show outline.entry.where(level: 2): set block(above: pc(0.45em, 0.7em))
  outline(title: none, depth: 2, indent: 2em)
}
