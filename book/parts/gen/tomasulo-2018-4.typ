#import "/book/lib.typ": *

#step[各指令的时钟周期]
#table(columns: 6, stroke: 0.4pt, align: center + horizon,
  text(weight: "bold", "ROB"), text(weight: "bold", "指令"), text(weight: "bold", "流出"), text(weight: "bold", "执行"), text(weight: "bold", "写结果"), text(weight: "bold", "确认"),
  "1", "LD F0, 0(R1)", "1", "2–3", "4", "5",
  "2", "MULTD F4, F0, F2", "2", "5–14", "15", "16",
  "3", "LD F6, 0(R2)", "3", "4–5", "6", "17",
  "4", "ADDD F8, F6, F4", "4", "16–18", "19", "20",
  "5", "DIVD F10, F8, F6", "5", "20–64", "65", "66",
  "6", "SD F6, 0(R2)", "6", "7–8", "9", "67",
)
- MULTD 等 F0（LD F0 第 4 拍写结果），第 5 拍开始执行。
- ADDD 等 F6 和 F4，F4 第 15 拍才写结果，第 16 拍开始执行。
- DIVD 等 F8 和 F6，F8 第 19 拍才写结果，第 20 拍开始执行。
- LD F6、SD 等前面的指令确认，分别推迟到第 17、67 拍确认。
#step[MULTD 到达确认时（第 15 拍结束时）的保留站]
#table(columns: 9, stroke: 0.4pt, align: center + horizon,
  text(weight: "bold", "Name"), text(weight: "bold", "Busy"), text(weight: "bold", "Op"), text(weight: "bold", "Vj"), text(weight: "bold", "Vk"), text(weight: "bold", "Qj"), text(weight: "bold", "Qk"), text(weight: "bold", "Dest"), text(weight: "bold", "A"),
  "Load1", "否", [], [], [], [], [], [], [],
  "Load2", "否", [], [], [], [], [], [], [],
  "Store1", "否", [], [], [], [], [], [], [],
  "Store2", "否", [], [], [], [], [], [], [],
  "Add1", "是", "ADDD", "Mem[0+Regs[R2]]", "#2", [], [], "#4", [],
  "Add2", "否", [], [], [], [], [], [], [],
  "Mult1", "否", [], [], [], [], [], [], [],
  "Mult2", "是", "DIVD", [], "Mem[0+Regs[R2]]", "#4", [], "#5", [],
)
#step[重定序缓冲器]
#table(columns: 6, stroke: 0.4pt, align: center + horizon,
  text(weight: "bold", "Entry"), text(weight: "bold", "Busy"), text(weight: "bold", "Inst"), text(weight: "bold", "State"), text(weight: "bold", "Dest"), text(weight: "bold", "Value"),
  "1", "否", "LD F0, 0(R1)", "确认", "F0", "Mem[0+Regs[R1]]",
  "2", "是", "MULTD F4, F0, F2", "写结果", "F4", "#1 × Regs[F2]",
  "3", "是", "LD F6, 0(R2)", "写结果", "F6", "Mem[0+Regs[R2]]",
  "4", "是", "ADDD F8, F6, F4", "流出", "F8", [],
  "5", "是", "DIVD F10, F8, F6", "流出", "F10", [],
  "6", "是", "SD F6, 0(R2)", "写结果", "Mem[0+Regs[R2]]", "#3",
)
#concl[MULTD 第 15 拍写结果、第 16 拍确认。最后一条 SD 第 67 拍确认。]
