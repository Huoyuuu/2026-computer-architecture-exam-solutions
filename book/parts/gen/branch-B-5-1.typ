#import "/book/lib.typ": *

$f = 20%$，$h = 95%$，$a = 90%$，$P_"错" = 4$，$P_"缺" = 3$。
$ "额外开销" &= f times [h times (1 - a) times P_"错" + (1 - h) times P_"缺"] \
    &= 0.2 times (0.95 times 0.1 times 4 + 0.05 times 3) \
    &= 0.2 times (0.38 + 0.15) = 0.2 times 0.53 = 0.106 $
$ "CPI"_"BTB" = 1 + 0.106 = 1.106 $

#concl[CPI 为 1.106。]
