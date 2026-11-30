#import "/book/lib.typ": *
#show: conf.with(course: [高性能计算机体系结构#h(0.6em)历年试题参考解析])
#show heading.where(level: 2): it => { pred-counter.update(0); it }

#include "front.typ"
#include "parts/01-term.typ"
#include "parts/02-hpc.typ"
#include "parts/03-iso.typ"
#include "parts/04-ilp.typ"
#include "parts/05-dep.typ"
#include "parts/06-tomasulo.typ"
#include "parts/07-branch.typ"
#include "parts/08-unroll.typ"
#include "parts/09-net.typ"
#include "parts/10-cache.typ"
