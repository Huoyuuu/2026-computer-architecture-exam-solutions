#import "/book/lib.typ": *

#step[1. 求无条件转移的延迟]
设每条无条件转移的延迟为 $x$ 拍，原来（不用分支目标缓冲）CPI 为 1.1。
$ 1 + 5% times x = 1.1 quad => quad x = 2 $

#step[2. 命中和不命中的开销]
- 命中：延迟为 0。
- 不命中：延迟仍为 2 拍。

#step[3. 求 CPI]
$ "CPI" = 1 + 5% times (1 - 90%) times 2 = 1 + 0.05 times 0.1 times 2 = 1.010 $
$ S = 1.1 / 1.01 approx 1.089 $

#concl[CPI 为 1.010，比不用分支目标缓冲时（1.1）快，加速比为 1.089。]
