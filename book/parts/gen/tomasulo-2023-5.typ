#import "/book/lib.typ": *

#step[各指令的时钟周期]
#table(columns: 6, stroke: 0.4pt, align: center + horizon,
  text(weight: "bold", "ROB"), text(weight: "bold", "指令"), text(weight: "bold", "流出"), text(weight: "bold", "执行"), text(weight: "bold", "写结果"), text(weight: "bold", "确认"),
  "1", "LD F0, 0(R1)", "1", "2–9", "10", "11",
  "2", "LD F2, 50(R1)", "2", "3–6", "7", "12",
  "3", "SUBD F4, F0, F2", "3", "11–14", "15", "16",
  "4", "MULTD F6, F4, F2", "4", "16–30", "31", "32",
  "5", "LD F8, 0(R2)", "8", "9–12", "13", "33",
  "6", "ADDD F10, F8, F6", "9", "32–35", "36", "37",
  "7", "DIVD F12, F10, F6", "10", "37–78", "79", "80",
  "8", "SD 0(R2), F12", "11", "80–83", "84", "85",
)
- SUBD 等 F0 和 F2，F0 第 10 拍才写结果，第 11 拍开始执行。
- MULTD 等 F4 和 F2，F4 第 15 拍才写结果，第 16 拍开始执行。
- ADDD 等 F8 和 F6，F6 第 31 拍才写结果，第 32 拍开始执行。
- DIVD 等 F10 和 F6，F10 第 36 拍才写结果，第 37 拍开始执行。
- SD 等 F12（DIVD 第 79 拍写结果），第 80 拍开始执行。
- LD F8 第 5 拍时 Load1、Load2 都被占着，等 Load2 的 LD F2 第 7 拍写结果后释放，推迟到第 8 拍流出；ADDD、DIVD、SD 跟着推到第 9、10、11 拍流出。
- LD F2、LD F8 等前面的指令确认，分别推迟到第 12、33 拍确认。
#step[MULTD 到达确认时（第 31 拍结束时）的保留站]
#table(columns: 9, stroke: 0.4pt, align: center + horizon,
  text(weight: "bold", "Name"), text(weight: "bold", "Busy"), text(weight: "bold", "Op"), text(weight: "bold", "Vj"), text(weight: "bold", "Vk"), text(weight: "bold", "Qj"), text(weight: "bold", "Qk"), text(weight: "bold", "Dest"), text(weight: "bold", "A"),
  "Load1", "否", [], [], [], [], [], [], [],
  "Load2", "否", [], [], [], [], [], [], [],
  "Store1", "是", "SD", [], [], [], "#7", "#8", "0+Regs[R2]",
  "Store2", "否", [], [], [], [], [], [], [],
  "Add1", "否", [], [], [], [], [], [], [],
  "Add2", "是", "ADDD", "Mem[0+Regs[R2]]", "#4", [], [], "#6", [],
  "Add3", "否", [], [], [], [], [], [], [],
  "Mult1", "否", [], [], [], [], [], [], [],
  "Mult2", "是", "DIVD", [], "#4", "#6", [], "#7", [],
)
#step[重定序缓冲器]
#table(columns: 6, stroke: 0.4pt, align: center + horizon,
  text(weight: "bold", "Entry"), text(weight: "bold", "Busy"), text(weight: "bold", "Inst"), text(weight: "bold", "State"), text(weight: "bold", "Dest"), text(weight: "bold", "Value"),
  "1", "否", "LD F0, 0(R1)", "确认", "F0", "Mem[0+Regs[R1]]（= Mem[200]）",
  "2", "否", "LD F2, 50(R1)", "确认", "F2", "Mem[50+Regs[R1]]（= Mem[250]）",
  "3", "否", "SUBD F4, F0, F2", "确认", "F4", "#1 − #2",
  "4", "是", "MULTD F6, F4, F2", "写结果", "F6", "#3 × #2",
  "5", "是", "LD F8, 0(R2)", "写结果", "F8", "Mem[0+Regs[R2]]",
  "6", "是", "ADDD F10, F8, F6", "流出", "F10", [],
  "7", "是", "DIVD F12, F10, F6", "流出", "F12", [],
  "8", "是", "SD 0(R2), F12", "流出", "Mem[0+Regs[R2]]", [],
)
#concl[MULTD 第 31 拍写结果、第 32 拍确认。load 保留站满，LD F8 推迟到第 8 拍流出。最后一条 SD 第 85 拍确认。]
