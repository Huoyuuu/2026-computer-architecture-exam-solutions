// 真题数据的读取和排版。真题题干只存在 data/exams/<id>.typ 里，这里负责取出来。
#import "/template.typ": *
#import "@preview/cetz:0.5.3"

// 全部试卷，按时间排
#let exam-ids = (
  "2007", "2008", "2009", "2010", "2011", "2012", "2013",
  "2018", "2019", "2020", "2022", "2023", "A", "B",
)

// 题型：编号 → 名称
#let topics = (
  "term": [名词解释],
  "hpc": [高性能计算与并行计算机],
  "perf": [性能评测与可扩展性],
  "iso": [恒等效率函数],
  "ilp": [流水线与指令级并行],
  "dep": [循环中的相关与循环级并行],
  "scoreboard": [记分牌],
  "tomasulo": [Tomasulo 算法与推测执行],
  "branch": [分支预测],
  "unroll": [循环展开与软件流水],
  "net": [互连网络],
  "cache": [Cache 一致性],
  "other": [其他],
)

#let load-exam(id) = {
  import "/data/exams/" + id + ".typ": exam
  exam
}

// 年份写法：2022 → 2022 年；A → 试卷 A
#let exam-name(id) = if id.match(regex("^\\d+$")) != none [#id 年] else [试卷 #id]

// 题号写法：“二” → 第二题；“一(1)” → 第一题(1)；“3” → 第 3 题
#let no-name(no) = {
  let m = no.match(regex("^([^(（]+)(.*)$"))
  let main = m.captures.at(0)
  let rest = m.captures.at(1)
  if main.match(regex("^\d+$")) != none [第 #main 题#rest] else [第#main;题#rest]
}

// 取一道题；拆开的小题 “二(1)” 同时带上它所在大题的标题行（题干常写在那里）
#let find-q(id, no) = {
  let e = load-exam(id)
  let head = none
  let found = none
  for it in e.items {
    if "head" in it { head = it.head } else if it.no == no {
      found = it
      if no.match(regex("[(（]")) == none { head = none }
      break
    } else if it.no.match(regex("[(（]")) == none { head = none }
  }
  assert(found != none, message: "找不到题目 " + id + " " + no)
  (q: found, head: head)
}

// 打印版题面不印原卷附的空白答题表（空格子占四成以上的表），连同表前“……表：”那行标签；给数据的表照常印
#let blank-cell(c) = {
  if type(c) != content { return false }
  if c == [] or c.func() == [ ].func() { return true }
  if c.func() == table.cell { return blank-cell(c.body) }
  if c.has("text") and type(c.text) == str { return c.text.trim() == "" }
  if c.has("children") { return c.children.all(blank-cell) }
  false
}
#let answer-table(t) = {
  let cells = t.children.filter(c => c.func() not in (table.hline, table.vline, table.header, table.footer))
  cells.len() > 0 and cells.filter(blank-cell).len() * 5 >= cells.len() * 2
}
#let strip-blank-tables(c) = {
  if type(c) != content { return c }
  if c.func() == table { return if answer-table(c) { none } else { c } }
  if not c.has("children") { return c }
  let out = ()
  for ch in c.children {
    if type(ch) == content and ch.func() == table and answer-table(ch) {
      while out.len() > 0 and type(out.last()) == content and out.last().func() in ([ ].func(), parbreak, linebreak) { let _ = out.pop() }
      if out.len() > 0 and type(out.last()) == content and out.last().has("text") and type(out.last().text) == str and out.last().text.trim().match(regex("表\\s*[:：]?$")) != none { let _ = out.pop() }
      continue
    }
    out.push(strip-blank-tables(ch))
  }
  out.join()
}

// 解析书里引用真题：原题框。lbl 可选，用来给查找表算页码。
// with-head: false 时不带大题标题行（同一大题的上一小题刚引用过）
#let exam-q(id, no, lbl: none, with-head: true) = {
  let (q, head) = find-q(id, no)
  let title = [#exam-name(id)#h(0.5em)#no-name(q.at("disp", default: no))#if q.at("score", default: none) != none [#h(0.5em)#q.score 分]]
  let anchor = [#metadata((exam: id, no: no))<used-q>]
  if lbl != none [#metadata(none)#lbl]
  let body = if print-mode { strip-blank-tables(q.body) } else { q.body }
  prob(anchor + title, [#if with-head and head != none [#head \ ]#body#if q.at("oos", default: none) != none [#h(0.4em)#box(stroke: 0.5pt, inset: (x: 2pt, y: 1pt), text(size: 8pt, weight: "bold")[#q.oos 不考])]])
}

// 同类题：和上面那道 exam-q 题目相同或基本相同的其他年份。成品里不显示，只记下“已覆盖”，供 scripts/coverage.py 检查。
// 用法：#also-q(("2018", "2(3)"), ("2013", "2(3)"))
#let also-q(..pairs) = {
  let ps = pairs.pos()
  for (id, no) in ps {
    let _ = find-q(id, no)
    [#metadata((exam: id, no: no, alias: true))<used-q>]
  }

}

// 预测题：原题框，标题写“预测题 n”
#let pred-counter = counter("pred")
#let pred-q(title: none, body) = {
  pred-counter.step()
  context prob([预测题 #pred-counter.display()#if title != none [#h(0.5em)#title]], body)
}

// 一段内容开头的文字（跳过空白），用来判断题干是否自带编号
#let first-text(c) = {
  if c.func() == enum.item or c.func() == enum { return "1." }
  if c.has("text") { return if type(c.text) == str { c.text } else { first-text(c.text) } }
  if c.has("children") {
    for ch in c.children {
      let t = first-text(ch)
      if t != none and t.trim() != "" { return t }
    }
    return none
  }
  if c.has("body") { return first-text(c.body) }
  none
}

// 试卷数字版：整套卷子
#let render-exam(id) = {
  let e = load-exam(id)
  // 每道题一块；大题标题行并进它后面那道题，不和题目分开
  let blocks = ()
  let pending = none
  for it in e.items {
    if "head" in it {
      pending = block(width: 100%, below: 0.45em, text(weight: "bold", it.head))
    } else {
      let m = it.no.match(regex("^[^(（]+[(（]"))
      // 不拆小题的大题如果已有标题行（“三、计算题（8 分）”），题号和分值就不再重复
      let titled = m == none and pending != none
      // 小题题干自带编号（“1. ……”“（1）……”）时，不再加“(1)”
      let t0 = first-text(it.body)
      let own = m != none and t0 != none and t0.trim().match(regex("^(\d+\s*[.．、]|[(（]\d+[)）])")) != none
      let sn = it.at("disp", default: it.no)
      let lab = if titled or own [] else if m != none { sn.slice(m.end - 1) } else if sn.match(regex("^\d+$")) != none { sn + "." } else { sn + "、" }
      let out = it.topic.starts-with("x-")
      let q = grid(
        columns: (2.4em, 1fr),
        text(weight: "bold", lab),
        {
          if out { box(stroke: 0.5pt + black, inset: (x: 2pt, y: 1pt), text(size: 8pt, weight: "bold")[不考]); h(0.4em) }
          if it.at("score", default: none) != none and not titled [（#it.score 分）]
          it.body
          if it.at("oos", default: none) != none [#h(0.4em)#box(stroke: 0.5pt + black, inset: (x: 2pt, y: 1pt), text(size: 8pt, weight: "bold")[#it.oos 不考])]
        },
      )
      blocks.push(block(width: 100%, { if pending != none { pending }; q }))
      pending = none
    }
  }
  let title = heading(level: 1, numbering: none)[#if id.match(regex("^\\d+$")) != none [#id 年高性能计算机体系结构试题] else [高性能计算机体系结构试题（#id）]]
  // 每套卷子排成一页、左右两栏（和原卷一样）：按高度把题目分成前后两半，每栏内题目之间等距撑开
  let gutter = 1.4cm
  // 放不下时先把这一页的上下边距调小，还放不下再逐步缩小字号（否则 v(1fr) 变负，题目互相压住）
  let split(w, s) = {
    let hs = blocks.map(b => measure(block(width: w, text(size: s, b))).height)
    let th = measure(block(width: w, text(size: s, title))).height
    let total = hs.sum() + th
    let (best, acc, k) = (none, th, 0)
    for (i, h) in hs.enumerate() {
      acc += h
      let d = calc.abs(2 * acc - total)
      if best == none or d < best { best = d; k = i + 1 }
    }
    let left = th + hs.slice(0, k).sum(default: 0pt)
    (k, calc.max(left, total - left))
  }
  let body = layout(size => {
    let w = (size.width - gutter) / 2
    let s = 10pt
    let (k, hmax) = split(w, s)
    while hmax > size.height * 0.97 and s > 7pt {
      s -= 0.25pt
      (k, hmax) = split(w, s)
    }
    set text(size: s)
    let col(xs) = block(height: size.height, breakable: false, width: 100%, {
      for (i, b) in xs.enumerate() {
        if i > 0 { v(1fr) }
        b
      }
    })
    grid(columns: (1fr, 1fr), column-gutter: gutter, col((title,) + blocks.slice(0, k)), col(blocks.slice(k)))
  })
  pagebreak(weak: true)
  context {
    // 页边距和 book/exams.typ 里的 set page 一致
    let (_, hmax) = split((page.width - 2 * 1.9cm - gutter) / 2, 10pt)
    if hmax > (page.height - 1.7cm - 1.6cm) * 0.97 {
      set page(margin: (x: 1.9cm, top: 0.8cm, bottom: 1.1cm))
      body
    } else { body }
  }
}
