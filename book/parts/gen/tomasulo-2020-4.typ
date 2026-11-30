#import "/book/lib.typ": *

#step[各指令的时钟周期]
#table(columns: 6, stroke: 0.4pt, align: center + horizon,
  text(weight: "bold", "ROB"), text(weight: "bold", "指令"), text(weight: "bold", "流出"), text(weight: "bold", "执行"), text(weight: "bold", "写结果"), text(weight: "bold", "确认"),
  "1", "LD F0, 0(R1)", "1", "2–3", "4", "5",
  "2", "SUBD F4, F0, F2", "2", "5–6", "7", "8",
  "3", "MULTD F6, F4, F2", "3", "8–22", "23", "24",
  "4", "LD F8, 0(R2)", "4", "5–6", "8", "25",
  "5", "ADDD F10, F8, F6", "5", "24–25", "26", "27",
  "6", "DIVD F12, F10, F6", "6", "27–66", "67", "68",
  "7", "SD 0(R2), F12", "7", "68–69", "70", "71",
)
- SUBD 等 F0（LD F0 第 4 拍写结果），第 5 拍开始执行。
- MULTD 等 F4（SUBD 第 7 拍写结果），第 8 拍开始执行。
- LD F8 第 5 拍开始执行；第 7 拍 CDB 被程序中靠前的 SUBD 占用，推迟到第 8 拍写结果。
- ADDD 等 F8 和 F6，F6 第 23 拍才写结果，第 24 拍开始执行。
- DIVD 等 F10 和 F6，F10 第 26 拍才写结果，第 27 拍开始执行。
- SD 等 F12（DIVD 第 67 拍写结果），第 68 拍开始执行。
- LD F8 等前面的指令确认，推迟到第 25 拍确认。
#step[MULTD 到达确认时（第 23 拍结束时）的保留站]
#table(columns: 9, stroke: 0.4pt, align: center + horizon,
  text(weight: "bold", "Name"), text(weight: "bold", "Busy"), text(weight: "bold", "Op"), text(weight: "bold", "Vj"), text(weight: "bold", "Vk"), text(weight: "bold", "Qj"), text(weight: "bold", "Qk"), text(weight: "bold", "Dest"), text(weight: "bold", "A"),
  "Load1", "否", [], [], [], [], [], [], [],
  "Load2", "否", [], [], [], [], [], [], [],
  "Store1", "是", "SD", [], [], [], "#6", "#7", "0+Regs[R2]",
  "Store2", "否", [], [], [], [], [], [], [],
  "Add1", "否", [], [], [], [], [], [], [],
  "Add2", "是", "ADDD", "Mem[0+Regs[R2]]", "#3", [], [], "#5", [],
  "Mult1", "否", [], [], [], [], [], [], [],
  "Mult2", "是", "DIVD", [], "#3", "#5", [], "#6", [],
)
#step[重定序缓冲器]
#table(columns: 6, stroke: 0.4pt, align: center + horizon,
  text(weight: "bold", "Entry"), text(weight: "bold", "Busy"), text(weight: "bold", "Inst"), text(weight: "bold", "State"), text(weight: "bold", "Dest"), text(weight: "bold", "Value"),
  "1", "否", "LD F0, 0(R1)", "确认", "F0", "Mem[0+Regs[R1]]",
  "2", "否", "SUBD F4, F0, F2", "确认", "F4", "#1 − Regs[F2]",
  "3", "是", "MULTD F6, F4, F2", "写结果", "F6", "#2 × Regs[F2]",
  "4", "是", "LD F8, 0(R2)", "写结果", "F8", "Mem[0+Regs[R2]]",
  "5", "是", "ADDD F10, F8, F6", "流出", "F10", [],
  "6", "是", "DIVD F12, F10, F6", "流出", "F12", [],
  "7", "是", "SD 0(R2), F12", "流出", "Mem[0+Regs[R2]]", [],
)
#concl[MULTD 第 23 拍写结果、第 24 拍确认。LD F8 因 CDB 冲突第 8 拍才写结果。最后一条 SD 第 71 拍确认。]
