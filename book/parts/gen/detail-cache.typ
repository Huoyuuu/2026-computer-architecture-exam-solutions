#import "/book/lib.typ": *

#import "/book/detail-style.typ": chart

#chart(5, ([操作], [Cache 1], [Cache 2], [主存], [总线动作]),
[P1 读得 0], [V(0)], [I], [0], [Read-blk],
[P2 读得 0], [V(0)], [V(0)], [0], [Read-blk],
[P1 写 1], [R(1)], [I], [1], [Write-inv，写通过],
[P1 写 2], [D(2)], [I], [1], [本地写],
[P2 读得 2], [V(2)], [V(2)], [2], [Read-blk，脏块写回],
[P2 写 3], [I], [R(3)], [3], [Write-inv，写通过])
