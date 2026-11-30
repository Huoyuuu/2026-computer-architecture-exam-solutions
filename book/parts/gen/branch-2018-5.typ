#import "/book/lib.typ": *

#step[(1) 求 CPI]
$f = 15%$，$h = 90%$，$a = 95%$，$P_"错" = 4$，$P_"缺" = 2$。
$ "额外开销" &= f times [h times (1 - a) times P_"错" + (1 - h) times P_"缺"] \
    &= 0.15 times (0.9 times 0.05 times 4 + 0.1 times 2) \
    &= 0.15 times (0.18 + 0.2) = 0.15 times 0.38 = 0.057 $
$ "CPI"_"BTB" = 1 + 0.057 = 1.057 $

#step[(2) 与固定 2 拍延迟比较]
$ "CPI"_"固定" = 1 + 0.15 times 2 = 1.300 $
$ S = 1.3 / 1.057 approx 1.230 $

#concl[CPI 为 1.057。目标缓冲的 CPI（1.057）比固定 2 拍延迟（1.300）小，执行速度快，加速比为 1.230。]
