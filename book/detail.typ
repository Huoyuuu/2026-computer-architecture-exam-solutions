#import "/book/lib.typ": *
#import "detail-style.typ": *
#assert(detailed, message: "编译详解版请加 --input detail=1")
#set document(title: "高性能计算机体系结构 · 历年真题详解")
#show: conf.with(course: [高性能计算机体系结构　历年真题详解])
#show heading.where(level: 2): it => { pred-counter.update(0); it }
#set page(header: running-head(), footer: running-foot())
#show raw.where(block: true): it => block(breakable: false, it)
#include "lookup.typ"
#include "lessons.typ"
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
