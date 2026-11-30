#import "/book/lib.typ": *

#step[(1) 求 CPI]
$f = 15%$，$h = 90%$，$a = 90%$，$P_"错" = 5$，$P_"缺" = 4$。
$ "额外开销" &= f times [h times (1 - a) times P_"错" + (1 - h) times P_"缺"] \
    &= 0.15 times (0.9 times 0.1 times 5 + 0.1 times 4) \
    &= 0.15 times (0.45 + 0.4) = 0.15 times 0.85 = 0.1275 $
$ "CPI"_"BTB" = 1 + 0.1275 = 1.1275 approx 1.128 $

#step[(2) 与固定 3 拍延迟比较]
$ "CPI"_"固定" = 1 + 0.15 times 3 = 1.450 $
$ S = 1.45 / 1.1275 approx 1.286 $

#concl[CPI 为 1.128。目标缓冲的 CPI（1.128）比固定 3 拍延迟（1.450）小，执行速度快，加速比为 1.286。]
