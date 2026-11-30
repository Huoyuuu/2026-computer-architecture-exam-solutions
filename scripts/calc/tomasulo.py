"""Tomasulo 逐拍模拟器，生成 06-tomasulo.typ 的计算题片段 book/parts/gen/tomasulo-*.typ。

两种机器：
  spec=True ：基于 ROB 的推测执行（流出、执行、写结果、确认）
  spec=False：不带推测的 Tomasulo（流出、执行、写结果），标记用保留站名

时序约定（和 06-tomasulo.typ 的做法框一致）：
  - 流出：按程序顺序每拍至多一条；对应类别的保留站有空项（占用者写结果那一拍之后才空），
    推测执行还要 ROB 有空项（确认那一拍之后才空）。
  - 执行：最早在流出的下一拍；要等的操作数在产生它的指令写结果的下一拍才能用。
    部件流水时每拍可开始一条；不流水时上一条执行完才能开始下一条。执行 L 拍占 S..S+L-1。
    同一拍几条都能开始时，程序里靠前的先开始。
  - 写结果：执行完的下一拍起，CDB 每拍一个结果，程序里靠前的先写。store 的写结果
    （推测执行里把数据写进 ROB）不占 CDB；分支没有写结果。保留站在写结果那一拍释放。
    不带推测时 store、分支执行完就释放保留站。
  - 确认：写结果的下一拍起，按程序顺序每拍一条。
  - 状态表取“某指令写结果那一拍结束时”。
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "book" / "parts" / "gen"

KIND = {
    "LD": "load", "L.D": "load",
    "SD": "store", "S.D": "store",
    "ADDD": "add", "ADD.D": "add", "SUBD": "add", "SUB.D": "add",
    "MULTD": "mul", "MUL.D": "mul",
    "DIVD": "div", "DIV.D": "div", "DIVDD": "div",
    "DADDI": "int", "DSGTUI": "int",
    "BNZ": "br", "BEQZ": "br", "BNEQZ": "br",
}
SYM = {"ADD": "+", "SUB": "−", "MUL": "×", "DIV": "÷"}
CLS = {"load": "Load", "store": "Store", "add": "Add", "mul": "Mult", "div": "Mult", "int": "Int", "br": "Int"}
CLS_ZH = {"Load": "load 保留站", "Store": "store 保留站", "Add": "加法保留站", "Mult": "乘除法保留站", "Int": "整数保留站"}
UNITS = {  # 部件：负责的指令类别、是否流水
    "mem": (("load", "store"), True),
    "add": (("add",), True),
    "md": (("mul", "div"), True),
    "int": (("int", "br"), True),
}
UNIT_ZH = {"mem": "访存部件", "add": "加法部件", "md": "乘除法部件", "int": "整数部件"}
MEM = re.compile(r"(-?\d+)\((R\d+)\)")


class Ins:
    def __init__(self, text, it):
        op, rest = text.split(None, 1)
        args = [a.strip() for a in rest.split(",")]
        self.op, self.it, self.kind = op, it, KIND[op]
        self.text = f"{op} {', '.join(args)}"
        self.dest, self.srcs, self.imm, self.off = None, [], None, None
        k = self.kind
        if k == "load":
            m = MEM.fullmatch(args[1])
            self.dest, self.off, self.srcs = args[0], int(m[1]), [m[2]]
        elif k == "store":
            mi = 0 if MEM.fullmatch(args[0]) else 1
            m = MEM.fullmatch(args[mi])
            self.off, self.srcs = int(m[1]), [m[2], args[1 - mi]]
        elif k in ("add", "mul", "div"):
            self.dest, self.srcs = args[0], [args[1]]
            if args[2].startswith("#"):
                self.imm = args[2][1:]
            else:
                self.srcs.append(args[2])
        elif k == "int":
            self.dest, self.srcs, self.imm = args[0], [args[1]], args[2]
        else:  # 分支：最后一项是标号
            self.srcs = args[:-1]
        self.issue = self.ex_s = self.ex_e = self.wr = self.commit = None
        self.rs = self.rob = self.prev_occ = self.block = None
        self.prods = []

    @property
    def cdb(self):
        return self.kind not in ("store", "br")


def build(prog, iters, regs):
    """展开循环，算出访存地址的符号形式（整数寄存器 = 初值 + 常数）。"""
    P, sym = [], {}
    for it in range(1, iters + 1):
        for line in prog:
            p = Ins(line, it)
            if p.off is not None:
                b, o = sym.get(p.srcs[0], (p.srcs[0], 0))
                p.addr = f"{p.off + o}+Regs[{b}]"
                p.addr_num = p.off + o + regs[b] if b in regs else None
            if p.kind == "int" and p.op == "DADDI":
                b, o = sym.get(p.srcs[0], (p.srcs[0], 0))
                sym[p.dest] = (b, o + int(p.imm))
            P.append(p)
    return P


def release(p):
    """保留站释放的拍：写结果那拍；没有写结果的（不带推测的 store、分支）执行完那拍。"""
    return p.wr if p.wr is not None else p.ex_e


def done(p):
    return p.wr if p.wr is not None else p.ex_e


def simulate(P, cfg, spec):
    lat, rs_cnt, rob_size = cfg["lat"], cfg.get("rs") or {}, cfg.get("rob")
    units = cfg.get("units", UNITS)
    k2u = {k: u for u, (ks, _) in units.items() for k in ks}
    loads = [i for i, p in enumerate(P) if p.kind == "load"]
    for i, p in enumerate(P):
        p.L = lat["load_first"] if (p.kind == "load" and "load_first" in lat and loads and i == loads[0]) else lat[p.kind]
        p.unit, p.cls = k2u[p.kind], CLS[p.kind]
    slots = {c: [None] * n for c, n in rs_cnt.items() if n}
    rat, nxt, t, ncommit = {}, 0, 0, 0
    while True:
        t += 1
        assert t < 5000
        # 确认
        if spec and ncommit < len(P):
            h = P[ncommit]
            d = h.ex_e if h.kind == "br" else h.wr
            if h.issue is not None and d is not None and d < t:
                h.commit = t
                ncommit += 1
        # 写结果
        for p in P:
            if p.ex_e is not None and p.ex_e < t and p.wr is None and p.kind == "store" and spec:
                p.wr = t
        cands = [p for p in P if p.ex_e is not None and p.ex_e < t and p.wr is None and p.cdb]
        if cands:
            cands[0].wr = t
        # 执行
        started = set()
        for p in P:
            if p.issue is None or p.issue >= t or p.ex_s is not None:
                continue
            if any(j is not None and (P[j].wr is None or P[j].wr >= t) for j in p.prods):
                continue
            pipe = units[p.unit][1]
            if pipe:
                if p.unit in started:
                    continue
            elif any(q.unit == p.unit and q.ex_s is not None and q.ex_s <= t <= q.ex_e for q in P):
                continue
            p.ex_s, p.ex_e = t, t + p.L - 1
            started.add(p.unit)
        # 流出
        if nxt < len(P):
            p = P[nxt]
            ok, why = True, None
            if p.cls in slots:
                free = [k for k, o in enumerate(slots[p.cls]) if o is None or (release(P[o]) is not None and release(P[o]) < t)]
                if not free:
                    ok, why = False, ("rs",)
            if ok and spec and rob_size:
                live = [q for q in P[:nxt] if q.commit is None or q.commit >= t]
                if len(live) >= rob_size:
                    ok, why = False, ("rob",)
            if ok:
                p.issue = t
                if p.cls in slots:
                    k = free[0]
                    p.prev_occ = slots[p.cls][k]
                    slots[p.cls][k] = nxt
                    p.rs = f"{p.cls}{k + 1}"
                else:
                    p.rs = f"{p.cls}{sum(1 for q in P[:nxt] if q.cls == p.cls) + 1}"
                p.rob = (nxt % rob_size) + 1 if rob_size else nxt + 1
                p.prods = [rat.get(s) for s in p.srcs]
                if p.dest:
                    rat[p.dest] = nxt
                nxt += 1
            else:
                p.block = why
        if spec:
            if ncommit == len(P):
                break
        elif all(p.ex_e is not None and (not p.cdb or p.wr is not None) for p in P):
            break
    check(P, cfg, spec, units)
    return P


def check(P, cfg, spec, units):
    iss = [p.issue for p in P]
    assert iss == sorted(iss) and len(set(iss)) == len(iss), "按序流出、每拍一条"
    w = [p.wr for p in P if p.cdb]
    assert len(set(w)) == len(w), "CDB 每拍只写一个结果"
    for p in P:
        assert p.ex_s >= p.issue + 1
        for j in p.prods:
            if j is not None:
                assert p.ex_s >= P[j].wr + 1, "操作数写结果的下一拍才能开始执行"
        if p.wr is not None:
            assert p.wr >= p.ex_e + 1
    for u, (_, pipe) in units.items():
        q = sorted((p.ex_s, p.ex_e) for p in P if p.unit == u)
        for a, b in zip(q, q[1:]):
            assert (b[0] > a[0]) if pipe else (b[0] > a[1]), f"部件 {u} 冲突"
    occ = {}
    for p in P:
        occ.setdefault(p.rs, []).append(p)
    for lst in occ.values():
        for a, b in zip(lst, lst[1:]):
            assert b.issue > release(a), "保留站释放后下一拍才能再分配"
    if spec:
        c = [p.commit for p in P]
        assert c == sorted(c) and len(set(c)) == len(c), "按序确认、每拍一条"
        for p in P:
            assert p.commit >= done(p) + 1
        if cfg.get("rob"):
            for t in range(1, P[-1].commit + 1):
                assert sum(1 for p in P if p.issue <= t and p.commit >= t) <= cfg["rob"] + 1
                assert sum(1 for p in P if p.issue < t and p.commit >= t) <= cfg["rob"]


# ---------- 文字 ----------
def rng(s, e):
    return f"{s}–{e}" if e > s else f"{s}"


def nm(P, i, ctx=None):
    p = P[i]
    same = [q for q in P if q.it == p.it and q.op == p.op]
    base = p.op if len(same) == 1 else f"{p.op} {p.dest or p.srcs[-1]}"
    if p.it > 1 or (ctx is not None and ctx != p.it):
        base = f"第 {p.it} 次循环的 {base}"
    return base


def mk(s):
    s = re.sub(r"(?<=[\u4e00-\u9fff]) (?=[\u4e00-\u9fff])", "", s)
    for a in "\\#[]*_$@<`":
        s = s.replace(a, "\\" + a)
    return s


def q(s):
    return "[]" if s == "" else '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def vwrap(lines):
    """验证材料包进 #verify[...]，打印版不印。"""
    return ["#verify[", *lines, "]"] if lines else []


def table(hdr, rows):
    out = [f"#table(columns: {len(hdr)}, stroke: 0.4pt, align: center + horizon,"]
    out.append("  " + ", ".join(f'text(weight: "bold", {q(h)})' for h in hdr) + ",")
    for r in rows:
        out.append("  " + ", ".join(q(str(c)) for c in r) + ",")
    out.append(")")
    return "\n".join(out)


def span(names):
    if len(names) >= 3:
        return f"{names[0]}–{names[-1]}"
    return "、".join(names)


def exec_note(P, i, units, unit_zh, spec, stall=False):
    """一条指令执行、写结果推迟的原因；没有推迟返回 None。"""
    p = P[i]
    waits = [(s, j) for s, j in zip(p.srcs, p.prods) if j is not None and P[j].wr > p.issue]
    ready = max([p.issue + 1] + [P[j].wr + 1 for _, j in waits])
    cdb_late = p.cdb and p.wr > p.ex_e + 1
    if not waits and p.ex_s == ready and not cdb_late:
        return None
    s = nm(P, i)
    if waits:
        b = max(waits, key=lambda x: P[x[1]].wr)
        if len(waits) == 1:
            s += f" 等 {b[0]}（{nm(P, b[1], p.it)} 第 {P[b[1]].wr} 拍写结果）"
        else:
            s += f" 等 {' 和 '.join(x[0] for x in waits)}，{b[0]} 第 {P[b[1]].wr} 拍才写结果"
    if p.ex_s > ready:
        s += f"{'，' if waits else ''}第 {ready} 拍就能执行，"
        if units[p.unit][1]:
            ks = [k for k, o in enumerate(P) if o.unit == p.unit and ready <= o.ex_s < p.ex_s]
            s += f"{unit_zh[p.unit]}第 {'、'.join(str(P[k].ex_s) for k in ks)} 拍已被 {'、'.join(nm(P, k, p.it) for k in ks)} 占用"
        else:
            k = max((k for k, o in enumerate(P) if o.unit == p.unit and k != i and o.ex_s < p.ex_s <= o.ex_e + 1), key=lambda k: P[k].ex_e)
            s += f"{unit_zh[p.unit]}被 {nm(P, k, p.it)} 占到第 {P[k].ex_e} 拍"
    s += f"{'，' if waits or p.ex_s > ready else ' '}第 {p.ex_s} 拍开始执行"
    if cdb_late:
        ks = [k for k, o in enumerate(P) if o.cdb and o.wr is not None and p.ex_e < o.wr < p.wr]
        cyc = "、".join(str(P[k].wr) for k in ks)
        who = "、".join(("程序中靠前的 " if k < i else "") + nm(P, k, p.it) for k in ks)
        s += f"；第 {cyc} 拍 CDB 被 {who} 占用，推迟到第 {p.wr} 拍写结果"
    return s + "。"


def issue_note(P, i, rob_size, shown):
    p = P[i]
    t0 = P[i - 1].issue + 1 if i else 1
    if p.issue == t0:
        return None
    if p.block[0] == "rs":
        n = max(int(x.rs[len(p.cls):]) for x in P if x.cls == p.cls)
        names = [f"{p.cls}{k}" for k in range(1, n + 1)]
        j = p.prev_occ
        how = "写结果后" if P[j].wr is not None else "执行完后"
        s = (f"{nm(P, i)} 第 {t0} 拍时 {span(names)} 都被占着，"
             f"等 {p.rs} 的 {nm(P, j, p.it)} 第 {release(P[j])} 拍{how}释放，推迟到第 {p.issue} 拍流出")
    else:
        c = max(x.commit for x in P[:i] if x.commit < p.issue)
        j = next(k for k, x in enumerate(P) if x.commit == c)
        s = (f"{nm(P, i)} 第 {t0} 拍时 ROB 的 {rob_size} 项都占满，"
             f"等 {nm(P, j, p.it)} 第 {c} 拍确认，推迟到第 {p.issue} 拍流出")
    fol = []
    for k in range(i + 1, len(P)):
        if k not in shown or P[k].issue != P[k - 1].issue + 1:
            break
        fol.append(k)
    if fol:
        s += f"；{'、'.join(nm(P, k) for k in fol)} 跟着推到第 {'、'.join(str(P[k].issue) for k in fol)} 拍流出"
    return s + "。"


# ---------- 推测执行 ----------
def vtext(P, j, spec):
    p = P[j]
    if p.kind == "load":
        return f"Mem[{p.addr}]"
    return f"#{p.rob}" if spec else f"Regs[{p.dest}]"


def tag(P, j, spec):
    return f"#{P[j].rob}" if spec else P[j].rs


def opnd(P, i, slot, T, spec):
    p = P[i]
    if slot >= len(p.srcs):
        return (p.imm or "", "")
    j = p.prods[slot]
    if j is None:
        return (f"Regs[{p.srcs[slot]}]", "")
    if P[j].wr is not None and P[j].wr <= T:
        return (vtext(P, j, spec), "")
    return ("", tag(P, j, spec))


def rob_value(P, i):
    p = P[i]

    def src(k):
        if k >= len(p.srcs):
            return p.imm
        j = p.prods[k]
        return f"#{P[j].rob}" if j is not None else f"Regs[{p.srcs[k]}]"
    if p.kind == "load":
        v = f"Mem[{p.addr}]"
        return v + (f"（= Mem[{p.addr_num}]）" if p.addr_num is not None else "")
    if p.kind == "store":
        return src(1)
    if p.kind in ("add", "mul", "div"):
        op = next(v for k, v in SYM.items() if p.op.startswith(k))
        return f"{src(0)} {op} {src(1)}"
    if p.op == "DADDI":
        return f"{src(0)} + {p.imm}"
    return ""


def addr_field(p):
    return p.addr + (f"（= {p.addr_num}）" if p.addr_num is not None else "")


def rs_rows(P, cfg, T, spec, order, fields):
    rows = []
    for cls in order:
        n = cfg["rs"][cls]
        grp = []
        for k in range(1, n + 1):
            name = f"{cls}{k}"
            occ = [i for i, p in enumerate(P) if p.rs == name and p.issue <= T < release(p)]
            if not occ:
                grp.append((name, None))
                continue
            i = occ[0]
            p = P[i]
            d = dict(Name=name, Busy="是", Op=p.op, Vj="", Vk="", Qj="", Qk="", Dest=f"#{p.rob}", A="", Address="", Qi="")
            if p.kind in ("load", "store"):
                v, qq = opnd(P, i, 0, T, spec)
                if qq:
                    d["Qj"], d["A"] = qq, str(p.off)
                else:
                    d["A"] = addr_field(p)
                d["Address"] = d["A"]
                if p.kind == "store":
                    d["Vk"], d["Qk"] = opnd(P, i, 1, T, spec)
                    d["Qi"] = d["Qk"]
                else:
                    d["Qi"] = d["Qj"]
            else:
                d["Vj"], d["Qj"] = opnd(P, i, 0, T, spec)
                d["Vk"], d["Qk"] = opnd(P, i, 1, T, spec)
            grp.append((name, d))
        # 连续 3 个以上空闲的保留站合成一行
        k = 0
        while k < len(grp):
            if grp[k][1] is None:
                e = k
                while e + 1 < len(grp) and grp[e + 1][1] is None:
                    e += 1
                names = [g[0] for g in grp[k:e + 1]]
                if len(names) >= 3:
                    rows.append([span(names), "否"] + [""] * (len(fields) - 2))
                else:
                    rows += [[nme, "否"] + [""] * (len(fields) - 2) for nme in names]
                k = e + 1
            else:
                rows.append([grp[k][1][f] for f in fields])
                k += 1
    return rows


def state_at(p, T):
    if p.commit is not None and p.commit <= T:
        return "确认"
    if p.kind == "br":
        return "执行" if p.ex_s <= T else "流出"
    if p.wr is not None and p.wr <= T:
        return "写结果"
    if p.ex_s <= T:
        return "执行"
    return "流出"


def gen_spec(cfg):
    P = build(cfg["prog"], cfg.get("iters", 1), cfg.get("regs", {}))
    simulate(P, cfg, True)
    loop = cfg.get("iters", 1) > 1
    ti = next(i for i, p in enumerate(P) if p.op == cfg["snap"][0])
    tp = P[ti]
    T = tp.wr
    shown = [i for i, p in enumerate(P) if p.issue <= T] if loop else list(range(len(P)))
    tn = nm(P, ti)
    label = f"{tn} 到达确认时" if cfg["snap"][1] == "commit" else f"{tn} 写结果时"
    o = ['#import "/book/lib.typ": *', "", "#step[各指令的时钟周期]"]
    rows = []
    for i in shown:
        p = P[i]
        txt = p.text + (f"（第 {p.it} 次）" if p.it > 1 else "")
        rows.append([p.rob, txt, p.issue, rng(p.ex_s, p.ex_e), p.wr if p.wr is not None else "—", p.commit])
    o.append(table(("ROB", "指令", "流出", "执行", "写结果", "确认"), rows))
    units = cfg.get("units", UNITS)
    uz = dict(UNIT_ZH, **cfg.get("unit_zh", {}))
    notes = [exec_note(P, i, units, uz, True) for i in shown]
    notes += [issue_note(P, i, cfg.get("rob"), set(shown)) for i in shown]
    late = [i for i in shown if P[i].commit > done(P[i]) + 1 and P[i].kind != "br"]
    if len(late) == 1:
        i = late[0]
        notes.append(f"{nm(P, i)} 等前面的指令确认，推迟到第 {P[i].commit} 拍确认。")
    elif late:
        notes.append(f"{'、'.join(nm(P, i) for i in late)} 等前面的指令确认，分别推迟到第 {'、'.join(str(P[i].commit) for i in late)} 拍确认。")
    if loop and len(shown) < len(P):
        k = shown[-1] + 1
        n2 = issue_note(P, k, cfg.get("rob"), set())
        notes.append(n2)
    o += ["- " + mk(n) for n in notes if n]
    if cfg.get("show_rs", True):
        o.append(f"#step[{mk(label)}（第 {T} 拍结束时）的保留站]")
        fields = ("Name", "Busy", "Op", "Vj", "Vk", "Qj", "Qk", "Dest", "A")
        hdr = cfg.get("rs_hdr", fields)
        o.append(table(hdr, rs_rows(P, cfg, T, True, cfg.get("rs_order", ("Load", "Store", "Add", "Mult")), fields)))
        if loop:
            o.append(mk("Regs[R1]、Regs[R2] 是进入循环时的值。"))
        o.append(f"#step[重定序缓冲器]")
    else:
        o.append(f"#step[{mk(label)}（第 {T} 拍结束时）的重定序缓冲器]")
    cols = cfg.get("rob_cols", ("Entry", "Busy", "Inst", "State", "Dest", "Value"))
    rows = []
    for i in shown:
        p = P[i]
        st = state_at(p, T)
        dest = p.dest or ""
        if p.kind == "store":
            dest = f"Mem[{p.addr}]" + (f"（= Mem[{p.addr_num}]）" if p.addr_num is not None else "")
        val = rob_value(P, i) if (p.wr is not None and p.wr <= T) else ""
        d = {"Entry": p.rob, "序号": p.rob, "Busy": "否" if st == "确认" else "是", "Inst": p.text,
             "State": st, "Dest": dest, "Value": val}
        rows.append([d[c] for c in cols])
    o.append(table(cols, rows))
    if cfg.get("fregs"):
        o.append("#step[浮点寄存器状态]")
        live = [i for i in shown if P[i].commit > T]
        r1, r2, multi = ["ROB 项"], ["Busy"], []
        for r in cfg["fregs"]:
            ws = [i for i in live if P[i].dest == r]
            r1.append(P[ws[-1]].rob if ws else "")
            r2.append("是" if ws else "否")
            if len(ws) > 1:
                multi.append((r, ws))
        o.append(table([""] + cfg["fregs"], [r1, r2]))
        s = ""
        for r, ws in multi:
            s += (f"{r} 先后被第 {'、'.join(str(P[i].rob) for i in ws[:-1])} 项和第 {P[ws[-1]].rob} 项写，"
                  f"记 {P[ws[-1]].rob}。")
        if s:
            o.append(mk(s))
    c = f"{tn} 第 {T} 拍写结果、第 {tp.commit} 拍确认。"
    for i in shown:
        if P[i].block:
            c += f"{'ROB' if P[i].block[0] == 'rob' else CLS_ZH[P[i].cls]}满，{nm(P, i)} 推迟到第 {P[i].issue} 拍流出。"
        if P[i].cdb and P[i].wr > P[i].ex_e + 1:
            c += f"{nm(P, i)} 因 CDB 冲突第 {P[i].wr} 拍才写结果。"
    if loop:
        c += f"到第 {T} 拍为止共流出 {len(shown)} 条指令。"
    else:
        c += f"最后一条 {nm(P, len(P) - 1)} 第 {P[-1].commit} 拍确认。"
    o.append(f"#concl[{mk(c)}]")
    return "\n".join(o) + "\n", P


# ---------- 不带推测 ----------
def period(P, cfg, n):
    iters = P[-1].it
    fin = [max(done(p) for p in P if p.it == k) for k in range(1, iters + 1)]
    d = [b - a for a, b in zip(fin, fin[1:])]
    assert len(set(d[-3:])) == 1, f"没有进入稳定状态：{d}"
    units = cfg.get("units", UNITS)
    body = [p for p in P if p.it == 1]
    np_load = {u: sum(p.L for p in body if p.unit == u) for u, (_, pipe) in units.items() if not pipe}
    bound = max([n] + list(np_load.values()))
    assert d[-1] == bound, f"稳定周期 {d[-1]} 和流出、部件下界 {bound} 不符"
    return fin, d, np_load


def gen_nonspec(cfg):
    uz = dict(UNIT_ZH, **cfg.get("unit_zh", {}))
    units = cfg.get("units", UNITS)
    n = len(cfg["prog"])
    c1 = dict(cfg, rs=cfg.get("rs1"))
    P = simulate(build(cfg["prog"], cfg["iters"], {}), c1, False)
    first = [i for i, p in enumerate(P) if p.it == 1]
    o = ['#import "/book/lib.typ": *', ""]
    o.append(f"#step[{mk(cfg['t1'])}]")
    rows = []
    for i in first:
        p = P[i]
        w = p.wr if p.cdb else "—"
        if cfg["style"] == "stall":
            rows.append([p.text, p.issue, rng(p.ex_s, p.ex_e), w, p.ex_s - p.issue - 1])
        else:
            rows.append([p.text, p.issue, p.ex_s, p.ex_e, w])
    hdr = ("指令", "流出", "执行", "写结果", "停顿") if cfg["style"] == "stall" else ("指令", "流出", "开始执行", "结束执行", "写结果")
    o.append(table(hdr, rows))
    notes = [exec_note(P, i, units, uz, False, stall=cfg["style"] == "stall") for i in first]
    o += ["- " + mk(x) for x in notes if x]
    fin, d, npl = period(P, cfg, n)
    last = max(first, key=lambda i: done(P[i]))
    s0 = f"第一次循环从第 1 拍到第 {fin[0]} 拍 {nm(P, last)} 执行完，共 {fin[0]} 拍。"
    s = f"连续模拟 {len(fin)} 次循环，每次循环最后一条指令完成的拍数是 {'、'.join(map(str, fin))}，相邻两次相差 {'、'.join(map(str, d))} 拍。"
    if npl:
        s += f"一次循环 {n} 条指令，每拍流出一条，至少 {n} 拍；" + "；".join(f"{uz[u]}不流水，每次循环占它 {v} 拍" for u, v in npl.items())
        s += f"。取最大的 {d[-1]} 拍，和模拟结果一致。"
    else:
        s += f"部件都流水，一次循环 {n} 条指令，每拍流出一条，至少 {n} 拍，和模拟结果一致。"
    sec = [i for i, p in enumerate(P) if p.it == 2]
    extra = [exec_note(P, i, units, uz, False) for i in sec if P[i].ex_s > max([P[i].issue + 1] + [P[j].wr + 1 for j in P[i].prods if j is not None])]
    if cfg.get("steady_title"):
        o.append(f"#step[{mk(cfg['steady_title'])}]")
    o.append(mk(s0))
    o += vwrap([mk(s)])
    o += ["- " + mk(x) for x in extra if x]
    why = ""
    if npl and d[-1] > n:
        u = max(npl, key=npl.get)
        why = f"受不流水的{uz[u]}限制，"
    o.append(f"#concl[{mk(cfg['concl_head'])}第一次循环用 {fin[0]} 个时钟周期；稳定后{why}每执行一次循环需要 {d[-1]} 个时钟周期。]")
    if cfg.get("snap"):
        o += snap_nonspec(cfg)
    return "\n".join(o) + "\n", P


def snap_nonspec(cfg):
    P = simulate(build(cfg["prog"], cfg["iters"], {}), cfg, False)
    ti = next(i for i, p in enumerate(P) if p.op == cfg["snap"] and p.it == 1)
    T = P[ti].wr
    shown = [i for i, p in enumerate(P) if p.issue <= T]
    o = [f"#step[{mk(cfg['snap_title'])}（第 {T} 拍结束时）的状态]"]
    later = [i for i in shown if P[i].it > 1]
    s = ""
    if later:
        s += f"第 {T} 拍第 2 次循环的 {'、'.join(P[i].op for i in later)} 也流出了。"
    s += "Regs[R1]、Regs[R2] 指进入循环时的值。"
    o.append(mk(s))
    o.append("")
    o.append("指令状态：")
    rows = []
    for i in shown:
        p = P[i]
        ex = rng(p.ex_s, p.ex_e) if p.ex_e <= T else (f"{p.ex_s} 起，执行中" if p.ex_s <= T else "")
        w = (p.wr if p.wr <= T else "") if p.cdb else ""
        rows.append([p.text + (f"（第 {p.it} 次）" if p.it > 1 else ""), p.issue, ex, w])
    o.append(table(("指令", "流出", "执行", "写结果"), rows))
    o.append("保留站：")
    f1 = ("Name", "Busy", "Op", "Vj", "Vk", "Qj", "Qk")
    o.append(table(f1, rs_rows(P, cfg, T, False, ("Add", "Mult"), f1)))
    o.append("load 和 store 缓冲：")
    f2 = ("Name", "Busy", "Address", "Qi")
    o.append(table(f2, rs_rows(P, cfg, T, False, ("Load", "Store"), f2)))
    o.append("寄存器状态：")
    row = ["Qi"]
    for r in cfg["fregs"]:
        ws = [i for i in shown if P[i].dest == r and P[i].wr > T]
        row.append(P[ws[-1]].rs if ws else "")
    o.append(table([""] + cfg["fregs"], [row]))
    return o


# ---------- 题目 ----------
SEQ = ["LD F0, 0(R1)", "MULTD F4, F0, F2", "LD F6, 0(R2)", "ADDD F8, F6, F4", "DIVD F10, F8, F6", "SD F6, 0(R2)"]
RS_A = dict(Load=2, Store=2, Add=2, Mult=2)
RS_B = dict(Load=3, Store=3, Add=3, Mult=2)
MD = ("MULTD", "commit")

SPEC = [
    dict(id="2023", no="5", regs={"R1": 200}, snap=MD,
         prog=["LD F0, 0(R1)", "LD F2, 50(R1)", "SUBD F4, F0, F2", "MULTD F6, F4, F2",
               "LD F8, 0(R2)", "ADDD F10, F8, F6", "DIVD F12, F10, F6", "SD 0(R2), F12"],
         lat=dict(load_first=8, load=4, store=4, add=4, mul=15, div=42),
         rs=dict(Load=2, Store=2, Add=3, Mult=2), rob=None),
    dict(id="2022", no="5", regs={"R1": 200}, snap=MD,
         prog=["LD F0, 0(R1)", "MULTD F2, F0, #3", "LD F4, 0(R2)", "ADDD F6, F4, F2",
               "LD F8, 0(R3)", "DIVDD F10, F8, F6", "SD 0(R1), F10"],
         lat=dict(load_first=8, load=4, store=4, add=2, mul=12, div=35),
         rs=RS_A, rob=10, rob_cols=("Entry", "Inst", "Busy", "State", "Dest", "Value")),
    dict(id="2020", no="4", snap=MD,
         prog=["LD F0, 0(R1)", "SUBD F4, F0, F2", "MULTD F6, F4, F2", "LD F8, 0(R2)",
               "ADDD F10, F8, F6", "DIVD F12, F10, F6", "SD 0(R2), F12"],
         lat=dict(load=2, store=2, add=2, mul=15, div=40), rs=RS_A),
    dict(id="2019", no="6", iters=2, snap=("MULTD", "write"),
         prog=["LD F2, 0(R1)", "MULTD F4, F2, F0", "LD F6, 0(R2)", "DIVD F8, F6, F10", "ADDD F6, F4, F8",
               "SD 0(R2), F6", "DADDI R1, R1, 8", "DADDI R2, R2, 8", "BNZ R3, R1, LOOP"],
         lat=dict(load=2, store=2, add=3, mul=10, div=40, int=1, br=1),
         rs=dict(Load=5, Store=5, Add=3, Mult=2), fregs=["F0", "F2", "F4", "F6", "F8", "F10"]),
    dict(id="2018", no="4", snap=MD, prog=SEQ, lat=dict(load=2, store=2, add=3, mul=10, div=45), rs=RS_A),
    dict(id="2013", no="5", snap=MD, prog=SEQ, lat=dict(load=2, store=2, add=4, mul=13, div=42), rs=RS_B,
         show_rs=False, rob_cols=("序号", "Inst", "Busy", "State", "Dest", "Value")),
    dict(id="2012", no="5", snap=MD, prog=SEQ, lat=dict(load=2, store=2, add=3, mul=15, div=50), rs=RS_B,
         show_rs=False, rob_cols=("序号", "Inst", "Busy", "State", "Dest", "Value")),
    dict(id="2011", no="4", snap=("MUL.D", "commit"),
         prog=["L.D F0, 0(R1)", "ADD.D F2, F0, #12", "MUL.D F4, F0, F2", "L.D F6, 0(R2)",
               "ADD.D F8, F6, F4", "DIV.D F10, F8, F6", "S.D 0(R2), F6"],
         lat=dict(load=2, store=2, add=3, mul=15, div=50), rs=dict(Load=2, Store=2, Add=3, Mult=2),
         rs_order=("Load", "Add", "Mult", "Store"), rs_hdr=("Name", "Busy", "OP", "Vj", "Vk", "Qj", "Qk", "Dest", "A"),
         rob_cols=("Entry", "Inst", "Busy", "State", "Dest", "Value")),
    dict(id="2010", no="4", snap=MD, prog=SEQ, lat=dict(load=2, store=2, add=2, mul=10, div=40), rs=RS_B,
         show_rs=False),
]

SAXPY9 = ["LD F2, 0(R1)", "MULTD F4, F2, F0", "LD F6, 0(R2)", "ADDD F6, F4, F6", "SD 0(R2), F6",
          "DADDI R1, R1, 8", "DADDI R2, R2, 8", "DSGTUI R3, R1, DONE", "BEQZ R3, LOOP"]
NONSPEC = [
    # 2009：延迟 + 1 = 执行拍数；浮点部件全流水；第 (1) 问保留站够用，第 (2) 问按题目给的个数
    dict(id="2009", no="6", prog=SAXPY9, iters=6, style="stall", t1="(1) 第一次循环",
         lat=dict(int=1, br=1, load=2, store=2, add=4, mul=7, div=25), rs1=None,
         rs=dict(Load=3, Store=3, Add=3, Mult=2), concl_head="",
         snap="DSGTUI", snap_title="(2) DSGTUI 写结果时", fregs=["F0", "F2", "F4", "F6"]),
    # 2007：图 1 的执行周期，部件不流水；load、store 在读写缓冲里执行 1 拍
    dict(id="2007", no="6", iters=10, style="span", t1="第一次循环", steady_title="每次循环的时钟周期",
         prog=["LD F2, 0(R1)", "MULTD F4, F2, F0", "LD F6, 0(R2)", "ADDD F6, F4, F6", "SD 0(R2), F6",
               "DADDI R1, R1, 8", "DADDI R2, R2, 8", "BNEQZ R3, R1, LOOP"],
         lat=dict(int=1, br=1, load=1, store=1, add=4, mul=15),
         units={"mem": (("load", "store"), True), "add": (("add",), False),
                "md": (("mul", "div"), False), "int": (("int", "br"), False)},
         unit_zh={"md": "乘法部件"},
         rs1=dict(Load=5, Store=5, Add=3, Mult=2, Int=5), concl_head=""),
]


def write(cfg, text):
    OUT.mkdir(parents=True, exist_ok=True)
    name = f"tomasulo-{cfg['id']}-{cfg['no'].replace('(', '-').replace(')', '')}.typ"
    with open(OUT / name, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    return name


def summary(P, spec):
    for p in P:
        if p.it > 2:
            break
        print(f"  {p.text:<22} it{p.it} rs={p.rs:<7} I={p.issue:<3} E={rng(p.ex_s, p.ex_e):<7} W={p.wr} C={p.commit}")


if __name__ == "__main__":
    for cfg in SPEC:
        text, P = gen_spec(cfg)
        print(write(cfg, text))
        summary(P, True)
    for cfg in NONSPEC:
        text, P = gen_nonspec(cfg)
        print(write(cfg, text))
        summary(P, False)
