#import "/book/lib.typ": *

#step[各指令的时钟周期]
#table(columns: 6, stroke: 0.4pt, align: center + horizon,
  text(weight: "bold", "ROB"), text(weight: "bold", "指令"), text(weight: "bold", "流出"), text(weight: "bold", "执行"), text(weight: "bold", "写结果"), text(weight: "bold", "确认"),
  "1", "LD F2, 0(R1)", "1", "2–3", "4", "5",
  "2", "MULTD F4, F2, F0", "2", "5–14", "15", "16",
  "3", "LD F6, 0(R2)", "3", "4–5", "6", "17",
  "4", "DIVD F8, F6, F10", "4", "7–46", "47", "48",
  "5", "ADDD F6, F4, F8", "5", "48–50", "51", "52",
  "6", "SD 0(R2), F6", "6", "52–53", "54", "55",
  "7", "DADDI R1, R1, 8", "7", "8", "9", "56",
  "8", "DADDI R2, R2, 8", "8", "9", "10", "57",
  "9", "BNZ R3, R1, LOOP", "9", "10", "—", "58",
  "10", "LD F2, 0(R1)（第 2 次）", "10", "11–12", "13", "59",
)
- MULTD 等 F2（LD F2 第 4 拍写结果），第 5 拍开始执行。
- DIVD 等 F6（LD F6 第 6 拍写结果），第 7 拍开始执行。
- ADDD 等 F4 和 F8，F8 第 47 拍才写结果，第 48 拍开始执行。
- SD 等 F6（ADDD 第 51 拍写结果），第 52 拍开始执行。
- LD F6、DADDI R1、DADDI R2、第 2 次循环的 LD F2 等前面的指令确认，分别推迟到第 17、56、57、59 拍确认。
- 第 2 次循环的 MULTD 第 11 拍时 Mult1、Mult2 都被占着，等 Mult1 的第 1 次循环的 MULTD 第 15 拍写结果后释放，推迟到第 16 拍流出。
#step[MULTD 写结果时（第 15 拍结束时）的保留站]
#table(columns: 9, stroke: 0.4pt, align: center + horizon,
  text(weight: "bold", "Name"), text(weight: "bold", "Busy"), text(weight: "bold", "Op"), text(weight: "bold", "Vj"), text(weight: "bold", "Vk"), text(weight: "bold", "Qj"), text(weight: "bold", "Qk"), text(weight: "bold", "Dest"), text(weight: "bold", "A"),
  "Load1–Load5", "否", [], [], [], [], [], [], [],
  "Store1", "是", "SD", [], [], [], "#5", "#6", "0+Regs[R2]",
  "Store2–Store5", "否", [], [], [], [], [], [], [],
  "Add1", "是", "ADDD", "#2", [], [], "#4", "#5", [],
  "Add2", "否", [], [], [], [], [], [], [],
  "Add3", "否", [], [], [], [], [], [], [],
  "Mult1", "否", [], [], [], [], [], [], [],
  "Mult2", "是", "DIVD", "Mem[0+Regs[R2]]", "Regs[F10]", [], [], "#4", [],
)
Regs\[R1\]、Regs\[R2\] 是进入循环时的值。
#step[重定序缓冲器]
#table(columns: 6, stroke: 0.4pt, align: center + horizon,
  text(weight: "bold", "Entry"), text(weight: "bold", "Busy"), text(weight: "bold", "Inst"), text(weight: "bold", "State"), text(weight: "bold", "Dest"), text(weight: "bold", "Value"),
  "1", "否", "LD F2, 0(R1)", "确认", "F2", "Mem[0+Regs[R1]]",
  "2", "是", "MULTD F4, F2, F0", "写结果", "F4", "#1 × Regs[F0]",
  "3", "是", "LD F6, 0(R2)", "写结果", "F6", "Mem[0+Regs[R2]]",
  "4", "是", "DIVD F8, F6, F10", "执行", "F8", [],
  "5", "是", "ADDD F6, F4, F8", "流出", "F6", [],
  "6", "是", "SD 0(R2), F6", "流出", "Mem[0+Regs[R2]]", [],
  "7", "是", "DADDI R1, R1, 8", "写结果", "R1", "Regs[R1] + 8",
  "8", "是", "DADDI R2, R2, 8", "写结果", "R2", "Regs[R2] + 8",
  "9", "是", "BNZ R3, R1, LOOP", "执行", [], [],
  "10", "是", "LD F2, 0(R1)", "写结果", "F2", "Mem[8+Regs[R1]]",
)
#step[浮点寄存器状态]
#table(columns: 7, stroke: 0.4pt, align: center + horizon,
  text(weight: "bold", []), text(weight: "bold", "F0"), text(weight: "bold", "F2"), text(weight: "bold", "F4"), text(weight: "bold", "F6"), text(weight: "bold", "F8"), text(weight: "bold", "F10"),
  "ROB 项", [], "10", "2", "5", "4", [],
  "Busy", "否", "是", "是", "是", "是", "否",
)
F6 先后被第 3 项和第 5 项写，记 5。
#concl[MULTD 第 15 拍写结果、第 16 拍确认。到第 15 拍为止共流出 10 条指令。]
