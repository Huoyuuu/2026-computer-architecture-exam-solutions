#import "/book/lib.typ": *

#step[写出置换]
$p$：$0 -> 1$，$1 -> 6$，$6 -> 4$，$4 -> 7$，$7 -> 0$，$2 -> 5$，$5 -> 2$，$3 -> 3$。

#step[逐级路由]
开关从上到下编号 0 到 3。“上”“下”是该开关接通的输出端。

#three-line(
  columns: 6,
  ([源 $s_2 s_1 s_0$], [目的 $d_2 d_1 d_0$], [第 1 级], [第 2 级], [第 3 级], [经过的线路]),
  [0 (000)], [1 (001)], [开关 0 上], [开关 0 上], [开关 0 下], [000, 000, 001],
  [1 (001)], [6 (110)], [开关 1 下], [开关 3 下], [开关 3 上], [011, 111, 110],
  [2 (010)], [5 (101)], [开关 2 下], [开关 1 上], [开关 2 下], [101, 010, 101],
  [3 (011)], [3 (011)], [开关 3 上], [开关 2 下], [开关 1 下], [110, 101, 011],
  [4 (100)], [7 (111)], [开关 0 下], [开关 1 下], [开关 3 下], [001, 011, 111],
  [5 (101)], [2 (010)], [开关 1 上], [开关 2 下], [开关 1 上], [010, 101, 010],
  [6 (110)], [4 (100)], [开关 2 下], [开关 1 上], [开关 2 上], [101, 010, 100],
  [7 (111)], [0 (000)], [开关 3 上], [开关 2 上], [开关 0 上], [110, 100, 000],
)

#step[通过网络的情况]
#if detailed [实线从 0–3 号入口出发，虚线从 4–7 号入口出发。圆圈标出争用的输出端。] else [红圈是两条路径争用同一输出端的位置。]

#align(center, cetz.canvas({
  import cetz.draw: *
  let y(i) = -0.6 * i
  let shuf(i) = calc.rem(2 * i, 8) + calc.quo(i, 4)
  let p = (1, 6, 5, 3, 7, 2, 4, 0)
  let cols = if detailed { (black, luma(100), luma(65), black, luma(110), black, luma(80), luma(45)) } else { (blue, olive, orange, purple, teal, maroon, navy, green.darken(30%)) }
  for (x0, x1) in ((0.3, 1.5), (2.5, 4.5), (5.5, 7.5)) {
    for i in range(8) {
      line((x0, y(i)), (x1, y(shuf(i))), stroke: 0.4pt + luma(200))
    }
  }
  for k in range(3) {
    let xs = 2 + 3 * k
    content((xs, 0.6), text(size: 7.5pt)[第 #(k + 1) 级])
    for m in range(4) {
      rect((xs - 0.5, y(2 * m) + 0.25), (xs + 0.5, y(2 * m + 1) - 0.25), stroke: 0.6pt)
    }
  }
  for i in range(8) {
    content((0.2, y(i)), text(size: 7.5pt, str(i)), anchor: "east")
    content((9.1, y(i)), text(size: 7.5pt, str(i)), anchor: "west")
  }
  for s in range(8) {
    let d = p.at(s)
    let pts = ((0.3, y(s)),)
    let l = s
    for k in range(3) {
      let a = shuf(l)
      let o = a - calc.rem(a, 2) + calc.rem(calc.quo(d, calc.pow(2, 2 - k)), 2)
      let xs = 2 + 3 * k
      pts.push((xs - 0.5, y(a)))
      pts.push((xs + 0.5, y(o)))
      l = o
    }
    pts.push((9, y(d)))
    let style = if detailed and s >= 4 { (paint: cols.at(s), thickness: 0.9pt, dash: "dashed") } else { 0.9pt + cols.at(s) }
    line(..pts, stroke: style)
  }
  for (x, i) in ((2.5, 5), (2.5, 6), (5.5, 2), (5.5, 5),) {
    circle((x, y(i)), radius: 0.13, stroke: 1pt + (if detailed {black} else {red}))
  }
}))

#step[找阻塞]
- 第 1 级开关 2：$2 -> 5$ 和 $6 -> 4$ 都要下输出端（线路 101），阻塞。
- 第 1 级开关 3：$3 -> 3$ 和 $7 -> 0$ 都要上输出端（线路 110），阻塞。
- 第 2 级开关 1：$2 -> 5$ 和 $6 -> 4$ 都要上输出端（线路 010），阻塞。
- 第 2 级开关 2：$3 -> 3$ 和 $5 -> 2$ 都要下输出端（线路 101），阻塞。
- 第 3 级的输出就是目的端，各不相同，不会阻塞。

#concl[有阻塞。阻塞发生在第 1 级开关 2、开关 3 和 第 2 级开关 1、开关 2。分两次通过可以实现：第一次 $0 -> 1$、$1 -> 6$、$2 -> 5$、$4 -> 7$、$5 -> 2$、$7 -> 0$，第二次 $3 -> 3$、$6 -> 4$。]
