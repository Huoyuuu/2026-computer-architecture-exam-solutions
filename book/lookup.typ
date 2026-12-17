#import "/book/lib.typ": *
#import "detail-style.typ": *
#let clues = (
  "T01": "IF、ID、EX、MEM、WB，转发与停顿，画时空图",
  "T02": "哪一拍能读、何时写回，功能部件表，Qj、Rj",
  "T03": "寄存器换名，确认前后，Busy、State、精确异常",
  "T04": "最少展开几次，延迟表有两种规定，倒推最晚发射拍",
  "T05": "启动代码、排空代码，末地址、偏移量，追踪第几个元素",
  "T06": "固定时间或工作量，两槽发射，预测误罚与缺失开销",
  "T07": "均匀洗牌，争用同一输出线，主存和副本的值",
  "T08": "保留站行数，基址寄存器，原题条件有歧义",
  "1.1": "名词注释，任选，缩写，英文全称",
  "2.1": "高性能计算的意义、应用领域，典型并行应用",
  "2.2": "SMP、MPP、机群、DSM、CMP，异同点与访存模型",
  "2.3": "评价的必要性、层次、测试方法与指标",
  "2.4": "绝对与相对加速比，Amdahl，Gustafson，存储受限",
  "3.1": "矩阵乘法，工作负载 W，开销 h，保持效率不变",
  "4.1": "结构、数据、控制冒险，旁路，延迟分支",
  "4.2": "两条指令能否乱序执行，读写地址是否相同",
  "4.3": "Trace Scheduling，基本块、关键路径、补偿代码",
  "4.4": "分支猜错、撤销、恢复，顺序提交",
  "5.1": "循环内部和循环之间，变量、距离、数组下标，并行改写",
  "6.1": "四阶段各解决什么冲突，是否支持精确异常",
  "6.2": "保留站、CDB、换名，三阶段与四阶段的区别",
  "6.3": "MULTD 到达确认，填 ROB、保留站、寄存器状态",
  "6.4": "SAXPY，功能部件不流水，前几次迭代、平均周期",
  "7.1": "BTB、命中率、预测精度、固定延迟、静态预测",
  "7.2": "两位饱和计数器，历史位，分支序列，预测准确率",
  "8.1": "延迟表，消除 NOP，寄存器重命名，分支延迟槽",
  "8.2": "装入、稳定循环、排空，真相关是否消除，再次展开",
  "8.3": "循环展开和软件流水同题，双数组，两条 LD",
  "8.4": "SAXPY，单发射、双发射、长指令字，槽位利用率",
  "9.1": "Wormhole、虫孔、虚拟通道，循环等待，包冲突",
  "9.2": "32 个节点，按维路由，公共路径，流量和传输距离",
  "9.3": "Omega，置换、开关状态、输出端冲突、分批传输",
  "10.1": "多处理机副本，写无效、写更新，监听、目录",
  "10.2": "有效、保留、重写、无效，本地读写和总线命令",
  "10.3": "写回，独占与共享，状态转换图",
)
#let index-title(body) = {
  block(width: 100%, above: 0pt, below: 5pt,
    text(font: sans, size: 14pt, weight: "bold", body))
}
#index-title[按题干关键词查答案]
#context {
  let rows = ()
  for h in query(heading.where(level: 2)) {
    let id = section-no(h)
    let loc = h.location()
    rows += (link(loc, clues.at(id)), link(loc, if h.numbering == none {h.body.children.last()} else {h.body}),
      link(loc, strong(id)), link(loc, str(counter(page).at(loc).first())))
  }
  set table(inset: (x: 3pt, y: 6pt))
  set par(justify: false)
  three-line(columns: (1fr, 16em, 4em, 3em), align: (left, left, center, right),
    ([题目里出现的词], [题型], [答案号], [页]), ..rows)
}
#pagebreak()
#index-title[按试卷年份查答案]
#context {
  let targets = (:)
  let loc = none
  for q in query(<used-q>) {
    if not q.value.at("alias", default: false) {loc = q.location()}
    targets.insert(q.value.exam + "/" + q.value.no, loc)
  }
  let cells = ()
  for id in ("2023","2022","2020","2019","2018","2013","2012","2011","2010","2009","2008","2007","A","B") {
    let items = load-exam(id).items.filter(t => t.keys().contains("no"))
    let row = items.map(t => {
      let no = if id == "2013" and t.no == "5" {"5a"} else {t.no}
      let target = targets.at(id + "/" + t.no, default: none)
      if target == none {return [·]}
      link(target, align(center, stack(dir: ttb, spacing: 3pt, strong(no), str(counter(page).at(target).first()))))
    })
    cells.push(strong(id))
    cells.push(stack(dir: ltr, spacing: 0pt, ..row.map(c => box(width: 34pt, align(center, c)))))
  }
  set table(inset: (x: 3pt, y: 7pt), stroke: (_, y) => if calc.odd(y) { (bottom: 0.3pt + luma(155)) })
  three-line(columns: (4.4em, 1fr), align: center + horizon, ([年份], [题号（上行）　解析页码（下行）]), ..cells)
}
2013 年第 5 题　5a 推测执行　　5b 立方体路由
#step[计算题速写提纲]
#set table(inset: (x: 4pt, y: 5pt))
#three-line(columns: (9em,1fr), align: left, ([题型], [答题步骤]),
 [循环相关],[展开相邻两次迭代，按下标找同一元素。列出读写顺序、相关类型与距离，再写边界和并行循环。],
 [循环展开],[从最后一条 SD 倒推 LD 的最晚拍。给每份分配寄存器，合并地址增量，填延迟槽，核对间隔。],
 [软件流水],[按迭代编号排成对角线。补齐开头和末尾，调整结束地址，逐对核对跨迭代间隔。],
 [推测执行],[先填流出、执行、写结果和确认拍。圈出截取时刻，依次填保留站、ROB 和寄存器。],
 [分支预测],[分开算命中但预测错误、未命中两项损失，乘分支频率后加基本 CPI。用原 CPI 除以新 CPI。],
 [恒等效率],[固定效率，让工作量分别与每项开销同阶。消去问题规模，保留增长最快的一项。],
 [多播路由],[对源和目的地址做异或，按维翻位。流量按合并后的边数计，距离取最长路径。],
 [Cache 一致性],[逐次记录读写方、各副本状态、主存值和总线动作。遇到脏块，先找最新值所在的 Cache。])
#pagebreak()
