"""分支预测计算题：额外开销、CPI、加速比，生成 book/parts/gen/branch-*.typ。

方案种类：
  btb   ：分支目标缓冲，额外开销 = f * [h*(1-a)*P错 + (1-h)*P缺]
  pred  ：只有预测器，额外开销 = f * (1-a) * P错
  uncond：无条件转移进缓冲，命中延迟 0，不命中延迟 x；x 由原 CPI 反推
固定延迟方案：CPI = 1 + f*d。加速比 = 对比方案 CPI / 本方案 CPI。
"""
from fractions import Fraction as F
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "book" / "parts" / "gen"

P = lambda s: F(s) / 100  # 百分数

QUESTIONS = [
    dict(id="2023", no="6", f=P(15), fixed=3,
         schemes=[dict(kind="btb", h=P(90), a=P(95), Pw=5, Pm=4)],
         parts=[("cpi", "(1) 求 CPI"), ("cmp", "(2) 与固定 3 拍延迟比较")]),
    dict(id="2022", no="6", f=P(15), fixed=2,
         schemes=[dict(kind="btb", name="方案一（BTB）", sub="1", h=P(90), a=P(94), Pw=4, Pm=4),
                  dict(kind="pred", name="方案二（静态预测）", sub="2", a=P(80), Pw=4)],
         parts=[("cpi", "(1) 两种方案的 CPI"), ("cmp", "(2) 相对固定 2 拍延迟的加速比")]),
    dict(id="2020", no="5", f=P(15), fixed=3,
         schemes=[dict(kind="btb", h=P(90), a=P(90), Pw=5, Pm=4)],
         parts=[("cpi", "(1) 求 CPI"), ("cmp", "(2) 与固定 3 拍延迟比较")]),
    dict(id="2019", no="4", f=P(15), fixed=2,
         schemes=[dict(kind="btb", h=P(94), a=P(96), Pw=4, Pm=3)],
         parts=[("cpi", "(1) 求 CPI"), ("cmp", "(2) 与固定 2 拍延迟比较")]),
    dict(id="2018", no="5", f=P(15), fixed=2,
         schemes=[dict(kind="btb", h=P(90), a=P(95), Pw=4, Pm=2)],
         parts=[("cpi", "(1) 求 CPI"), ("cmp", "(2) 与固定 2 拍延迟比较")]),
    dict(id="2011", no="5(1)", f=P(15), fixed=None,
         schemes=[dict(kind="btb", name="分支目标缓冲器方案", sub="BTB", h=P(95), a=P(92), Pw=3, Pm=4),
                  dict(kind="pred", name="相关预测器方案", sub="相关", a=P(97), Pw=5)],
         parts=[("cpi-each", None)]),
    dict(id="2011", no="5(2)", f=P(15), fixed=2,
         schemes=[dict(kind="btb", name="分支目标缓冲器", sub="BTB", h=P(95), a=P(92), Pw=3, Pm=4),
                  dict(kind="pred", name="相关预测器", sub="相关", a=P(97), Pw=5)],
         parts=[("fixed", "固定 2 拍延迟的 CPI"), ("speedup", "加速比")]),
    dict(id="2010", no="5", f=P(15), fixed=2,
         schemes=[dict(kind="btb", h=P(95), a=P(90), Pw=4, Pm=3)],
         parts=[("cpi", "(1) 求 CPI"), ("cmp", "(2) 与固定 2 拍延迟比较")]),
    dict(id="2009", no="4", f=P(30), fixed=2,
         schemes=[dict(kind="btb", h=P(95), a=P(90), Pw=5, Pm=3)],
         parts=[("cpi", "(1) 求 CPI"), ("cmp", "(2) 与固定 2 拍延迟比较")]),
    dict(id="2007", no="5", f=P(15), fixed=2,
         schemes=[dict(kind="btb", h=P(90), a=P(90), Pw=4, Pm=3)],
         parts=[("cpi", "(1) 求 CPI"), ("cmp", "(2) 与固定 2 拍延迟比较")]),
    dict(id="B", no="5(1)", f=P(20), fixed=None,
         schemes=[dict(kind="btb", h=P(95), a=P(90), Pw=4, Pm=3)],
         parts=[("cpi", None)]),
    dict(id="B", no="5(2)", f=P(20), fixed=2,
         schemes=[dict(kind="btb", h=P(95), a=P(90), Pw=4, Pm=3)],
         parts=[("cmp", None)]),
    dict(id="A", no="6", f=P(5), fixed=None,
         schemes=[dict(kind="uncond", h=P(90), cpi0=F("1.1"))],
         parts=[("uncond", None)]),
]


# ---------- 数字格式 ----------
def terminating(x):
    d = x.denominator
    for p in (2, 5):
        while d % p == 0:
            d //= p
    return d == 1


def dec(x):
    """精确小数（有限小数），去掉末尾 0。"""
    assert terminating(x)
    sign = "-" if x < 0 else ""
    x = abs(x)
    k = 0
    while (x * 10**k).denominator != 1:
        k += 1
    n = x.numerator * 10**k // x.denominator
    s = str(n).rjust(k + 1, "0")
    s = s[:-k] + "." + s[-k:] if k else s
    return sign + s


def r3(x):
    """四舍五入到三位小数（字符串，补足三位）。"""
    n = (x * 1000 + F(1, 2)).__floor__()
    return f"{n // 1000}.{n % 1000:03d}"


def val(x):
    """完整写出：能精确写的写精确值，三位以内直接补零，否则加 approx 三位。"""
    if terminating(x):
        s = dec(x)
        if F(r3(x)) == x:
            return r3(x)
        return f"{s} approx {r3(x)}"
    return f"approx {r3(x)}"


def short(x):
    """进入下一步计算时的写法：有限小数原样，否则三位近似。"""
    return dec(x) if terminating(x) else r3(x)


def pct(x):
    return dec(x * 100) + "%"


# ---------- 计算 ----------
def overhead(f, s):
    if s["kind"] == "btb":
        return f * (s["h"] * (1 - s["a"]) * s["Pw"] + (1 - s["h"]) * s["Pm"])
    if s["kind"] == "pred":
        return f * (1 - s["a"]) * s["Pw"]
    if s["kind"] == "uncond":
        return f * (1 - s["h"]) * uncond_delay(f, s)
    raise ValueError(s["kind"])


def uncond_delay(f, s):
    return (s["cpi0"] - 1) / f


def sub(s, base):
    return f"{base}_\"{s['sub']}\"" if s.get("sub") else base


# ---------- 生成 ----------
def lines_overhead(f, s, many):
    oh = overhead(f, s)
    name = sub(s, '"额外开销"') if many else '"额外开销"'
    out = []
    if s["kind"] == "btb":
        out.append(f"$f = {pct(f)}$，$h = {pct(s['h'])}$，$a = {pct(s['a'])}$，"
                   f"$P_\"错\" = {s['Pw']}$，$P_\"缺\" = {s['Pm']}$。")
        t1 = s["h"] * (1 - s["a"]) * s["Pw"]
        t2 = (1 - s["h"]) * s["Pm"]
        head = f"{name} &= f times [h times (1 - a) times P_\"错\" + (1 - h) times P_\"缺\"] \\\n    &= " if not many else f"{name} &= "
        out.append(f"$ {head}{dec(f)} times ({dec(s['h'])} times {dec(1 - s['a'])} times {s['Pw']} + {dec(1 - s['h'])} times {s['Pm']}) \\\n"
                   f"    &= {dec(f)} times ({dec(t1)} + {dec(t2)}) = {dec(f)} times {dec(t1 + t2)} = {dec(oh)} $")
    elif s["kind"] == "pred":
        out.append(f"$f = {pct(f)}$，$a = {pct(s['a'])}$，$P_\"错\" = {s['Pw']}$。")
        out.append(f"$ {name} = f times (1 - a) times P_\"错\" = {dec(f)} times {dec(1 - s['a'])} times {s['Pw']} = {dec(oh)} $")
    return out


def cpi_line(f, s, many):
    c = 1 + overhead(f, s)
    name = sub(s, '"CPI"') if many else '"CPI"_"BTB"'
    return f"$ {name} = 1 + {dec(c - 1)} = {val(c)} $"


def fixed_line(q):
    c = 1 + q["f"] * q["fixed"]
    return f"$ \"CPI\"_\"固定\" = 1 + {dec(q['f'])} times {q['fixed']} = {r3(c)} $"


def speed_terms(q):
    cf = 1 + q["f"] * q["fixed"]
    many = len(q["schemes"]) > 1
    terms = []
    for s in q["schemes"]:
        c = 1 + overhead(q["f"], s)
        S = cf / c
        name = sub(s, "S") if many else "S"
        terms.append(f"{name} = {short(cf)} / {short(c)} {'=' if F(r3(S)) == S else 'approx'} {r3(S)}")
    return "$ " + ", quad ".join(terms) + " $"


def concl(q):
    f, many = q["f"], len(q["schemes"]) > 1
    kinds = [k for k, _ in q["parts"]]
    cpis = [(s, 1 + overhead(f, s)) for s in q["schemes"]]
    if kinds == ["uncond"]:
        s, c = cpis[0]
        S = s["cpi0"] / c
        how = "快" if c < s["cpi0"] else "慢"
        return (f"CPI 为 {r3(c)}，比不用分支目标缓冲时（{dec(s['cpi0'])}）{how}，"
                f"加速比为 {r3(S)}。")
    parts = []
    show_cpi = any(k.startswith("cpi") for k in kinds)
    if show_cpi:
        if many:
            parts.append("，".join(f"{s['name']}的 CPI 为 {r3(c)}" for s, c in cpis) + "。")
            best = min(cpis, key=lambda t: t[1])[0]
            if "cmp" in kinds:
                parts[-1] = parts[-1][:-1] + f"，{best['name'].split('（')[0]}更好。"
        else:
            parts.append(f"CPI 为 {r3(cpis[0][1])}。")
    if q["fixed"] is not None and ("cmp" in kinds or "speedup" in kinds):
        cf = 1 + f * q["fixed"]
        d = q["fixed"]
        if many:
            if "fixed" in kinds:
                faster = all(c < cf for _, c in cpis)
                best, cb = min(cpis, key=lambda t: t[1])
                rest = [(s, c) for s, c in cpis if s is not best]
                parts.append(("两种方案都比" if faster else "并非都比") + f"固定 {d} 拍延迟快。"
                             f"{best['name']}的 CPI 最小（{r3(cb)}），加速比为 {r3(cf / cb)}；"
                             + "；".join(f"{s['name']}的加速比为 {r3(cf / c)}" for s, c in rest) + "。")
            else:
                parts.append(f"相对固定 {d} 拍延迟，" + "，".join(
                    f"{s['name'].split('（')[0]}的加速比为 {r3(cf / c)}" for s, c in cpis) + "。")
        else:
            c = cpis[0][1]
            how = "小，执行速度快" if c < cf else "大，执行速度慢"
            parts.append(f"目标缓冲的 CPI（{r3(c)}）比固定 {d} 拍延迟（{r3(cf)}）{how}，加速比为 {r3(cf / c)}。")
    return "".join(parts)


def render(q):
    f, many = q["f"], len(q["schemes"]) > 1
    L = ['#import "/book/lib.typ": *', ""]
    for kind, title in q["parts"]:
        if kind == "cpi-each":
            for s in q["schemes"]:
                L.append(f"#step[{s['name']}]")
                L += lines_overhead(f, s, True)
                L.append(cpi_line(f, s, True))
                L.append("")
            continue
        if title:
            L.append(f"#step[{title}]")
        if kind == "cpi":
            for s in q["schemes"]:
                if many:
                    L.append(f"{s['name']}：")
                L += lines_overhead(f, s, many)
                L.append(cpi_line(f, s, many))
            if many:
                cs = [1 + overhead(f, s) for s in q["schemes"]]
                order = sorted(zip(cs, q["schemes"]), key=lambda t: t[0])
                L.append(f"${r3(order[0][0])} < {r3(order[1][0])}$，{order[0][1]['name'].split('（')[0]}更好。")
        elif kind == "cmp":
            L.append(fixed_line(q))
            L.append(speed_terms(q))
        elif kind == "fixed":
            L.append(fixed_line(q))
        elif kind == "speedup":
            L.append(speed_terms(q))
        elif kind == "uncond":
            s = q["schemes"][0]
            x = uncond_delay(f, s)
            c = 1 + overhead(f, s)
            L += ["#step[1. 求无条件转移的延迟]",
                  f"设每条无条件转移的延迟为 $x$ 拍，原来（不用分支目标缓冲）CPI 为 {dec(s['cpi0'])}。",
                  f"$ 1 + {pct(f)} times x = {dec(s['cpi0'])} quad => quad x = {dec(x)} $", "",
                  "#step[2. 命中和不命中的开销]",
                  "- 命中：延迟为 0。",
                  f"- 不命中：延迟仍为 {dec(x)} 拍。", "",
                  "#step[3. 求 CPI]",
                  f"$ \"CPI\" = 1 + {pct(f)} times (1 - {pct(s['h'])}) times {dec(x)} = 1 + {dec(f)} times {dec(1 - s['h'])} times {dec(x)} = {r3(c)} $",
                  f"$ S = {dec(s['cpi0'])} / {short(c)} approx {r3(s['cpi0'] / c)} $"]
        L.append("")
    L.append(f"#concl[{concl(q)}]")
    return "\n".join(L) + "\n"


def fname(q):
    no = q["no"].replace("(", "-").replace(")", "")
    return f"branch-{q['id']}-{no}.typ"


def selfcheck():
    for q in QUESTIONS:
        f = q["f"]
        for s in q["schemes"]:
            oh = overhead(f, s)
            assert 0 <= oh < 1, (q["id"], q["no"])
            if s["kind"] == "btb":  # 拆成命中、不命中两部分再加，结果一致
                hit = f * s["h"] * (1 - s["a"]) * s["Pw"]
                miss = f * (1 - s["h"]) * s["Pm"]
                assert hit + miss == oh
        if q["fixed"]:
            cf = 1 + f * q["fixed"]
            for s in q["schemes"]:
                assert cf / (1 + overhead(f, s)) > 1
    # 已知值抽查
    q = QUESTIONS[0]
    assert overhead(q["f"], q["schemes"][0]) == F("0.09375")
    a6 = QUESTIONS[-1]
    assert uncond_delay(a6["f"], a6["schemes"][0]) == 2


def main():
    selfcheck()
    OUT.mkdir(parents=True, exist_ok=True)
    for q in QUESTIONS:
        with open(OUT / fname(q), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(render(q))
    print(f"branch: {len(QUESTIONS)} files")


if __name__ == "__main__":
    main()
