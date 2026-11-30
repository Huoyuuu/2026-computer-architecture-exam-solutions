#import "/book/lib.typ": *

#step[(1) 求 CPI]
$f = 30%$，$h = 95%$，$a = 90%$，$P_"错" = 5$，$P_"缺" = 3$。
$ "额外开销" &= f times [h times (1 - a) times P_"错" + (1 - h) times P_"缺"] \
    &= 0.3 times (0.95 times 0.1 times 5 + 0.05 times 3) \
    &= 0.3 times (0.475 + 0.15) = 0.3 times 0.625 = 0.1875 $
$ "CPI"_"BTB" = 1 + 0.1875 = 1.1875 approx 1.188 $

#step[(2) 与固定 2 拍延迟比较]
$ "CPI"_"固定" = 1 + 0.3 times 2 = 1.600 $
$ S = 1.6 / 1.1875 approx 1.347 $

#concl[CPI 为 1.188。目标缓冲的 CPI（1.188）比固定 2 拍延迟（1.600）小，执行速度快，加速比为 1.347。]
