#import "/book/lib.typ": *

#step[(1) 求 CPI]
$f = 15%$，$h = 90%$，$a = 90%$，$P_"错" = 4$，$P_"缺" = 3$。
$ "额外开销" &= f times [h times (1 - a) times P_"错" + (1 - h) times P_"缺"] \
    &= 0.15 times (0.9 times 0.1 times 4 + 0.1 times 3) \
    &= 0.15 times (0.36 + 0.3) = 0.15 times 0.66 = 0.099 $
$ "CPI"_"BTB" = 1 + 0.099 = 1.099 $

#step[(2) 与固定 2 拍延迟比较]
$ "CPI"_"固定" = 1 + 0.15 times 2 = 1.300 $
$ S = 1.3 / 1.099 approx 1.183 $

#concl[CPI 为 1.099。目标缓冲的 CPI（1.099）比固定 2 拍延迟（1.300）小，执行速度快，加速比为 1.183。]
