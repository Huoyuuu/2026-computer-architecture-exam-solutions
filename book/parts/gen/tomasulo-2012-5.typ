#import "/book/lib.typ": *

#step[各指令的时钟周期]
#table(columns: 6, stroke: 0.4pt, align: center + horizon,
  text(weight: "bold", "ROB"), text(weight: "bold", "指令"), text(weight: "bold", "流出"), text(weight: "bold", "执行"), text(weight: "bold", "写结果"), text(weight: "bold", "确认"),
  "1", "LD F0, 0(R1)", "1", "2–3", "4", "5",
  "2", "MULTD F4, F0, F2", "2", "5–19", "20", "21",
  "3", "LD F6, 0(R2)", "3", "4–5", "6", "22",
  "4", "ADDD F8, F6, F4", "4", "21–23", "24", "25",
  "5", "DIVD F10, F8, F6", "5", "25–74", "75", "76",
  "6", "SD F6, 0(R2)", "6", "7–8", "9", "77",
)
- MULTD 等 F0（LD F0 第 4 拍写结果），第 5 拍开始执行。
- ADDD 等 F6 和 F4，F4 第 20 拍才写结果，第 21 拍开始执行。
- DIVD 等 F8 和 F6，F8 第 24 拍才写结果，第 25 拍开始执行。
- LD F6、SD 等前面的指令确认，分别推迟到第 22、77 拍确认。
#step[MULTD 到达确认时（第 20 拍结束时）的重定序缓冲器]
#table(columns: 6, stroke: 0.4pt, align: center + horizon,
  text(weight: "bold", "序号"), text(weight: "bold", "Inst"), text(weight: "bold", "Busy"), text(weight: "bold", "State"), text(weight: "bold", "Dest"), text(weight: "bold", "Value"),
  "1", "LD F0, 0(R1)", "否", "确认", "F0", "Mem[0+Regs[R1]]",
  "2", "MULTD F4, F0, F2", "是", "写结果", "F4", "#1 × Regs[F2]",
  "3", "LD F6, 0(R2)", "是", "写结果", "F6", "Mem[0+Regs[R2]]",
  "4", "ADDD F8, F6, F4", "是", "流出", "F8", [],
  "5", "DIVD F10, F8, F6", "是", "流出", "F10", [],
  "6", "SD F6, 0(R2)", "是", "写结果", "Mem[0+Regs[R2]]", "#3",
)
#concl[MULTD 第 20 拍写结果、第 21 拍确认。最后一条 SD 第 77 拍确认。]
