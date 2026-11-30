#import "/book/lib.typ": *

#step[1. 列出条件]
$W(s) = s^3$，$h(s, n) = s^2 n^(1/3) log n + n log n + s n^(0.5) log n$。

#step[2. 逐项求 $W$]
- 第一项：$s^3 = s^2 n^(1/3) log n$，得 $s = n^(1/3) log n$，所以 $W = s^3 = n (log n)^3$。
- 第二项：$W = n log n$（此时 $s = (n log n)^(1/3)$）。
- 第三项：$s^3 = s n^(0.5) log n$，得 $s^2 = n^(0.5) log n$，$s = n^(1/4) (log n)^(0.5)$，所以 $W = s^3 = n^(3/4) (log n)^(1.5)$。

#step[3. 取增长最快的一项]
$n (log n)^3 > n log n > n^(3/4) (log n)^(1.5)$。

#concl[$f_E (n) = O(n (log n)^3)$]
