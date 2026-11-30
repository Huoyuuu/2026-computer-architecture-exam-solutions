#import "/book/lib.typ": *

#step[各指令的时钟周期]
#table(columns: 6, stroke: 0.4pt, align: center + horizon,
  text(weight: "bold", "ROB"), text(weight: "bold", "指令"), text(weight: "bold", "流出"), text(weight: "bold", "执行"), text(weight: "bold", "写结果"), text(weight: "bold", "确认"),
  "1", "L.D F0, 0(R1)", "1", "2–3", "4", "5",
  "2", "ADD.D F2, F0, #12", "2", "5–7", "8", "9",
  "3", "MUL.D F4, F0, F2", "3", "9–23", "24", "25",
  "4", "L.D F6, 0(R2)", "4", "5–6", "7", "26",
  "5", "ADD.D F8, F6, F4", "5", "25–27", "28", "29",
  "6", "DIV.D F10, F8, F6", "6", "29–78", "79", "80",
  "7", "S.D 0(R2), F6", "7", "8–9", "10", "81",
)
- ADD.D F2 等 F0（L.D F0 第 4 拍写结果），第 5 拍开始执行。
- MUL.D 等 F0 和 F2，F2 第 8 拍才写结果，第 9 拍开始执行。
- ADD.D F8 等 F6 和 F4，F4 第 24 拍才写结果，第 25 拍开始执行。
- DIV.D 等 F8 和 F6，F8 第 28 拍才写结果，第 29 拍开始执行。
- L.D F6、S.D 等前面的指令确认，分别推迟到第 26、81 拍确认。
#step[MUL.D 到达确认时（第 24 拍结束时）的保留站]
#table(columns: 9, stroke: 0.4pt, align: center + horizon,
  text(weight: "bold", "Name"), text(weight: "bold", "Busy"), text(weight: "bold", "OP"), text(weight: "bold", "Vj"), text(weight: "bold", "Vk"), text(weight: "bold", "Qj"), text(weight: "bold", "Qk"), text(weight: "bold", "Dest"), text(weight: "bold", "A"),
  "Load1", "否", [], [], [], [], [], [], [],
  "Load2", "否", [], [], [], [], [], [], [],
  "Add1", "否", [], [], [], [], [], [], [],
  "Add2", "是", "ADD.D", "Mem[0+Regs[R2]]", "#3", [], [], "#5", [],
  "Add3", "否", [], [], [], [], [], [], [],
  "Mult1", "否", [], [], [], [], [], [], [],
  "Mult2", "是", "DIV.D", [], "Mem[0+Regs[R2]]", "#5", [], "#6", [],
  "Store1", "否", [], [], [], [], [], [], [],
  "Store2", "否", [], [], [], [], [], [], [],
)
#step[重定序缓冲器]
#table(columns: 6, stroke: 0.4pt, align: center + horizon,
  text(weight: "bold", "Entry"), text(weight: "bold", "Inst"), text(weight: "bold", "Busy"), text(weight: "bold", "State"), text(weight: "bold", "Dest"), text(weight: "bold", "Value"),
  "1", "L.D F0, 0(R1)", "否", "确认", "F0", "Mem[0+Regs[R1]]",
  "2", "ADD.D F2, F0, #12", "否", "确认", "F2", "#1 + 12",
  "3", "MUL.D F4, F0, F2", "是", "写结果", "F4", "#1 × #2",
  "4", "L.D F6, 0(R2)", "是", "写结果", "F6", "Mem[0+Regs[R2]]",
  "5", "ADD.D F8, F6, F4", "是", "流出", "F8", [],
  "6", "DIV.D F10, F8, F6", "是", "流出", "F10", [],
  "7", "S.D 0(R2), F6", "是", "写结果", "Mem[0+Regs[R2]]", "#4",
)
#concl[MUL.D 第 24 拍写结果、第 25 拍确认。最后一条 S.D 第 81 拍确认。]
