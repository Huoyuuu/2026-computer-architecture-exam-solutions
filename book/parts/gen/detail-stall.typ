#import "/book/lib.typ": *

#import "/book/detail-style.typ": chart

#chart(12, ([指令], [1], [2], [3], [4], [5], [6], [7], [8], [9], [10], [11]),
[LD R1,0(R2)], [IF], [ID], [EX], [MEM], [WB], [], [], [], [], [], [],
[ADD R3,R1,R4], [], [IF], [ID], [等], [等], [EX], [MEM], [WB], [], [], [],
[SUB R5,R3,R6], [], [], [], [], [IF], [ID], [等], [等], [EX], [MEM], [WB])
