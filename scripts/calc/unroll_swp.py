"""软件流水计算题（08-unroll.typ 的“软件流水”一节）。

调用 unroll.py 的顺序发射模型（c 的发射拍 >= p 的发射拍 + 延迟 + 1）、软件流水分级 sp_stages、
代码生成 sp_code / sp_eval 和语义比对 check_same。每题生成：
- 原循环的带停顿时序（题目给了延迟时）；
- 分级、装入代码、循环体、排空代码，每行注释来自第几次迭代和发射拍；
- 循环体里每对真相关隔开几条指令，和题目要求的延迟比较；
- 有停顿时：说明原因，穷举循环体的全部排法求最少拍数，再把软件流水循环展开到没有停顿。
断言：循环体相关间隔满足延迟时模拟出的循环体没有停顿；展开后没有停顿；
生成的代码按语义执行和原循环结果相同。

运行：python scripts/calc/unroll_swp.py，结果写到 book/parts/gen/swp-<id>-<no>.typ。
"""
import os
import sys
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import unroll as U  # noqa: E402

GEN_DIR = U.GEN_DIR

SRC_LAM = """
LOOP: LD F0,0(R1)
ADDD F4,F0,F2
MULTD F6,F4,#8
SD 0(R1),F6
DADDI R1,R1,-8
BNZ R1,R2,LOOP"""

# rules：(产生者, 使用者, 延迟拍数, 叫法)，写法同 unroll.py。题目没给延迟的写空表。
# ask：solve 问能否解决延迟；fix 不能消除就把软件流水循环展开；dep 问是否消除了数据相关；none 只要求写代码。
# hint：循环体的顺序（原循环的指令编号，从 0 起）；不写就用教材的排法（SD 在前、LD 在后）。
PROBLEMS = [
    dict(id="2019", no="7", ask="solve", rules=[("DIV", "SD", 6, "DIV 到 SD")], src="""
LOOP: LD F0,0(R1)
ADDD F4,F0,F2
MULT F6,F4,#5
DIV F8,F6,F2
SD 0(R1),F8
DADDI R1,R1,#8
BNZ R1,R2,LOOP"""),
    dict(id="2018", no="8", ask="fix", rules=[("LD", "ADDD", 2, "LD 到 ADDD"),
         ("ADDD", "MULTD", 2, "ADDD 到 MULTD"), ("MULTD", "SD", 3, "MULTD 到 SD")], src=SRC_LAM),
    dict(id="2013", no="8", ask="dep", hint=[2, 5, 3, 1, 0, 4, 6, 7],
         rules=[("LD", "*", 1, "LOAD 延迟"), ("MULTD", "*", 4, "MULTD 延迟"), ("ADDD", "*", 2, "ADDD 延迟")],
         src="""
LOOP: LD F0,0(R1)
MULTD F4,F0,F2
LD F6,0(R2)
ADDD F8,F4,F6
SD 0(R1),F8
DADDI R2,R2,-8
DADDI R1,R1,-8
BNZ R1,R3,LOOP"""),
    dict(id="2012", no="8", ask="dep", rules=[("MULTD", "*", 2, "MULTD 延迟")], src=SRC_LAM),
    dict(id="2011", no="8", ask="fix", rules=[("L.D", "ADD.D", 1, "L.D 到 ADD.D"),
         ("ADD.D", "MUL.D", 2, "ADD.D 到 MUL.D"), ("MUL.D", "S.D", 3, "MUL.D 到 S.D")], src="""
LOOP: L.D F0,0(R1)
ADD.D F4,F0,F2
MUL.D F6,F4,#8
S.D 0(R1),F6
DADDI R1,R1,#8
BNZ R1,R2,LOOP"""),
    dict(id="2010", no="8", ask="fix", rules=[("MULTD", "*", 5, "MULTD 延迟")], src=SRC_LAM),
    dict(id="2009", no="7", ask="none", rules=[], names=("启动代码", "结束代码"), src="""
LOOP: LD F0,0(R1)
ADDD F4,F0,F2
MULTD F6,F4,#5
DIVD F10,F6,F8
SD F10,0(R1)
DSUBI R1,R1,#8
BNZ R1,R2,LOOP"""),
    dict(id="2007", no="7", ask="none", rules=[], src="""
LOOP: LD F0,0(R1)
ADDD F4,F0,F2
MULTD F6,F4,#5
SD F6,0(R1)
DSUBI R1,R1,#8
BNZ R1,R2,LOOP"""),
]

TRIPS = 3       # 算排空代码的发射拍时，先模拟几趟循环体


# ---------------------------------------------------------------- 文字
def it_abs(k):
    return f"第 {k} 次"


def it_rel(base, k):
    return f"第 {base} 次" if k == 0 else f"第 {base}{'+' if base == 'i' else '-'}{k} 次"


def line(label, x, comment):
    lab = (label + ":").ljust(6) if label else " " * 6
    return f"{lab}{x.op.ljust(6)}{','.join(x.args).ljust(13)}; {comment}".rstrip()


def namer(seq):
    """指令的叫法：操作码在这段代码里唯一就只写操作码，否则加上浮点寄存器。"""
    ops = [x.op for x in seq if U.is_core(x)]
    return lambda x: x.op if ops.count(x.op) == 1 else f"{x.op} {x.freg()}"


def stall_note(stall, why, nm):
    if not stall:
        return ""
    if why is None:
        return f"  停顿 {stall} 拍"
    p, r, lat, _ = why
    return f"  停顿 {stall} 拍，等 {nm(p)} 的 {r}"


def code_block(lines):
    return "```\n" + "\n".join(lines) + "\n```\n"


# ---------------------------------------------------------------- 计算
def evaluate(body, rules, u, hint=None):
    """u 份的软件流水：生成代码、模拟时序、核对相关间隔。"""
    useq, maps = U.unroll(body, u)
    idx = hint if hint is not None else U.canon_idx(body)
    order = U.expand_order(useq, idx, False)
    r = U.sp_eval(useq, order, rules, False, u)
    assert r is not None, "分级矛盾"
    rows, period, one, t_this, t_next = r["tim"]
    L = len(order)
    pos = {id(x): p for p, x in enumerate(order)}
    pairs = []
    for a, b, info in U.raw_pairs(useq, rules):
        pa, pb = pos[id(a)], pos[id(b)]
        sa, sb = r["sig"][id(a)], r["sig"][id(b)]
        if pa < pb:
            assert sa == sb
            between, gap = pb - pa - 1, t_this[pb] - t_this[pa]
        else:
            assert sa == sb + 1
            between, gap = L - pa + pb - 1, t_next[pb] - t_this[pa]
        lat = info[2]
        assert gap >= lat + 1                     # 模拟结果满足延迟
        pairs.append(dict(a=a, b=b, reg=info[1], lat=lat, pa=pa + 1, pb=pb + 1,
                          cross=pa >= pb, between=between))
    ok = all(p["between"] >= p["lat"] for p in pairs)
    assert ok == (period == L), (ok, period, L)    # 间隔够 <=> 循环体没有停顿
    # 生成的代码按语义执行，和原循环比对
    S = r["S"]
    pro = [y for y, _ in r["pro"]] + [r["adj"]]
    loop = [y for y, _ in r["body"]]
    epi = [y for y, _ in r["epi"]]
    for extra in (1, 2, 5):
        N = u * (S + extra)
        U.check_same(body, N, pro, loop, epi, N // u - S)
    # 装入、排空代码的发射拍
    sim = U.simulate(pro + loop * TRIPS + epi, rules)
    e0 = len(pro) + TRIPS * L
    pro_t = sim[:len(pro)]
    epi_t = [(t - sim[e0 - 1][0], st, why) for t, st, why in sim[e0:]]
    return dict(r, useq=useq, maps=maps, order=order, rows=rows, period=period, L=L,
                pairs=pairs, ok=ok, pro_t=pro_t, epi_t=epi_t)


# ---------------------------------------------------------------- 输出
def orig_part(body, rules, nm, out):
    rows, period, *_ = U.loop_timing(body, rules, False)
    lab = body[0].label
    lines = []
    for k, (x, t, st, why) in enumerate(rows):
        lines.append(line(lab if k == 0 else None, x, f"第 {t} 拍" + stall_note(st, why, nm)))
    stalls = sum(st for _, _, st, _ in rows)
    out.append("#verify[\n#step[原循环的时序]\n")
    out.append(code_block(lines))
    out.append("]\n\n")
    out.append(f"每次迭代 {period} 拍，其中停顿 {stalls} 拍。\n\n")
    return period


def swp_part(E, names, n0, out, rules):
    u, S, L = E["u"], E["S"], E["L"]
    nm = namer(E["useq"])
    order = E["order"]
    sig = E["sig"]
    n = n0
    # 分级
    out.append(f"#step[{n}. 分级]\n")
    if u > 1:
        assert u == 2
        regs = ["、".join(m) for m in E["maps"]]
        out.append(f"每级放 {u} 条，奇数次用 {regs[0]}，偶数次用 {regs[1]}。一趟循环做 {u} 个元素。")
    else:
        out.append(f"共 {S + 1} 级。")
    parts = []
    for y, k in E["body"]:
        if k is not None:
            parts.append(f"`{nm(y)}` 取第 $i{'+' + str(k) if k else ''}$ 次")
    out.append("循环体里 " + "，".join(parts) + "。\n\n")
    n += 1
    # 装入代码
    out.append(f"#step[{n}. {names[0]}]\n")
    lines = []
    for (y, k), (t, st, why) in zip(E["pro"], E["pro_t"]):
        lines.append(line(None, y, f"{it_abs(k)}  第 {t} 拍" + stall_note(st, why, nm)))
    t, st, why = E["pro_t"][-1]
    less = f"少执行 {S} 次" if u == 1 else f"少执行 {S} 趟（{S * u} 个元素）"
    lines.append(line(None, E["adj"], f"循环体{less}  第 {t} 拍"))
    out.append(code_block(lines))
    n += 1
    # 循环体
    out.append(f"#step[{n}. 循环体]\n")
    lines = []
    lab = E["useq"][0].label or "LOOP"
    for p, ((y, k), (_, t, st, why)) in enumerate(zip(E["body"], E["rows"])):
        c = (f"{it_rel('i', k)}  " if k is not None else "") + f"第 {t} 拍"
        lines.append(line(lab if p == 0 else None, y, c + stall_note(st, why, nm)))
    out.append(code_block(lines))
    stall = E["period"] - L
    extra = f"，停顿 {stall} 拍" if stall else "，没有停顿"
    out.append(f"循环体 {L} 条指令，每趟 {E['period']} 拍{extra}。\n\n")
    n += 1
    # 排空代码
    out.append(f"#step[{n}. {names[1]}]\n")
    lines = []
    for (y, k), (t, st, why) in zip(E["epi"], E["epi_t"]):
        lines.append(line(None, y, f"{it_rel('n', k)}  第 {t} 拍" + stall_note(st, why, nm)))
    out.append(code_block(lines))
    n += 1
    # 相关间隔
    out.append("#verify[\n#step[核对循环体里的相关间隔]\n")
    has_rule = bool(rules)
    hdr = "[相关], [位置], [隔开的指令]" + (", [要求延迟]" if has_rule else "")
    cells = []
    for p in E["pairs"]:
        where = f"第 {p['pa']} 条 → {'下一趟' if p['cross'] else ''}第 {p['pb']} 条"
        row = f"[{nm(p['a'])} → {nm(p['b'])}（{p['reg']}）], [{where}], [{p['between']} 条]"
        if has_rule:
            row += f", [{p['lat'] or '—'}]"
        cells.append("  " + row + ",")
    cols = 4 if has_rule else 3
    out.append(f"#three-line(\n  columns: {cols},\n  ({hdr}),\n" + "\n".join(cells) + "\n)\n]\n\n")
    return n


def deficit_text(E, nm):
    """循环体还有停顿时，说明是哪对相关隔得不够、为什么换顺序也不行。"""
    L = E["L"]
    bad = [p for p in E["pairs"] if p["between"] < p["lat"]]
    s = []
    for p in bad:
        s.append(f"{nm(p['a'])} 到 {nm(p['b'])} 要隔 {p['lat']} 拍，实际只隔 {p['between']} 条，差 {p['lat'] - p['between']} 拍。")
    s.append(f"循环体只有 {L} 条指令，同一对相关之间最多隔 {L - 2} 条。")
    return "".join(s)


def gen(P):
    body = U.parse(P["src"])
    rules = P["rules"]
    names = P.get("names", ("装入代码", "排空代码"))
    nm0 = namer(body)
    out = ['#import "/book/lib.typ": *\n\n']
    if rules:
        orig = orig_part(body, rules, nm0, out)
    n = swp_part(E1 := evaluate(body, rules, 1, P.get("hint")), names, 1, out, rules)
    stall1 = E1["period"] - E1["L"]
    min1 = None
    if stall1:
        min1 = U.sp_min_period(body, rules, False)
        assert min1 == E1["period"], (min1, E1["period"])
        max_lat = max(p["lat"] - (E1["L"] - 2) for p in E1["pairs"])
        assert max_lat == stall1                   # 停顿拍数等于最长延迟超出的部分
    ask = P["ask"]
    if not stall1:
        mn = min(p["between"] for p in E1["pairs"])
        if ask == "none":
            out.append(f"#concl[循环体 {E1['L']} 条指令，每对真相关之间至少隔 {mn} 条指令。"
                       f"各指令的延迟不超过 {mn} 拍时没有停顿，每次迭代 {E1['L']} 拍。]\n")
        elif ask == "dep":
            out.append(f"#concl[每对真相关隔开的指令数都不少于要求的延迟，循环体每次迭代 {E1['L']} 拍，没有停顿"
                       + (f"（原循环 {orig} 拍）" if rules else "") +
                       "。数据相关本身还在，只是不再引起停顿。]\n")
        else:
            out.append(f"#concl[每对真相关隔开的指令数都不少于要求的延迟，软件流水消除了循环体里的停顿，"
                       f"每次迭代 {E1['L']} 拍（原循环 {orig} 拍），不需要再展开或调度。]\n")
    else:
        # 展开软件流水循环，直到没有停顿
        u, Eu = 1, None
        while True:
            u += 1
            Eu = evaluate(body, rules, u, None)
            if Eu["period"] == Eu["L"]:
                break
            assert u < 4
        why = deficit_text(E1, namer(E1["useq"]))
        avg = Fraction(Eu["period"], u)
        avg_s = str(avg) if avg.denominator == 1 else f"{float(avg):.1f}"
        if ask == "solve":
            out.append(f"#verify[{why}穷举循环体的全部排法，最少也要 {min1} 拍。]\n\n")
            out.append(f"#concl[软件流水不能完全解决这个延迟，每次迭代还剩 {stall1} 拍停顿"
                       f"（{E1['L']} 条指令用 {E1['period']} 拍）。把软件流水循环再展开 {u - 1} 次，"
                       f"每级放 {u} 条、用 {u} 组寄存器，一趟 {Eu['period']} 拍做 {u} 个元素，没有停顿。]\n")
        else:
            out.append(f"#step[{n}. 只做软件流水还有 {stall1} 拍停顿]\n")
            out.append(f"#verify[{why}穷举循环体的全部排法，最少也要 {min1} 拍。]\n")
            out.append(f"把软件流水循环展开 {u - 1} 次。\n\n")
            swp_part(Eu, names, n + 1, out, rules)
            out.append(f"#concl[展开后的软件流水循环没有停顿，一趟 {Eu['period']} 拍做 {u} 个元素，"
                       f"每个元素平均 {avg_s} 拍（只做软件流水时 {E1['period']} 拍，原循环 {orig} 拍）。]\n")
    path = os.path.join(GEN_DIR, f"swp-{P['id']}-{P['no'].replace('(', '-').rstrip(')')}.typ")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("".join(out))
    return path


if __name__ == "__main__":
    for P in PROBLEMS:
        print(gen(P))
