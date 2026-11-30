#import "/book/lib.typ": *

#verify[
#step[原循环的时序]
```
LOOP: LD    F0,0(R1)     ; 第 1 拍
      ADDD  F4,F0,F2     ; 第 4 拍  停顿 2 拍，等 LD 的 F0
      MULTD F6,F4,#8     ; 第 7 拍  停顿 2 拍，等 ADDD 的 F4
      SD    0(R1),F6     ; 第 11 拍  停顿 3 拍，等 MULTD 的 F6
      DADDI R1,R1,-8     ; 第 12 拍
      BNZ   R1,R2,LOOP   ; 第 13 拍
```
]

每次迭代 13 拍，其中停顿 7 拍。

#step[1. 分级]
共 4 级。循环体里 `SD` 取第 $i$ 次，`MULTD` 取第 $i+1$ 次，`ADDD` 取第 $i+2$ 次，`LD` 取第 $i+3$ 次。

#step[2. 装入代码]
```
      LD    F0,0(R1)     ; 第 1 次  第 1 拍
      ADDD  F4,F0,F2     ; 第 1 次  第 4 拍  停顿 2 拍，等 LD 的 F0
      LD    F0,-8(R1)    ; 第 2 次  第 5 拍
      MULTD F6,F4,#8     ; 第 1 次  第 7 拍  停顿 1 拍，等 ADDD 的 F4
      ADDD  F4,F0,F2     ; 第 2 次  第 8 拍
      LD    F0,-16(R1)   ; 第 3 次  第 9 拍
      DADDI R2,R2,24     ; 循环体少执行 3 次  第 10 拍
```
#step[3. 循环体]
```
LOOP: SD    0(R1),F6     ; 第 i 次  第 1 拍
      MULTD F6,F4,#8     ; 第 i+1 次  第 2 拍
      ADDD  F4,F0,F2     ; 第 i+2 次  第 3 拍
      LD    F0,-24(R1)   ; 第 i+3 次  第 4 拍
      DADDI R1,R1,-8     ; 第 5 拍
      BNZ   R1,R2,LOOP   ; 第 6 拍
```
循环体 6 条指令，每趟 6 拍，没有停顿。

#step[4. 排空代码]
```
      SD    0(R1),F6     ; 第 n-2 次  第 1 拍
      MULTD F6,F4,#8     ; 第 n-1 次  第 2 拍
      ADDD  F4,F0,F2     ; 第 n 次  第 3 拍
      SD    -8(R1),F6    ; 第 n-1 次  第 6 拍  停顿 2 拍，等 MULTD 的 F6
      MULTD F6,F4,#8     ; 第 n 次  第 7 拍
      SD    -16(R1),F6   ; 第 n 次  第 11 拍  停顿 3 拍，等 MULTD 的 F6
```
#verify[
#step[核对循环体里的相关间隔]
#three-line(
  columns: 4,
  ([相关], [位置], [隔开的指令], [要求延迟]),
  [LD → ADDD（F0）], [第 4 条 → 下一趟第 3 条], [4 条], [2],
  [ADDD → MULTD（F4）], [第 3 条 → 下一趟第 2 条], [4 条], [2],
  [MULTD → SD（F6）], [第 2 条 → 下一趟第 1 条], [4 条], [3],
)
]

#concl[每对真相关隔开的指令数都不少于要求的延迟，软件流水消除了循环体里的停顿，每次迭代 6 拍（原循环 13 拍），不需要再展开或调度。]
