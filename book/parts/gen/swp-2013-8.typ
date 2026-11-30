#import "/book/lib.typ": *

#verify[
#step[原循环的时序]
```
LOOP: LD    F0,0(R1)     ; 第 1 拍
      MULTD F4,F0,F2     ; 第 3 拍  停顿 1 拍，等 LD F0 的 F0
      LD    F6,0(R2)     ; 第 4 拍
      ADDD  F8,F4,F6     ; 第 8 拍  停顿 3 拍，等 MULTD 的 F4
      SD    0(R1),F8     ; 第 11 拍  停顿 2 拍，等 ADDD 的 F8
      DADDI R2,R2,-8     ; 第 12 拍
      DADDI R1,R1,-8     ; 第 13 拍
      BNZ   R1,R3,LOOP   ; 第 14 拍
```
]

每次迭代 14 拍，其中停顿 6 拍。

#step[1. 分级]
共 3 级。循环体里 `LD F6` 取第 $i$ 次，`ADDD` 取第 $i$ 次，`MULTD` 取第 $i+1$ 次，`LD F0` 取第 $i+2$ 次，`SD` 取第 $i$ 次。

#step[2. 装入代码]
```
      LD    F0,0(R1)     ; 第 1 次  第 1 拍
      MULTD F4,F0,F2     ; 第 1 次  第 3 拍  停顿 1 拍，等 LD F0 的 F0
      LD    F0,-8(R1)    ; 第 2 次  第 4 拍
      DADDI R3,R3,16     ; 循环体少执行 2 次  第 5 拍
```
#step[3. 循环体]
```
LOOP: LD    F6,0(R2)     ; 第 i 次  第 1 拍
      DADDI R2,R2,-8     ; 第 2 拍
      ADDD  F8,F4,F6     ; 第 i 次  第 3 拍
      MULTD F4,F0,F2     ; 第 i+1 次  第 4 拍
      LD    F0,-16(R1)   ; 第 i+2 次  第 5 拍
      SD    0(R1),F8     ; 第 i 次  第 6 拍
      DADDI R1,R1,-8     ; 第 7 拍
      BNZ   R1,R3,LOOP   ; 第 8 拍
```
循环体 8 条指令，每趟 8 拍，没有停顿。

#step[4. 排空代码]
```
      LD    F6,0(R2)     ; 第 n-1 次  第 1 拍
      ADDD  F8,F4,F6     ; 第 n-1 次  第 3 拍  停顿 1 拍，等 LD F6 的 F6
      MULTD F4,F0,F2     ; 第 n 次  第 4 拍
      SD    0(R1),F8     ; 第 n-1 次  第 6 拍  停顿 1 拍，等 ADDD 的 F8
      LD    F6,-8(R2)    ; 第 n 次  第 7 拍
      ADDD  F8,F4,F6     ; 第 n 次  第 9 拍  停顿 1 拍，等 MULTD 的 F4
      SD    -8(R1),F8    ; 第 n 次  第 12 拍  停顿 2 拍，等 ADDD 的 F8
```
#verify[
#step[核对循环体里的相关间隔]
#three-line(
  columns: 4,
  ([相关], [位置], [隔开的指令], [要求延迟]),
  [LD F0 → MULTD（F0）], [第 5 条 → 下一趟第 4 条], [6 条], [1],
  [MULTD → ADDD（F4）], [第 4 条 → 下一趟第 3 条], [6 条], [4],
  [LD F6 → ADDD（F6）], [第 1 条 → 第 3 条], [1 条], [1],
  [ADDD → SD（F8）], [第 3 条 → 第 6 条], [2 条], [2],
)
]

#concl[每对真相关隔开的指令数都不少于要求的延迟，循环体每次迭代 8 拍，没有停顿（原循环 14 拍）。数据相关本身还在，只是不再引起停顿。]
