#import "/book/lib.typ": *

#step[1. 分级]
共 5 级。循环体里 `SD` 取第 $i$ 次，`DIVD` 取第 $i+1$ 次，`MULTD` 取第 $i+2$ 次，`ADDD` 取第 $i+3$ 次，`LD` 取第 $i+4$ 次。

#step[2. 启动代码]
```
      LD    F0,0(R1)     ; 第 1 次  第 1 拍
      ADDD  F4,F0,F2     ; 第 1 次  第 2 拍
      LD    F0,-8(R1)    ; 第 2 次  第 3 拍
      MULTD F6,F4,#5     ; 第 1 次  第 4 拍
      ADDD  F4,F0,F2     ; 第 2 次  第 5 拍
      LD    F0,-16(R1)   ; 第 3 次  第 6 拍
      DIVD  F10,F6,F8    ; 第 1 次  第 7 拍
      MULTD F6,F4,#5     ; 第 2 次  第 8 拍
      ADDD  F4,F0,F2     ; 第 3 次  第 9 拍
      LD    F0,-24(R1)   ; 第 4 次  第 10 拍
      DADDI R2,R2,#32    ; 循环体少执行 4 次  第 11 拍
```
#step[3. 循环体]
```
LOOP: SD    F10,0(R1)    ; 第 i 次  第 1 拍
      DIVD  F10,F6,F8    ; 第 i+1 次  第 2 拍
      MULTD F6,F4,#5     ; 第 i+2 次  第 3 拍
      ADDD  F4,F0,F2     ; 第 i+3 次  第 4 拍
      LD    F0,-32(R1)   ; 第 i+4 次  第 5 拍
      DSUBI R1,R1,#8     ; 第 6 拍
      BNZ   R1,R2,LOOP   ; 第 7 拍
```
循环体 7 条指令，每趟 7 拍，没有停顿。

#step[4. 结束代码]
```
      SD    F10,0(R1)    ; 第 n-3 次  第 1 拍
      DIVD  F10,F6,F8    ; 第 n-2 次  第 2 拍
      MULTD F6,F4,#5     ; 第 n-1 次  第 3 拍
      ADDD  F4,F0,F2     ; 第 n 次  第 4 拍
      SD    F10,-8(R1)   ; 第 n-2 次  第 5 拍
      DIVD  F10,F6,F8    ; 第 n-1 次  第 6 拍
      MULTD F6,F4,#5     ; 第 n 次  第 7 拍
      SD    F10,-16(R1)  ; 第 n-1 次  第 8 拍
      DIVD  F10,F6,F8    ; 第 n 次  第 9 拍
      SD    F10,-24(R1)  ; 第 n 次  第 10 拍
```
#verify[
#step[核对循环体里的相关间隔]
#three-line(
  columns: 3,
  ([相关], [位置], [隔开的指令]),
  [LD → ADDD（F0）], [第 5 条 → 下一趟第 4 条], [5 条],
  [ADDD → MULTD（F4）], [第 4 条 → 下一趟第 3 条], [5 条],
  [MULTD → DIVD（F6）], [第 3 条 → 下一趟第 2 条], [5 条],
  [DIVD → SD（F10）], [第 2 条 → 下一趟第 1 条], [5 条],
)
]

#concl[循环体 7 条指令，每对真相关之间至少隔 5 条指令。各指令的延迟不超过 5 拍时没有停顿，每次迭代 7 拍。]
