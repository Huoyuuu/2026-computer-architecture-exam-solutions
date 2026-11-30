#import "/book/lib.typ": *

#step[各指令的时钟周期]
#table(columns: 6, stroke: 0.4pt, align: center + horizon,
  text(weight: "bold", "ROB"), text(weight: "bold", "指令"), text(weight: "bold", "流出"), text(weight: "bold", "执行"), text(weight: "bold", "写结果"), text(weight: "bold", "确认"),
  "1", "LD F0, 0(R1)", "1", "2–9", "10", "11",
  "2", "MULTD F2, F0, #3", "2", "11–22", "23", "24",
  "3", "LD F4, 0(R2)", "3", "4–7", "8", "25",
  "4", "ADDD F6, F4, F2", "4", "24–25", "26", "27",
  "5", "LD F8, 0(R3)", "9", "10–13", "14", "28",
  "6", "DIVDD F10, F8, F6", "10", "27–61", "62", "63",
  "7", "SD 0(R1), F10", "11", "63–66", "67", "68",
)
- MULTD 等 F0（LD F0 第 10 拍写结果），第 11 拍开始执行。
- ADDD 等 F4 和 F2，F2 第 23 拍才写结果，第 24 拍开始执行。
- DIVDD 等 F8 和 F6，F6 第 26 拍才写结果，第 27 拍开始执行。
- SD 等 F10（DIVDD 第 62 拍写结果），第 63 拍开始执行。
- LD F8 第 5 拍时 Load1、Load2 都被占着，等 Load2 的 LD F4 第 8 拍写结果后释放，推迟到第 9 拍流出；DIVDD、SD 跟着推到第 10、11 拍流出。
- LD F4、LD F8 等前面的指令确认，分别推迟到第 25、28 拍确认。
#step[MULTD 到达确认时（第 23 拍结束时）的保留站]
#table(columns: 9, stroke: 0.4pt, align: center + horizon,
  text(weight: "bold", "Name"), text(weight: "bold", "Busy"), text(weight: "bold", "Op"), text(weight: "bold", "Vj"), text(weight: "bold", "Vk"), text(weight: "bold", "Qj"), text(weight: "bold", "Qk"), text(weight: "bold", "Dest"), text(weight: "bold", "A"),
  "Load1", "否", [], [], [], [], [], [], [],
  "Load2", "否", [], [], [], [], [], [], [],
  "Store1", "是", "SD", [], [], [], "#6", "#7", "0+Regs[R1]（= 200）",
  "Store2", "否", [], [], [], [], [], [], [],
  "Add1", "是", "ADDD", "Mem[0+Regs[R2]]", "#2", [], [], "#4", [],
  "Add2", "否", [], [], [], [], [], [], [],
  "Mult1", "否", [], [], [], [], [], [], [],
  "Mult2", "是", "DIVDD", "Mem[0+Regs[R3]]", [], [], "#4", "#6", [],
)
#step[重定序缓冲器]
#table(columns: 6, stroke: 0.4pt, align: center + horizon,
  text(weight: "bold", "Entry"), text(weight: "bold", "Inst"), text(weight: "bold", "Busy"), text(weight: "bold", "State"), text(weight: "bold", "Dest"), text(weight: "bold", "Value"),
  "1", "LD F0, 0(R1)", "否", "确认", "F0", "Mem[0+Regs[R1]]（= Mem[200]）",
  "2", "MULTD F2, F0, #3", "是", "写结果", "F2", "#1 × 3",
  "3", "LD F4, 0(R2)", "是", "写结果", "F4", "Mem[0+Regs[R2]]",
  "4", "ADDD F6, F4, F2", "是", "流出", "F6", [],
  "5", "LD F8, 0(R3)", "是", "写结果", "F8", "Mem[0+Regs[R3]]",
  "6", "DIVDD F10, F8, F6", "是", "流出", "F10", [],
  "7", "SD 0(R1), F10", "是", "流出", "Mem[0+Regs[R1]]（= Mem[200]）", [],
)
#concl[MULTD 第 23 拍写结果、第 24 拍确认。load 保留站满，LD F8 推迟到第 9 拍流出。最后一条 SD 第 68 拍确认。]
