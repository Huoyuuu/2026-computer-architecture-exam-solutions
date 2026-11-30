"""恒等效率函数：W(s) = s^k，h(s, n) 为若干项 s^a n^b (log n)^c。

每一项令 W 与它同阶解出 s，代回得到 W = n^p (log n)^q，取增长最快的一项
（先比 p，再比 q）。生成 book/parts/gen/iso-*.typ。
"""
from fractions import Fraction as F
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "book" / "parts" / "gen"
h = F(1, 2)

# 每项 (s 的幂, n 的幂, log n 的幂)
QUESTIONS = [
    dict(id="2023", no="3", k=3, terms=[(1, 2, 0), (0, 1, 1), (1, h, 1)]),
    dict(id="2022", no="3", k=3, terms=[(2, F(1, 3), 1), (0, 1, 1), (1, h, 1)]),
    dict(id="2020", no="7", k=3, terms=[(0, 2, 0), (0, 1, 1), (2, h, 0)]),
    dict(id="2013", no="7", k=3, terms=[(0, 2, 0), (0, 1, 1), (1, h, 0)]),
]


def ex(e):
    """指数写法：1 省略；分母为 2 写小数；其他写 a/b。"""
    e = F(e)
    if e == 1:
        return ""
    if e.denominator == 1:
        return f"^{e.numerator}"
    if e.denominator == 2:
        return f"^({float(e):g})"
    return f"^({e.numerator}/{e.denominator})"


def mono(a, b, c, var=True):
    """s^a n^b (log n)^c。"""
    out = []
    if a:
        out.append("s" + ex(a))
    if b:
        out.append("n" + ex(b))
    if c:
        out.append("log n" if c == 1 else f"(log n){ex(c)}")
    return " ".join(out) or "1"


def solve(k, term):
    """返回 (s 的 n 幂, s 的 log 幂, W 的 n 幂, W 的 log 幂)。"""
    a, b, c = map(F, term)
    assert a < k, "该项 s 的次数不低于 W，效率无法保持"
    r = k - a
    sb, sc = b / r, c / r
    return sb, sc, k * sb, k * sc


def line(k, term):
    a, b, c = map(F, term)
    sb, sc, wb, wc = solve(k, term)
    W = mono(0, wb, wc)
    if a == 0:
        rhs = mono(0, b, c)
        s = mono(0, sb, sc) if (b == 0 or c == 0) else f"({rhs})^(1/{k})"
        return f"$W = {W}$（此时 $s = {s}$）。"
    r = k - a
    t = f"$s^{k} = {mono(a, b, c)}$"
    if r == 1:
        return f"{t}，得 $s = {mono(0, sb, sc)}$，所以 $W = s^{k} = {W}$。"
    return (f"{t}，得 $s{ex(r)} = {mono(0, b, c)}$，$s = {mono(0, sb, sc)}$，"
            f"所以 $W = s^{k} = {W}$。")


NUM = "一二三四五六七八九"


def render(q):
    k, terms = q["k"], q["terms"]
    sols = [solve(k, t) for t in terms]
    order = sorted(range(len(terms)), key=lambda i: (sols[i][2], sols[i][3]), reverse=True)
    keys = [(sols[i][2], sols[i][3]) for i in order]
    assert len(set(keys)) == len(keys), "有两项同阶"
    best = mono(0, *keys[0])
    L = ['#import "/book/lib.typ": *', "",
         "#step[1. 列出条件]",
         f"$W(s) = s^{k}$，$h(s, n) = " + " + ".join(mono(*t) for t in terms)
         + "$。", "",
         "#step[2. 逐项求 $W$]"]
    for i, t in enumerate(terms):
        L.append(f"- 第{NUM[i]}项：{line(k, t)}")
    L += ["", "#step[3. 取增长最快的一项]",
          "$" + " > ".join(mono(0, *kk) for kk in keys) + "$。", "",
          f"#concl[$f_E (n) = O({best})$]"]
    return "\n".join(L) + "\n", keys[0]


def selfcheck():
    for q in QUESTIONS:
        k = q["k"]
        _, top = render(q)
        for t in q["terms"]:
            sb, sc, wb, wc = solve(k, t)
            a, b, c = map(F, t)
            # 代回：W(s) 与该项同阶，即 n、log n 指数都相等
            assert k * sb == a * sb + b and k * sc == a * sc + c
            # W 按最快项增长时，该项不会比 W 快
            assert (wb, wc) <= top


def main():
    selfcheck()
    OUT.mkdir(parents=True, exist_ok=True)
    for q in QUESTIONS:
        text, _ = render(q)
        with open(OUT / f"iso-{q['id']}-{q['no']}.typ", "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
    print(f"iso: {len(QUESTIONS)} files")


if __name__ == "__main__":
    main()
