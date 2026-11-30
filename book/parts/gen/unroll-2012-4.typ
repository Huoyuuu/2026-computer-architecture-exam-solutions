#import "/book/lib.typ": *

#step[1. 原循环每次迭代 10 拍，其中 5 拍停顿]

#verify[
```
Loop: LD    F0,0(R1)     ; 1
      停顿 1 拍          ; 2     等 F0（LOAD 到浮点计算 1）
      ADDD  F4,F0,F2     ; 3
      停顿 2 拍          ; 4–5   等 F4（浮点计算到 Store 2）
      SD    F4,0(R1)     ; 6
      DADDI R1,R1,#-8    ; 7
      停顿 1 拍          ; 8     等 R1（整数指令到分支 1）
      BNZ   R1,R2,LOOP   ; 9
      停顿 1 拍          ; 10    延迟槽空
```
]

#step[2. 只调度不展开还剩 1 拍停顿]

#verify[
```
Loop: LD    F0,0(R1)     ; 1
      DADDI R1,R1,#-8    ; 2
      ADDD  F4,F0,F2     ; 3
      BNZ   R1,R2,LOOP   ; 4
      停顿 1 拍          ; 5     等 F4（浮点计算到 Store 2）
      SD    F4,8(R1)     ; 6
```

ADDD 和 SD 之间要隔 2 拍，能放进去的只有 BNZ 一 条，所以要展开。
]

#step[3. 至少展开成 2 份（展开 1 次）]

#verify[
只有 1 份时共 5 条指令：BNZ 在第 4 拍，第 5 拍是延迟槽。SD 最晚在第 5 拍，它的 ADDD 最晚在第 2 拍，LD 最晚在第 0 拍，排不下。
]

第 1 份用 F0、F4，第 2 份用 F6、F8；DADDI 的增量改成 -16。

#step[4. 展开成 2 份并调度]

```
Loop: LD    F0,0(R1)     ; 1   第 1 份
      LD    F6,-8(R1)    ; 2   第 2 份
      ADDD  F4,F0,F2     ; 3   第 1 份
      ADDD  F8,F6,F2     ; 4   第 2 份
      DADDI R1,R1,#-16   ; 5
      SD    F4,16(R1)    ; 6   第 1 份（R1 已减 16）
      BNZ   R1,R2,LOOP   ; 7
      SD    F8,8(R1)     ; 8   第 2 份（延迟槽）
```

#verify[
每对相关隔开的拍数：

#three-line(
  columns: 4,
  ([相关], [发射拍], [隔开的拍数], [要求停顿]),
  [LD → ADDD（F0）], [1→3、2→4], [1、1], [1],
  [ADDD → SD（F4）], [3→6、4→8], [2、3], [2],
  [DADDI → BNZ], [5→7], [1], [1],
)
]

#concl[展开成 2 份，循环体 8 拍算 2 个元素，每个元素平均 4 拍（原来 10 拍），没有停顿。]
