#import "/book/lib.typ": *

#step[(1) 第一次循环]
#table(columns: 5, stroke: 0.4pt, align: center + horizon,
  text(weight: "bold", "指令"), text(weight: "bold", "流出"), text(weight: "bold", "执行"), text(weight: "bold", "写结果"), text(weight: "bold", "停顿"),
  "LD F2, 0(R1)", "1", "2–3", "4", "0",
  "MULTD F4, F2, F0", "2", "5–11", "12", "2",
  "LD F6, 0(R2)", "3", "4–5", "6", "0",
  "ADDD F6, F4, F6", "4", "13–16", "17", "8",
  "SD 0(R2), F6", "5", "18–19", "—", "12",
  "DADDI R1, R1, 8", "6", "7", "8", "0",
  "DADDI R2, R2, 8", "7", "8", "9", "0",
  "DSGTUI R3, R1, DONE", "8", "9", "10", "0",
  "BEQZ R3, LOOP", "9", "11", "—", "1",
)
- MULTD 等 F2（LD F2 第 4 拍写结果），第 5 拍开始执行。
- ADDD 等 F4 和 F6，F4 第 12 拍才写结果，第 13 拍开始执行。
- SD 等 F6（ADDD 第 17 拍写结果），第 18 拍开始执行。
- BEQZ 等 R3（DSGTUI 第 10 拍写结果），第 11 拍开始执行。
第一次循环从第 1 拍到第 19 拍 SD 执行完，共 19 拍。
#verify[
连续模拟 6 次循环，每次循环最后一条指令完成的拍数是 19、28、37、46、55、64，相邻两次相差 9、9、9、9、9 拍。部件都流水，一次循环 9 条指令，每拍流出一条，至少 9 拍，和模拟结果一致。
]
#concl[第一次循环用 19 个时钟周期；稳定后每执行一次循环需要 9 个时钟周期。]
#step[(2) DSGTUI 写结果时（第 10 拍结束时）的状态]
第 10 拍第 2 次循环的 LD 也流出了。Regs\[R1\]、Regs\[R2\] 指进入循环时的值。

指令状态：
#table(columns: 4, stroke: 0.4pt, align: center + horizon,
  text(weight: "bold", "指令"), text(weight: "bold", "流出"), text(weight: "bold", "执行"), text(weight: "bold", "写结果"),
  "LD F2, 0(R1)", "1", "2–3", "4",
  "MULTD F4, F2, F0", "2", "5 起，执行中", [],
  "LD F6, 0(R2)", "3", "4–5", "6",
  "ADDD F6, F4, F6", "4", [], [],
  "SD 0(R2), F6", "5", [], [],
  "DADDI R1, R1, 8", "6", "7", "8",
  "DADDI R2, R2, 8", "7", "8", "9",
  "DSGTUI R3, R1, DONE", "8", "9", "10",
  "BEQZ R3, LOOP", "9", [], [],
  "LD F2, 0(R1)（第 2 次）", "10", [], [],
)
保留站：
#table(columns: 7, stroke: 0.4pt, align: center + horizon,
  text(weight: "bold", "Name"), text(weight: "bold", "Busy"), text(weight: "bold", "Op"), text(weight: "bold", "Vj"), text(weight: "bold", "Vk"), text(weight: "bold", "Qj"), text(weight: "bold", "Qk"),
  "Add1", "是", "ADDD", [], "Mem[0+Regs[R2]]", "Mult1", [],
  "Add2", "否", [], [], [], [], [],
  "Add3", "否", [], [], [], [], [],
  "Mult1", "是", "MULTD", "Mem[0+Regs[R1]]", "Regs[F0]", [], [],
  "Mult2", "否", [], [], [], [], [],
)
load 和 store 缓冲：
#table(columns: 4, stroke: 0.4pt, align: center + horizon,
  text(weight: "bold", "Name"), text(weight: "bold", "Busy"), text(weight: "bold", "Address"), text(weight: "bold", "Qi"),
  "Load1", "是", "8+Regs[R1]", [],
  "Load2", "否", [], [],
  "Load3", "否", [], [],
  "Store1", "是", "0+Regs[R2]", "Add1",
  "Store2", "否", [], [],
  "Store3", "否", [], [],
)
寄存器状态：
#table(columns: 5, stroke: 0.4pt, align: center + horizon,
  text(weight: "bold", []), text(weight: "bold", "F0"), text(weight: "bold", "F2"), text(weight: "bold", "F4"), text(weight: "bold", "F6"),
  "Qi", [], "Load1", "Mult1", "Add1",
)
