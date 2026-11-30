#import "/book/lib.typ": *

#step[(1) 求 CPI]
$f = 15%$，$h = 94%$，$a = 96%$，$P_"错" = 4$，$P_"缺" = 3$。
$ "额外开销" &= f times [h times (1 - a) times P_"错" + (1 - h) times P_"缺"] \
    &= 0.15 times (0.94 times 0.04 times 4 + 0.06 times 3) \
    &= 0.15 times (0.1504 + 0.18) = 0.15 times 0.3304 = 0.04956 $
$ "CPI"_"BTB" = 1 + 0.04956 = 1.04956 approx 1.050 $

#step[(2) 与固定 2 拍延迟比较]
$ "CPI"_"固定" = 1 + 0.15 times 2 = 1.300 $
$ S = 1.3 / 1.04956 approx 1.239 $

#concl[CPI 为 1.050。目标缓冲的 CPI（1.050）比固定 2 拍延迟（1.300）小，执行速度快，加速比为 1.239。]
