// 考试资料通用版式（屏幕阅读）。各科复用：改 conf 的 course 参数，框和问答直接用。
// 框的样式沿用 2026-distributed-database-exam-solutions：黑底部分标题、做法框左侧粗黑条、
// 参考答案双线框、注意虚线框、原题深灰标题条。正文用黑体；行距、框距放宽，每部分另起一页。

#let sans = ("Noto Sans CJK SC", "Microsoft YaHei", "SimHei")
#let serif = ("Noto Serif CJK SC", "SimSun")
// 默认是打印版：正文 9pt 宋体、页边距和间距收紧、部分之间不分页，文字为主的小节排双栏。
// 加 --input screen=1 编出屏幕阅读的版式（不发布）
#let print-mode = sys.inputs.at("screen", default: none) == none
#let pc(a, b) = if print-mode { a } else { b }
// 验证材料（推迟原因、逐拍时序、核对表、穷举证明等）：屏幕版显示，打印版不印
#let detailed = sys.inputs.at("detail", default: "0") == "1"
#let verify(body) = if detailed or not print-mode { body }
// 打印版把图缩小，屏幕版原样
#let fig-scale(body) = if print-mode { scale(70%, reflow: true, body) } else { body }
// 打印版排双栏，屏幕版原样
#let dual(body) = if print-mode { columns(2, gutter: 5mm, body) } else { body }
#let mathf = ("New Computer Modern Math",)

// ---------- 页面 ----------
// compact：试卷数字版用紧凑设置（每套卷子要排满两页）；解析书用宽松设置
#let conf(course: "", compact: false, body) = {
  let c(a, b) = if compact or print-mode { a } else { b }
  set page(
    paper: "a4",
    margin: if print-mode { (top: 1.5cm, bottom: 1.3cm, x: 1.5cm) } else { c((top: 1.55cm, bottom: 1.4cm, x: 1.45cm), (top: 2.1cm, bottom: 1.9cm, x: 2.1cm)) },
    header-ascent: 40%,
    footer-descent: 40%,
    header: context {
      let p = here().page()
      if p == 1 { return }
      // 本页有新的一级标题就显示它，否则显示前面最后一个
      let all = query(heading.where(level: 1))
      let here-hs = all.filter(h => h.location().page() == p)
      let hs = if here-hs.len() > 0 { here-hs } else { all.filter(h => h.location().page() < p) }
      set text(size: 8.5pt)
      grid(
        columns: (1fr, auto),
        course,
        if hs.len() > 0 {
          let hd = if here-hs.len() > 0 { hs.first() } else { hs.last() }
          if hd.numbering != none [第 #counter(heading).at(hd.location()).first() 部分#h(0.6em)#hd.body] else [#hd.body]
        },
      )
      v(-0.55em)
      line(length: 100%, stroke: 0.5pt)
    },
    footer: context align(center, text(size: 8.5pt)[— #counter(page).display() —]),
  )
  set text(font: if print-mode { serif } else { sans }, size: if print-mode { 9pt } else { c(10pt, 10.5pt) }, lang: "zh", region: "cn")
  set par(leading: if print-mode { 0.58em } else { c(0.62em, 0.95em) }, spacing: if print-mode { 0.65em } else { c(0.75em, 1.25em) }, justify: true, first-line-indent: 0pt)
  show strong: set text(font: sans)
  // 所有表格同一个字号（题面的表和答案的表一样大），表里的代码不再额外缩小
  show table: set text(size: pc(8.5pt, 9.5pt))
  // 解析书的代码块放大到接近正文（试卷数字版不变）
  show raw.where(block: true): it => if compact and not print-mode { it } else { set text(size: 1.15em); it }
  show table: it => { show raw.where(block: false): set text(size: 1.25em); it }
  show table: it => if print-mode { set par(justify: false); it } else { it }
  // 没有表头、14 行以内的表不跨页（保留站表、ROB 表、时序表）；三线表跨页时重复表头，照常跨页
  show table: it => {
    let n = if type(it.columns) == array { it.columns.len() } else if type(it.columns) == int { it.columns } else { 1 }
    let cells = it.children.filter(c => c.func() not in (table.hline, table.vline, table.header, table.footer)).len()
    let has-header = it.children.any(c => c.func() == table.header)
    if not has-header and n > 0 and cells / n <= 14 { block(breakable: false, it) } else { it }
  }
  show math.equation: set text(font: mathf + sans)
  show raw: set text(font: ("DejaVu Sans Mono", "Consolas", "Noto Sans CJK SC", "Microsoft YaHei"))
  set math.equation(numbering: none)
  show math.equation.where(block: true): set block(above: c(0.75em, 1em), below: c(0.75em, 1em))
  // 解析书的行内矩阵按正常字号排，不缩小
  show math.equation.where(block: false): it => { show math.mat: m => if compact { m } else { math.display(m) }; it }
  set list(indent: 0.4em, body-indent: 0.5em, spacing: c(0.55em, 0.95em))
  set enum(indent: 0.2em, body-indent: 0.5em, spacing: c(0.55em, 0.95em))
  set table(stroke: none, inset: c((x: 4pt, y: 2.6pt), (x: 5pt, y: 3.5pt)))
  set strong(delta: 300)

  set heading(numbering: "1.1")
  show heading.where(level: 1): it => {
    // 带编号的部分另起一页（试卷数字版的标题不编号，在容器里，不能分页）
    if it.numbering != none and not print-mode { pagebreak(weak: true) }
    set text(size: c(13.5pt, 15pt), weight: "bold")
    block(above: pc(1.2em, 0.4em), below: c(0.7em, 1.6em), sticky: true, width: 100%, {
      set par(spacing: 0.55em)
      if it.numbering != none {
        box(fill: black, inset: (x: 5pt, y: 3.5pt), outset: (y: 0pt),
          text(fill: white)[第 #counter(heading).display("1") 部分])
        h(0.7em)
      }
      it.body
      line(length: 100%, stroke: 1.2pt)
    })
  }
  show heading.where(level: 2): it => block(above: pc(1.3em, 2.4em), below: pc(0.6em, 1em), sticky: true, {
    set text(font: sans, size: pc(10.5pt, 12.5pt), weight: "bold")
    if it.numbering != none { counter(heading).display("1.1"); h(0.6em) }
    it.body
  })
  show heading.where(level: 3): it => block(above: pc(1em, 1.8em), below: pc(0.5em, 0.9em), sticky: true,
    text(font: sans, size: pc(9.5pt, 11pt), weight: "bold", it.body))
  body
}

// ---------- 工具 ----------
// 页码：按标签查所在页
#let pg(lbl) = context {
  let q = query(lbl)
  if q.len() > 0 { str(counter(page).at(q.first().location()).first()) } else [?]
}
// 一个框的标题标签：dark 为真时黑底白字，否则白底黑框
#let tab-label(title, dark: true, stroke: 0.5pt + black) = box(
  fill: if dark { black } else { white },
  stroke: if dark { none } else { stroke },
  inset: (x: 5pt, y: 2.6pt),
  text(size: 9pt, weight: "bold", fill: if dark { white } else { black }, title),
)
// 正文开头第一个块的 above 间距（不是块就返回 0pt）
#let lead-gap(body) = {
  let c = body
  while c.func() == [].func() {
    let ch = c.children.filter(x => x.func() not in ([ ].func(), parbreak))
    if ch.len() == 0 { return 0pt }
    c = ch.first()
  }
  if c.func() == block and c.has("above") { c.above } else { 0pt }
}

// 带“骑线标题”的框：标题压在上边框上，左移 4mm
#let titled(title, body, dark: true, stroke: 0.6pt + black, frame: (:), breakable: true,
  title-stroke: 0.5pt + black, inset: pc((x: 6pt, top: 10pt, bottom: 5pt), (x: 10pt, top: 13pt, bottom: 9pt)), above: pc(1.2em, 1.9em), below: pc(0.8em, 1.4em)) = block(
  width: 100%, breakable: breakable, above: above, below: below,
  stroke: frame, inset: inset,
  {
    // 标题放在一个粘住下文的空块里，避免框的标题单独留在页底；
    // 再抵消正文第一个块（如 #step）的 above 间距，框顶留白和原来一样
    if title != none {
      block(sticky: true, above: 0pt, below: 0pt, width: 100%,
        place(top + left, dx: 2mm, dy: -inset.top - 7.4pt, tab-label(title, dark: dark, stroke: title-stroke)))
      let g = lead-gap(body)
      if g != 0pt { v(-g) }
    }
    body
  },
)

// ---------- 几种框 ----------
// 做法：左侧粗黑条，黑底标题
#let flow(title: none, body) = titled(title, body, dark: true,
  frame: (left: 3.5pt + black, rest: 0.6pt + black))

// 参考答案：双线框，白底黑框标题
#let ans(title: none, body) = {
  let t = if title == none [参考答案] else [参考答案：#title]
  block(width: 100%, breakable: true, above: pc(1em, 1.5em), below: pc(1.2em, 2.2em),
    stroke: 0.5pt + black, inset: 1.8pt,
    titled(t, body, dark: false, frame: 0.5pt + black, above: 0pt, below: 0pt,
      inset: pc((x: 6pt, top: 10pt, bottom: 5pt), (x: 9pt, top: 12pt, bottom: 9pt))))
}

// 答案里的步骤标题：单独一行，加粗，和下面的算式不分页
#let step(body) = block(above: pc(0.8em, 1.15em), below: pc(0.4em, 0.6em), sticky: true, text(font: sans, weight: "bold", body))
// 答案里的结论：灰底框，突出最后的答案
#let concl(body) = block(width: 100%, above: pc(0.6em, 1em), below: 0.4em, fill: luma(232), inset: pc((x: 5pt, y: 4pt), (x: 8pt, y: 6pt)),
  [#text(font: sans, weight: "bold")[结论] #h(0.5em) #body])

// 注意：虚线框
#let pit(title: none, body) = {
  let t = if title == none [注意] else [注意：#title]
  titled(t, body, dark: false, title-stroke: none,
    frame: (paint: black, thickness: 0.7pt, dash: "dashed"), breakable: false)
}

// 其他：细灰框
#let var(title: none, body) = titled(title, body, dark: false,
  title-stroke: 0.4pt + luma(100), frame: 0.4pt + luma(100))

// 原题：深灰标题条（试卷、题号、分值），题干小一号；和下面的答卷尽量同页
#let prob(title, body) = block(
  width: 100%, breakable: false, sticky: true, above: pc(1.3em, 2.2em), below: pc(0.7em, 1.2em),
  stroke: 0.4pt + black,
  stack(
    block(width: 100%, fill: if detailed { luma(235) } else { luma(64) }, inset: (x: 7pt, y: 4pt),
      text(size: 9pt, weight: "bold", fill: if detailed { black } else { white }, title)),
    block(width: 100%, inset: pc((x: 6pt, y: 5pt), (x: 9pt, y: 8pt)), text(size: pc(8.5pt, 10pt), body)),
  ),
)

// ---------- 问答 ----------
// 一组问答，小一号
#let dlg(body) = block(above: pc(0.9em, 1.6em), below: pc(0.9em, 1.6em), { set text(size: pc(8.5pt, 10pt)); body })
#let qa-col = 2.3em
#let Q(body) = block(sticky: true, above: pc(0.7em, 1.1em), below: pc(0.35em, 0.55em),
  grid(columns: (qa-col, 1fr),
    box(fill: black, inset: (x: 2.6pt, y: 1.8pt), text(size: 8.5pt, weight: "bold", fill: white)[问]),
    text(weight: "bold", body)))
#let A(body) = block(above: pc(0.35em, 0.55em), below: pc(0.6em, 0.9em),
  grid(columns: (qa-col, 1fr),
    box(stroke: 0.5pt + black, inset: (x: 2.6pt, y: 1.8pt), text(size: 8.5pt, weight: "bold")[答]),
    body))

// ---------- 表格 ----------
// 三线表：hdr 是表头一行，其余是数据
#let three-line(columns: auto, align: center, hdr, ..cells) = table(
  columns: columns, align: align,
  table.header(
    table.hline(stroke: 0.8pt),
    ..hdr.map(c => text(weight: "bold", c)),
    table.hline(stroke: 0.5pt),
  ),
  ..cells,
  table.hline(stroke: 0.8pt),
)

// 填空题的横线：n 是原卷横线的长短（下划线个数）
#let blank(n) = box(width: calc.min(calc.max(n * 0.55, 4), 9) * 1em, stroke: (bottom: 0.5pt), outset: (bottom: 2pt))

// 主元：加方框
#let pv(x) = box(stroke: 0.6pt + black, inset: (x: 2pt, y: 1.6pt), outset: (y: 0.5pt), x)

// 单纯形表（教材格式）：列为 x_B、各变量、b̄、比值；每张表最后一行是判别数行。
// vars：变量名数组；blocks：交替给出表名和行数组，每行 = (基变量, 各列数, b̄, 比值)，比值可省。
// 数字可以直接写整数，分数写 $1/2$，主元写 pv($2$)。
// 各张表（准备表、初始表、第 1 表……）两两并排；只有出现比值的表才带“比值”列。
#let stab(vars, ratio: true, ..blocks) = {
  let fmt(c) = if type(c) == int or type(c) == float { $#c$ } else { c }
  let m = vars.len() + 2
  let bl = blocks.pos()
  let one(name, rows) = {
    let has-ratio = ratio and rows.any(r => r.len() > m and r.at(m) != [])
    let n = m + if has-ratio { 1 } else { 0 }
    let cells = ()
    for (k, r) in rows.enumerate() {
      let row = r.map(fmt).slice(0, calc.min(r.len(), n))
      while row.len() < n { row.push([]) }
      cells += row
      if k == rows.len() - 2 { cells.push(table.hline(stroke: (thickness: 0.4pt, dash: "dashed"))) }
    }
    block(breakable: false, {
      text(weight: "bold", name)
      v(-0.4em)
      table(
        columns: n,
        align: center + horizon,
        inset: (x: 3pt, y: 2.6pt),
        table.hline(stroke: 0.8pt),
        $x_B$, ..vars, $overline(b)$, ..if has-ratio { ([比值],) } else { () },
        table.hline(stroke: 0.5pt),
        ..cells,
        table.hline(stroke: 0.8pt),
      )
    })
  }
  // 表名前标序号；先排满左列再排右列，每张表靠左
  let marks = "①②③④⑤⑥⑦⑧⑨⑩".clusters()
  let tabs = range(0, bl.len(), step: 2).enumerate().map(((k, i)) => one([#marks.at(k) #bl.at(i)], bl.at(i + 1)))
  let half = calc.ceil(tabs.len() / 2)
  block(width: 100%, above: 1.1em, below: 1.1em, {
    set text(top-edge: "ascender", bottom-edge: "descender", size: 8.5pt)
    grid(columns: (1fr, 1fr), column-gutter: 1em, align: top + left,
      stack(spacing: 1.1em, ..tabs.slice(0, half)),
      stack(spacing: 1.1em, ..tabs.slice(half)))
  })
}

// 公式速查用的一行：左名右式
#let fml(name, body) = grid(columns: (7.5em, 1fr), column-gutter: 0.6em,
  text(weight: "bold", name), body)
