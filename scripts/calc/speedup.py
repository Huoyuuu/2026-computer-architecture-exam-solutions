"""2013-6 存储受限加速比：W(N) = 2N^3 + N^2，M(N) = 4N^2。

存储扩大 m 倍 -> 维数 M = sqrt(m) N -> G(m) = W(M)/W(N)，N 大时约 m^1.5。
程序核对书里的符号式，并生成验算段 book/parts/gen/speedup-2013-6.typ。
"""
from fractions import Fraction as F
from math import isqrt
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "book" / "parts" / "gen"

# 题目条件：A+B 做 N^2 次加法；D=(A+B)C 每个元素 N 次乘、N 次加；存 4 个矩阵
W_COEF = {3: 2, 2: 1}      # W(N) = sum c * N^p
MEM_COEF, MEM_POW = 4, 2   # M(N) = 4 N^2
CHECK = [(4, 100), (9, 50), (16, 1000), (25, 10)]  # 验算用的 (m, N)，m 取平方数使 M 为整数
SHOW = (4, 100)


def W(N):
    return sum(c * N**p for p, c in W_COEF.items())


def dim(m, N):
    """存储扩大 m 倍时的维数：MEM_COEF*M^2 = m*MEM_COEF*N^2。"""
    r = isqrt(m)
    assert r * r == m
    M = r * N
    assert MEM_COEF * M**MEM_POW == m * MEM_COEF * N**MEM_POW
    return M


def G_book(m, N):
    """书里化简后的式子 (2 m^1.5 N + m) / (2N + 1)。"""
    r = isqrt(m)
    return F(2 * m * r * N + m, 2 * N + 1)


def S_star(G, m, Ws, Wp):
    G = F(G)
    return (Ws + G * Wp) / (Ws + G * Wp / m)


def r3(x):
    n = (F(x) * 1000 + F(1, 2)).__floor__()
    return f"{n // 1000}.{n % 1000:03d}"


def selfcheck():
    top = max(W_COEF)
    for m, N in CHECK:
        M = dim(m, N)
        G = F(W(M), W(N))
        assert G == G_book(m, N)
        r = isqrt(m)
        assert abs(G - m * r) / (m * r) < F(1, N)  # 相对误差 < 1/N，N 大时趋于 m^1.5
        # 全部可并行时 S* = m；用近似 G=m^1.5 化简后分母为 m^0.5 Wp
        assert S_star(G, m, 0, 1) == m
        Ws, Wp = 3, 7
        assert S_star(m * r, m, Ws, Wp) == F(Ws + m * r * Wp, Ws + r * Wp)
    assert top == 3 and MEM_POW == 2  # 指数 1.5 = top / MEM_POW


def render():
    m, N = SHOW
    M = dim(m, N)
    G = F(W(M), W(N))
    r = isqrt(m)
    expo = F(max(W_COEF), MEM_POW)
    return ('#import "/book/lib.typ": *\n\n#verify[\n'
            f"取 $m = {m}$、$N = {N}$：$M = {M}$，$W({M}) = {W(M)}$，$W({N}) = {W(N)}$，"
            f"比值为 ${r3(G)}$；公式 $(2 times {m * r} times {N} + {m}) slash {2 * N + 1} = {r3(G_book(m, N))}$，"
            f"近似值 $m^{float(expo):g} = {m * r}$。\n\n"
            "#three-line(columns: 5, ([$m$], [$N$], [$M$], [$W(M) slash W(N)$], [$m^1.5$]),\n"
            + ",\n".join(f"  [{mm}], [{nn}], [{dim(mm, nn)}], [{r3(F(W(dim(mm, nn)), W(nn)))}], [{mm * isqrt(mm)}]"
                         for mm, nn in CHECK)
            + ")\n]\n")


def main():
    selfcheck()
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "speedup-2013-6.typ", "w", encoding="utf-8", newline="\n") as fh:
        fh.write(render())
    print("speedup: 1 file")


if __name__ == "__main__":
    main()
