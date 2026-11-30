"""循环展开与软件流水的计算器。

顺序发射流水线：每拍最多发射一条指令，读操作数在发射时。指令 c 用到指令 p 的结果时，
c 的发射拍 >= p 的发射拍 + 延迟 + 1，“延迟”就是题目说的“停顿几拍”。分支有延迟槽时，
分支后面那一拍要放一条指令，没放就空一拍。

能算的东西：
- 原循环每条指令的发射拍和停顿原因（simulate / loop_timing）；
- 展开 k 份、重命名寄存器、改偏移，再用表调度（list scheduling，按最晚发射拍排优先级，
  失败时回溯，所以“排不下”是穷举出来的）找零停顿的排法，从 k = 1 起找最少份数；
- 软件流水：按循环体里的顺序定每条指令属于第几次迭代，生成装入、循环体、排空代码，
  模拟稳定状态的拍数；穷举循环体里的全部顺序，求最少拍数；
- 超标量、VLIW：按每拍的槽位做同样的表调度。
每份生成的代码都用符号执行和原循环比对内存结果。

运行：python scripts/calc/unroll.py，结果写到 book/parts/gen/unroll-*.typ。
"""
import itertools
import math
import os
import re
import unicodedata
from fractions import Fraction

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GEN_DIR = os.path.join(ROOT, "book", "parts", "gen")

LD_OPS = {"LD", "L.D"}
SD_OPS = {"SD", "S.D"}
BR_OPS = {"BNZ", "BNEQZ", "BEQZ"}
INT_OPS = {"DADDI", "DADDUI", "SUBI", "DSUBI", "ADDI", "SGTI"}
MEM_RE = re.compile(r"^(-?\d+)\((R\d+)\)$")
REG_RE = re.compile(r"^[RF]\d+$")


# ---------------------------------------------------------------- 指令
class Ins:
    def __init__(self, op, args, label=None, copy=0, idx=None):
        self.op, self.args, self.label = op, list(args), label
        self.copy, self.idx = copy, idx
        self.after = False          # 排在本基址的 DADDI 之后，偏移已改
        if op in LD_OPS:
            self.kind = "LD"
        elif op in SD_OPS:
            self.kind = "SD"
        elif op in BR_OPS:
            self.kind = "BR"
        elif op in INT_OPS:
            self.kind = "INT"
        else:
            self.kind = "FP"
        self.mi = next((j for j, a in enumerate(self.args) if MEM_RE.match(a)), None)
        regs = [a for a in self.args if REG_RE.match(a)]
        if self.kind == "LD":
            self.dst, self.srcs = self.args[0], [self.base]
        elif self.kind == "SD":
            self.dst, self.srcs = None, regs + [self.base]
        elif self.kind == "BR":
            self.dst, self.srcs = None, regs
        else:
            self.dst, self.srcs = self.args[0], [a for a in self.args[1:] if REG_RE.match(a)]

    @property
    def base(self):
        return MEM_RE.match(self.args[self.mi]).group(2)

    @property
    def off(self):
        return int(MEM_RE.match(self.args[self.mi]).group(1))

    def clone(self, args=None):
        c = Ins(self.op, self.args if args is None else args, self.label, self.copy, self.idx)
        c.after = self.after
        return c

    def with_off(self, off):
        a = list(self.args)
        a[self.mi] = f"{off}({self.base})"
        return self.clone(a)

    def renamed(self, m):
        def sub(a):
            if a in m:
                return m[a]
            mm = MEM_RE.match(a)
            return a if not mm or mm.group(2) not in m else f"{mm.group(1)}({m[mm.group(2)]})"
        return self.clone([sub(a) for a in self.args])

    def is_update(self):
        return self.kind == "INT" and self.dst in self.srcs

    def imm(self):
        return int(self.args[-1].lstrip("#"))

    def step(self):
        """这条整数指令让目的寄存器变化多少。"""
        return -self.imm() if self.op in ("SUBI", "DSUBI") else self.imm()

    def with_imm(self, v):
        a = list(self.args)
        a[-1] = ("#" if a[-1].startswith("#") else "") + str(v)
        return self.clone(a)

    def freg(self):
        """指令涉及的浮点寄存器（写的优先，SD 取存的那个）。"""
        if self.dst and self.dst.startswith("F"):
            return self.dst
        return next((r for r in self.srcs if r.startswith("F")), None)

    def text(self):
        return self.op.ljust(6) + ",".join(self.args)

    def short(self):
        return self.op + " " + ",".join(self.args)


def parse(src):
    out = []
    for i, line in enumerate(src.strip().splitlines()):
        line = line.strip()
        label = None
        m = re.match(r"^(\w+):\s*(.*)$", line)
        if m:
            label, line = m.group(1), m.group(2)
        op, _, rest = line.partition(" ")
        out.append(Ins(op, [a.strip() for a in rest.split(",")], label, 0, i))
    return out


# ---------------------------------------------------------------- 延迟规则
def match(pat, x):
    return pat == "*" or any(p in (x.kind, x.op) for p in pat.split("|"))


def lat_of(rules, p, c):
    for a, b, lat, lab in rules:
        if match(a, p) and match(b, c):
            return lat, lab
    return 0, None


# ---------------------------------------------------------------- 停顿计算器
def simulate(seq, rules):
    """顺序发射。seq 里 None 表示空着的延迟槽。返回每项 (发射拍, 前面的停顿拍数, 原因)。"""
    last, t, out = {}, 0, []
    for x in seq:
        if x is None:
            t += 1
            out.append((t, 1, None))
            continue
        e, why = t + 1, None
        for r in x.srcs:
            if r in last:
                tp, p = last[r]
                lat, lab = lat_of(rules, p, x)
                if tp + lat + 1 > e:
                    e, why = tp + lat + 1, (p, r, lat, lab)
        out.append((e, e - t - 1, why))
        t = e
        if x.dst:
            last[x.dst] = (e, x)
    return out


def loop_timing(body, rules, slot, pre=(), trips=4):
    """稳定状态下一趟循环的时序。返回 rows=[(指令或 None, 拍, 停顿, 原因)]、
    每趟拍数，以及第 3、4 趟每条指令的绝对发射拍（算跨趟间隔用）。"""
    one = list(body) + ([None] if slot and body[-1].kind == "BR" else [])
    r = simulate(list(pre) + one * trips, rules)
    s = len(pre) + len(one) * (trips - 2)
    base = r[s - 1][0]
    rows = [(one[j], r[s + j][0] - base, r[s + j][1], r[s + j][2]) for j in range(len(one))]
    period = rows[-1][1]
    t_this = [r[s + j][0] - base for j in range(len(one))]
    t_next = [r[s + len(one) + j][0] - base if s + len(one) + j < len(r) else None
              for j in range(len(one))]
    return rows, period, one, t_this, t_next


# ---------------------------------------------------------------- 相关
def deps(seq, rules, order_gap=1):
    """一趟代码（程序顺序）里的相关。边 (i, j, w, info)：j 的发射拍 >= i 的发射拍 + w。
    访存指令用基址寄存器、DADDI 改基址寄存器，这一对不算相关（排到 DADDI 后面就改偏移）。"""
    E = []
    for j, v in enumerate(seq):
        for r in v.srcs:
            i = next((i for i in range(j - 1, -1, -1) if seq[i].dst == r), None)
            if i is None or (v.mi is not None and r == v.base and seq[i].is_update()):
                continue
            lat, lab = lat_of(rules, seq[i], v)
            E.append((i, j, lat + 1, ("raw", r, lat, lab)))
        for r in v.srcs:
            k = next((k for k in range(j + 1, len(seq)) if seq[k].dst == r), None)
            if k is None or (v.mi is not None and r == v.base and seq[k].is_update()):
                continue
            E.append((j, k, order_gap, ("war", r)))
        if v.dst:
            k = next((k for k in range(j + 1, len(seq)) if seq[k].dst == v.dst), None)
            if k is not None:
                E.append((j, k, 1, ("waw", v.dst)))
    # 整数指令都排在分支前面（延迟槽只放循环体里的运算和访存）
    b = next((i for i, x in enumerate(seq) if x.kind == "BR"), None)
    for i, x in enumerate(seq):
        if x.kind == "INT" and b is not None and i < b:
            E.append((i, b, 1, ("ctl",)))
    return E


# ---------------------------------------------------------------- 展开
def pointer_steps(seq):
    return {x.dst: x.step() for x in seq if x.is_update()}


def unroll(body, k):
    """展开成 k 份：浮点寄存器每份换一组新的偶数号（只读的常数寄存器共用），
    偏移按份数依次加步长，DADDI 的增量乘 k。返回 (代码, 每份的寄存器表)。"""
    core = [x for x in body if x.kind not in ("INT", "BR")]
    ctrl = [x for x in body if x.kind in ("INT", "BR")]
    steps = pointer_steps(body)
    written = []
    for x in core:
        if x.dst and x.dst.startswith("F") and x.dst not in written:
            written.append(x.dst)
    used = {int(a[1:]) for x in body for a in x.args if re.match(r"^F\d+$", a)}
    nxt = max(used) + 2
    nxt += nxt % 2
    out, maps = [], []
    for c in range(k):
        m = {}
        if c:
            for r in written:
                m[r] = f"F{nxt}"
                nxt += 2
        maps.append([m.get(r, r) for r in written])
        for x in core:
            y = x.renamed(m)
            y.copy = c
            if y.mi is not None:
                y = y.with_off(y.off + c * steps[y.base])
            out.append(y)
    for x in ctrl:
        out.append(x.with_imm(x.imm() * k) if x.is_update() else x.clone())
    return out, maps


# ---------------------------------------------------------------- 表调度
class Budget(Exception):
    pass


def bounds(seq, edges, L, slot):
    n = len(seq)
    b = next(i for i, x in enumerate(seq) if x.kind == "BR")
    bpos = L - 1 if slot else L
    succ = [[] for _ in range(n)]
    pred = [[] for _ in range(n)]
    for i, j, w, _ in edges:
        assert i < j
        succ[i].append((j, w))
        pred[j].append((i, w))
    lst = [L] * n
    lst[b] = bpos
    for i in reversed(range(n)):
        for j, w in succ[i]:
            lst[i] = min(lst[i], lst[j] - w)
    est = [1] * n
    est[b] = bpos
    for j in range(n):
        for i, w in pred[j]:
            est[j] = max(est[j], est[i] + w)
    return est, lst, pred, b, bpos


def schedule(seq, edges, L, slot, caps=None, cls=None, limit=3_000_000):
    """在 L 拍里排下 seq（分支固定在最后一拍，有延迟槽时在倒数第二拍）。
    按最晚发射拍从小到大挑可以发射的指令，排不下就回溯。返回每条指令的发射拍或 None。"""
    caps = caps or {"x": 1}
    cls = cls or (lambda x: "x")
    n = len(seq)
    est, lst, pred, b, bpos = bounds(seq, edges, L, slot)
    if any(est[i] > lst[i] for i in range(n)):
        return None
    cl = [cls(x) for x in seq]
    T = [0] * n
    prio = sorted(range(n), key=lambda i: (lst[i], seq[i].idx, seq[i].copy))
    nodes = [0]

    def feasible(t):
        rem = [i for i in range(n) if not T[i]]
        for c, cap in caps.items():
            ls = sorted(lst[i] for i in rem if cl[i] == c)
            for m, d in enumerate(ls, 1):
                if d < t or m > cap * (d - t + 1):
                    return False
        return True

    def ready(i, t):
        return all(T[p] and T[p] + w <= t for p, w in pred[i])

    def dfs(t):
        if all(T):
            return True
        if t > L:
            return False
        nodes[0] += 1
        if nodes[0] > limit:
            raise Budget
        if not feasible(t):
            return False
        R = [i for i in prio if not T[i] and est[i] <= t and (i != b or t == bpos) and ready(i, t)]
        if t == bpos and b not in R:
            return False
        per = []
        for c, cap in caps.items():
            must = (b,) if t == bpos and cl[b] == c else ()
            others = [i for i in R if cl[i] == c and i != b]
            opts = []
            for size in range(min(cap - len(must), len(others)), -1, -1):
                opts += [must + comb for comb in itertools.combinations(others, size)]
            per.append(opts)
        for choice in itertools.product(*per):
            ids = [i for g in choice for i in g]
            for i in ids:
                T[i] = t
            if dfs(t + 1):
                return True
            for i in ids:
                T[i] = 0
        return False

    return list(T) if dfs(1) else None


def sym_edges(seq):
    """各份是对称的：规定第 c 份的第一条指令排在第 c+1 份的第一条之前（只用于单发射）。"""
    firsts = {}
    for i, x in enumerate(seq):
        if x.kind not in ("INT", "BR"):
            firsts.setdefault(x.copy, i)
    cs = sorted(firsts)
    return [(firsts[a], firsts[b], 1, ("sym",)) for a, b in zip(cs, cs[1:])]


def place(seq, T):
    """按发射拍排好，排在 DADDI 之后（晚于它的拍）的访存指令改偏移。返回 [(拍, 指令)]。"""
    upd = {x.dst: T[i] for i, x in enumerate(seq) if x.is_update()}
    amt = pointer_steps(seq)
    out = []
    for i, x in enumerate(seq):
        y = x
        if x.mi is not None and x.base in upd and T[i] > upd[x.base]:
            y = x.with_off(x.off - amt[x.base])
            y.after = True
        out.append((T[i], i, y))
    out.sort(key=lambda p: (p[0], p[1]))
    return [(t, y) for t, _, y in out]


# ---------------------------------------------------------------- 符号执行
def effect(x, get, load, consts):
    if x.kind == "LD":
        return [("r", x.dst, load(get(x.base) + x.off))], None
    if x.kind == "SD":
        return [("m", get(x.base) + x.off, get(x.srcs[0]))], None
    if x.kind == "FP":
        return [("r", x.dst, (x.op,) + tuple(get(a) if REG_RE.match(a) else a for a in x.args[1:]))], None
    if x.kind == "INT":
        if x.op == "SGTI":
            return [("r", x.dst, int(get(x.srcs[0]) > consts[x.args[2]]))], None
        return [("r", x.dst, get(x.srcs[0]) + x.step())], None
    if x.op == "BNZ":
        return [], get(x.srcs[0]) != get(x.srcs[1])
    if x.op == "BNEQZ":
        return [], get(x.srcs[0]) != 0
    return [], get(x.srcs[0]) == 0          # BEQZ


def run(pro, body, epi, st, consts, cycles=False):
    """执行 装入 + 循环 + 排空。body 是指令表（延迟槽在分支后面，照常执行），
    cycles=True 时 body 是每拍一组的指令（同一拍先读后写）。返回 (内存, 循环趟数)。"""
    st, mem = dict(st), {}
    get = lambda r: st[r] if r in st else ("init", r)
    load = lambda a: mem.get(a, ("M", a))

    def apply(ws):
        for kind, a, v in ws:
            (st if kind == "r" else mem)[a] = v

    for x in pro:
        apply(effect(x, get, load, consts)[0])
    trips = 0
    while True:
        trips += 1
        assert trips < 1000
        taken = None
        for grp in (body if cycles else [[x] for x in body]):
            ws_all = []
            for x in grp:
                ws, br = effect(x, get, load, consts)
                ws_all += ws
                if br is not None:
                    taken = br
            apply(ws_all)
        if not taken:
            break
    for x in epi:
        apply(effect(x, get, load, consts)[0])
    return mem, trips


def init_state(body, N):
    steps = pointer_steps(body)
    st, consts = {}, {}
    for j, r in enumerate(sorted(steps)):
        st[r] = 100000 * (j + 1) + (8 * N if steps[r] < 0 else 0)
    br = next(x for x in body if x.kind == "BR")
    if br.op == "BNZ":
        a, b = br.srcs
        st[b] = st[a] + N * steps[a]
    elif br.op == "BNEQZ":
        a = br.srcs[0]
        assert steps[a] < 0
        st[a] = -steps[a] * N
    else:
        sg = next(x for x in body if x.op == "SGTI" and x.dst == br.srcs[0])
        r = sg.srcs[0]
        consts[sg.args[2]] = st[r] + steps[r] * (N - 1)
    return st, consts


def reference(body, N):
    st, consts = init_state(body, N)
    mem, trips = run([], body, [], st, consts)
    assert trips == N
    return mem


def check_same(body, N, pro, loop, epi, trips, cycles=False):
    st, consts = init_state(body, N)
    mem, t = run(pro, loop, epi, st, consts, cycles)
    assert t == trips, (t, trips)
    assert mem == reference(body, N), "生成的代码和原循环的结果不同"


# ---------------------------------------------------------------- 最少展开份数
def zero_stall(body, rules, slot, k):
    U, maps = unroll(body, k)
    E = deps(U, rules) + sym_edges(U)
    T = schedule(U, E, len(U), slot)
    return U, maps, T


def min_unroll(body, rules, slot, kmax=8):
    for k in range(1, kmax + 1):
        U, maps, T = zero_stall(body, rules, slot, k)
        if T:
            return k, U, maps, T
    raise AssertionError("展开 8 份还排不下")


def best_with_stalls(body, rules, slot):
    """不展开时最少要几拍（允许停顿）：L 从指令条数起逐拍加。"""
    U, _ = unroll(body, 1)
    n = len(U)
    for L in range(n, 3 * n):
        T = schedule(U, deps(U, rules), L, slot, caps={"x": 1})
        if T:
            return U, T, L


# ---------------------------------------------------------------- 软件流水
def is_core(x):
    return x.kind not in ("INT", "BR")


def raw_pairs(useq, rules):
    E = deps(useq, rules)
    return [(useq[i], useq[j], info) for i, j, w, info in E
            if info[0] == "raw" and is_core(useq[i]) and is_core(useq[j])]


def sp_stages(useq, order, rules):
    """循环体里生产者排在使用者前面，两者取同一次迭代；排在后面，生产者取下一次迭代。
    由此定出每条指令比 SD 超前几次迭代（级）。互相矛盾时返回 None。"""
    pos = {id(x): p for p, x in enumerate(order)}
    adj = {id(x): [] for x in useq if is_core(x)}
    for u, v, _ in raw_pairs(useq, rules):
        d = 0 if pos[id(u)] < pos[id(v)] else 1
        adj[id(u)].append((id(v), -d))
        adj[id(v)].append((id(u), d))
    sig = {}
    for s in adj:
        if s in sig:
            continue
        comp, stack = {s: 0}, [s]
        while stack:
            a = stack.pop()
            for b, d in adj[a]:
                if b in comp:
                    if comp[b] != comp[a] + d:
                        return None
                else:
                    comp[b] = comp[a] + d
                    stack.append(b)
        m = min(comp.values())
        for a, v in comp.items():
            sig[a] = v - m
    return sig


def sp_code(useq, order, sig, u):
    """生成装入代码、循环体、排空代码。每条带它处理的是第几次迭代：
    装入代码是绝对次数，循环体是 i 加几，排空代码是 n 减几。"""
    amt = pointer_steps(useq)
    upd_pos = {x.dst: p for p, x in enumerate(order) if x.is_update()}
    br = next(x for x in useq if x.kind == "BR")
    S = max(sig.values())

    def shift(x, j):
        return x.with_off(x.off + j * amt[x.base]) if x.mi is not None else x.clone()

    body = []
    for p, x in enumerate(order):
        if not is_core(x):
            body.append((x.clone(), None))
            continue
        s = sig[id(x)]
        y = shift(x, s)
        if x.mi is not None and p > upd_pos[x.base]:
            y = shift(x, s - 1)
            y.after = True
        body.append((y, s * u + x.copy))
    pro = []
    for t in range(1 - S, 1):
        for x in order:
            if is_core(x) and t + sig[id(x)] >= 1:
                J = t + sig[id(x)]
                pro.append((shift(x, J - 1), (J - 1) * u + x.copy + 1))
    assert br.op == "BNZ"
    a, bnd = br.srcs
    upd = next(x for x in useq if x.is_update() and x.dst == a)
    adj = Ins("DADDI", [bnd, bnd, ("#" if upd.args[-1].startswith("#") else "") + str(-S * amt[a])])
    epi = []
    for t in range(1, S + 1):
        for x in order:
            if is_core(x) and sig[id(x)] <= S - t:
                jr = t - 1 + sig[id(x)]
                epi.append((shift(x, jr), (S - 1 - jr) * u + (u - 1 - x.copy)))
    return pro, adj, body, epi, S


def expand_order(useq, base_idx, slot):
    """按原循环的指令编号给出顺序，每条换成它的各份。分支放在最后（有延迟槽时放倒数第二）。"""
    by = {}
    for x in useq:
        by.setdefault(x.idx, []).append(x)
    br = next(x for x in useq if x.kind == "BR")
    seq = [y for i in base_idx for y in sorted(by[i], key=lambda z: z.copy) if y.kind != "BR"]
    seq.insert(len(seq) - 1 if slot else len(seq), br)
    return seq


def canon_idx(body):
    """教材的排法：SD 在前，各级运算从后往前，LD 在最后，再接整数指令和分支。"""
    return [x.idx for x in reversed(body) if is_core(x)] + [x.idx for x in body if not is_core(x)]


def sp_eval(useq, order, rules, slot, u):
    if any(x.is_update() and order.index(x) > order.index(next(b for b in order if b.kind == "BR"))
           for x in order):
        return None
    sig = sp_stages(useq, order, rules)
    if sig is None:
        return None
    pro, adj, body, epi, S = sp_code(useq, order, sig, u)
    tim = loop_timing([y for y, _ in body], rules, slot, pre=[y for y, _ in pro] + [adj])
    return dict(order=order, sig=sig, pro=pro, adj=adj, body=body, epi=epi, S=S, tim=tim,
                period=tim[1], u=u)


def sp_min_period(body, rules, slot):
    """穷举循环体里的全部顺序，求软件流水循环体的最少拍数。"""
    U, _ = unroll(body, 1)
    br = next(x for x in U if x.kind == "BR")
    others = [x for x in U if x is not br]
    best = None
    for perm in itertools.permutations(others):
        order = list(perm)
        order.insert(len(order) - 1 if slot else len(order), br)
        r = sp_eval(U, order, rules, slot, 1)
        if r and (best is None or r["period"] < best):
            best = r["period"]
    return best


def rec_cycle(body, rules):
    """循环体拍数的下限来自“环”：生产者 → 使用者（至少延迟 + 1 拍），使用者读完以后
    下一次迭代的生产者才能改写这个寄存器（至少 1 拍）。返回拍数最多的环。"""
    core = [x for x in body if is_core(x)]
    G = {id(x): [] for x in core}
    for u, v, info in raw_pairs(body, rules):
        G[id(u)].append((v, info[2] + 1, 0, ("raw", u, v, info)))
        G[id(v)].append((u, 1, 1, ("war", v, u, info)))
    best = None
    order = {id(x): k for k, x in enumerate(core)}

    def dfs(start, x, path, delay, dist, seen):
        nonlocal best
        for y, d, ds, e in G[id(x)]:
            if y is start and dist + ds > 0:
                c = (math.ceil(Fraction(delay + d, dist + ds)), path + [e])
                if best is None or c[0] > best[0]:
                    best = c
            elif id(y) not in seen and order[id(y)] > order[id(start)]:
                dfs(start, y, path + [e], delay + d, dist + ds, seen | {id(y)})

    for s in core:
        dfs(s, s, [], 0, 0, {id(s)})
    return best


# ---------------------------------------------------------------- 少一份为什么排不下
def why_not(body, rules, slot, k):
    """k 份、零停顿时的必要条件：延迟槽放一条 SD，其余 SD 只能放在分支前面的不同拍上；
    从每条 SD 倒推它的相关链，得到每条指令最晚的发射拍；再从第 1 拍正推得到最早的发射拍。
    找出一段拍数 [a, b]：必须放进来的指令比拍数多（或某条指令最晚拍早于最早拍）。"""
    U, _ = unroll(body, k)
    n = L = len(U)
    E = deps(U, rules)
    est, lst0, pred, b, bpos = bounds(U, E, L, slot)
    sds = sorted((i for i, x in enumerate(U) if x.kind == "SD"), key=lambda i: U[i].copy)
    avail = sorted(p for p in range(L, 0, -1) if p != bpos)[-len(sds):]
    cap = dict(zip(sds, avail))
    lst = [L] * n
    lst[b] = bpos
    for i, p in cap.items():
        lst[i] = p
    succ = [[] for _ in range(n)]
    for i, j, w, _ in E:
        succ[i].append((j, w))
    for i in reversed(range(n)):
        for j, w in succ[i]:
            lst[i] = min(lst[i], lst[j] - w)
    for i in range(n):
        if lst[i] < max(est[i], 1):
            return dict(U=U, est=est, lst=lst, cap=cap, kind="single", who=[i], a=est[i], b=lst[i], E=E)
    for w in range(1, L + 1):
        for a in range(1, L - w + 2):
            bb = a + w - 1
            who = [i for i in range(n) if est[i] >= a and lst[i] <= bb]
            if len(who) > w:
                return dict(U=U, est=est, lst=lst, cap=cap, kind="window", who=who, a=a, b=bb, E=E)
    return None


# ---------------------------------------------------------------- 题目
# rules：(产生者, 使用者, 停顿拍数, 叫法)，按顺序取第一条匹配的；产生者、使用者写指令类别
# （LD、SD、FP、INT、BR）或操作码，“*”表示任意。没写到的相关不停顿。
# slot：分支后面有 1 个延迟槽（题目说“分支带来 1 个停顿周期”也按延迟槽处理）。
# 题目没说分支的处理时，展开题按做法框的约定：1 个延迟槽，改寄存器的整数指令和分支之间停顿 1 拍；
# 软件流水题只看题目给的数据相关延迟。
INT_BR = ("INT", "BR", 1, "整数指令到分支")

UNROLL = [
    dict(id="2019", no="5", slot=True, src="""
LOOP: LD F0,0(R1)
ADDD F0,F0,F2
LD F4,0(R2)
MULTD F4,F4,F2
ADDD F6,F4,F0
SD 0(R2),F4
SUBI R1,R1,8
SUBI R2,R2,8
BNEQZ R2,LOOP""", rules=[("LD", "*", 2, "LD 延迟"), ("ADDD", "*", 3, "ADDD 延迟"),
                          ("MULTD", "*", 4, "MULTD 延迟"), ("INT", "BR", 1, "条件设置与转移之间")]),
    dict(id="2013", no="4", slot=True, src="""
Loop: LD F0,0(R1)
ADDD F4,F0,F2
DIVD F6,F4,#3
SD F6,0(R1)
DADDI R1,R1,#-8
BNZ R1,R2,LOOP""", rules=[("LD", "FP", 2, "LOAD 到浮点计算"), ("FP", "FP", 3, "浮点计算到浮点计算"),
                           ("FP", "SD", 3, "浮点计算到 Store"), INT_BR]),
    dict(id="2012", no="4", slot=True, show_k1=True, src="""
Loop: LD F0,0(R1)
ADDD F4,F0,F2
SD F4,0(R1)
DADDI R1,R1,#-8
BNZ R1,R2,LOOP""", rules=[("LD", "FP", 1, "LOAD 到浮点计算"), ("FP", "FP", 3, "浮点计算到浮点计算"),
                           ("FP", "SD", 2, "浮点计算到 Store"), INT_BR]),
    dict(id="2007", no="4", slot=True, src="""
LOOP: LD F0,0(R1)
MULTD F0,F0,F2
LD F4,0(R2)
ADDD F0,F0,F4
SD 0(R2),F0
SUBI R1,R1,8
SUBI R2,R2,8
BNEQZ R1,LOOP""", rules=[("FP", "FP", 5, "浮点计算到其他浮点计算"), ("FP", "SD", 4, "浮点计算到 SD"),
                          ("LD", "FP", 1, "LD 到浮点计算"), INT_BR]),
    dict(id="A", no="4", slot=True, src="""
LOOP: LD F0,0(R1)
MULTD F0,F0,F2
LD F4,0(R2)
ADDD F0,F0,F4
SD 0(R2),F0
SUBI R1,R1,8
SUBI R2,R2,8
BNEQZ R1,LOOP""", rules=[("FP", "FP", 3, "浮点计算到其他浮点计算"), ("FP", "SD", 2, "浮点计算到 SD"),
                          ("LD", "FP", 1, "LD 到浮点计算"), INT_BR]),
]

R2022 = [("MULTD", "*", 4, "MULTD 到使用者"), ("LD", "FP", 2, "LD 到浮点运算"),
         ("SUBD", "*", 2, "浮点加减到使用者"), ("FP", "SD", 2, "浮点运算到 SD"), INT_BR]
R2023 = [("MULTD", "*", 4, "MULTD 到使用者"), ("LD", "FP", 3, "LD 到浮点运算"),
         ("SUBD", "*", 3, "浮点加减到使用者"), ("FP", "SD", 3, "浮点运算到 SD"), INT_BR]
SRC_2223 = """
LOOP: LD F0,0(R1)
LD F2,0(R3)
SUBD F4,F0,F2
MULTD F6,F4,F2
SD 0(R1),F6
DADDI R1,R1,#8
DADDI R3,R3,#8
BNZ R1,R2,LOOP"""
SRC_LAM = """
LOOP: LD F0,0(R1)
ADDD F4,F0,F2
MULTD F6,F4,#8
SD 0(R1),F6
DADDI R1,R1,-8
BNZ R1,R2,LOOP"""
R2020 = [("LD", "ADDD", 2, "LD 到 ADDD"), ("ADDD", "MULTD", 3, "ADDD 到 MULTD"),
         ("MULTD", "SD", 3, "MULTD 到 SD")]

# 软件流水。hint：书里循环体的顺序（原循环的指令编号，从 0 起）；程序会核对它的拍数是不是最少。
# ask：题目问什么，决定结论怎么写。fix：拍数不够时要不要继续展开软件流水循环。
SP = [
    dict(id="2023", no="7", slot=True, rules=R2023, src=SRC_2223, hint=[4, 3, 1, 5, 6, 2, 7, 0], unroll=True),
    dict(id="2022", no="7", slot=True, rules=R2022, src=SRC_2223, hint=[4, 3, 1, 5, 6, 2, 7, 0], unroll=True),
    dict(id="2020", no="8", slot=False, rules=R2020, src=SRC_LAM, unroll=True, ask="fix",
         urules=R2020 + [INT_BR]),
    dict(id="2019", no="7", slot=False, ask="solve", rules=[("DIV", "SD", 6, "DIV 到 SD")], src="""
LOOP: LD F0,0(R1)
ADDD F4,F0,F2
MULT F6,F4,#5
DIV F8,F6,F2
SD 0(R1),F8
DADDI R1,R1,#8
BNZ R1,R2,LOOP"""),
    dict(id="2018", no="8", slot=False, ask="fix", rules=[("LD", "ADDD", 2, "LD 到 ADDD"),
         ("ADDD", "MULTD", 2, "ADDD 到 MULTD"), ("MULTD", "SD", 3, "MULTD 到 SD")], src=SRC_LAM),
    dict(id="2013", no="8", slot=False, ask="dep", hint=[2, 5, 3, 1, 0, 4, 6, 7],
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
    dict(id="2012", no="8", slot=False, ask="dep", rules=[("MULTD", "*", 2, "MULTD 延迟")], src=SRC_LAM),
    dict(id="2011", no="8", slot=False, ask="fix", rules=[("L.D", "ADD.D", 1, "L.D 到 ADD.D"),
         ("ADD.D", "MUL.D", 2, "ADD.D 到 MUL.D"), ("MUL.D", "S.D", 3, "MUL.D 到 S.D")], src="""
LOOP: L.D F0,0(R1)
ADD.D F4,F0,F2
MUL.D F6,F4,#8
S.D 0(R1),F6
DADDI R1,R1,#8
BNZ R1,R2,LOOP"""),
    dict(id="2010", no="8", slot=False, ask="fix", rules=[("MULTD", "*", 5, "MULTD 延迟")], src=SRC_LAM),
    dict(id="2009", no="7", slot=False, ask="none", rules=[], names=("启动代码", "结束代码"), src="""
LOOP: LD F0,0(R1)
ADDD F4,F0,F2
MULTD F6,F4,#5
DIVD F10,F6,F8
SD F10,0(R1)
DSUBI R1,R1,#8
BNZ R1,R2,LOOP"""),
    dict(id="2007", no="7", slot=False, ask="none", rules=[], src="""
LOOP: LD F0,0(R1)
ADDD F4,F0,F2
MULTD F6,F4,#5
SD F6,0(R1)
DSUBI R1,R1,#8
BNZ R1,R2,LOOP"""),
]

SAXPY = dict(src="""
FOO: LD F2,0(R1)
MULTD F4,F2,F0
LD F6,0(R2)
ADDD F6,F4,F6
SD 0(R2),F6
ADDI R1,R1,#8
ADDI R2,R2,#8
SGTI R3,R1,done
BEQZ R3,FOO""", rules=[("FP", "FP", 3, "浮点计算到浮点计算"), ("FP", "SD", 2, "浮点计算到 SD"),
                        ("LD", "FP", 1, "LD 到浮点计算")], k=4)


# ---------------------------------------------------------------- 排版
CN = "零一两三四五六七八九"
HEAD = '#import "/book/lib.typ": *\n\n'


def dw(s):
    return sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in s)


def pad(s, w):
    return s + " " * max(1, w - dw(s))


def cline(label, text, comment):
    head = (label + ":").ljust(6) if label else " " * 6
    return (head + pad(text, 19) + ("; " + comment if comment else "")).rstrip()


def raw(lines):
    return "```\n" + "\n".join(lines) + "\n```"


def num(x):
    """精确小数（最多 3 位）；除不尽返回 None。"""
    x = Fraction(x)
    for d in range(4):
        if (x * 10 ** d).denominator == 1:
            return f"{float(x):.{d}f}"
    return None


def ratio(a, b):
    v = num(Fraction(a) / Fraction(b))
    a, b = num(a), num(b)
    return f"${a} / {b} = {v}$" if v else f"${a} / {b} approx {float(Fraction(a) / Fraction(b)):.2f}$"


def nm(x, body):
    """原循环里指令的叫法：操作码只出现一次就只写操作码，否则带上寄存器。"""
    o = body[x.idx]
    if sum(y.op == o.op for y in body) == 1:
        return o.op
    return f"{o.op} {o.freg() or o.dst}"


def sn(v):
    """文字里的负数用减号 −。"""
    return f"−{-v}" if v < 0 else str(v)


def reason(why):
    p, r, lat, lab = why
    return f"等 {r}（{lab} {lat}）" if lab else f"等 {r}"


def cyc(a, b):
    return str(a) if a == b else f"{a}–{b}"


def timed(rows, label, note=lambda x: ""):
    """带停顿的时序代码：停顿单独占一行，注释写拍数和原因。"""
    out, first = [], True
    for x, t, st, why in rows:
        if x is None:
            out.append(cline(None, "停顿 1 拍", pad(str(t), 6) + "延迟槽空"))
            continue
        if st:
            out.append(cline(None, f"停顿 {st} 拍", pad(cyc(t - st, t - 1), 6) + reason(why)))
        out.append(cline(label if first else None, x.text(), (pad(str(t), 4) + note(x)).rstrip()))
        first = False
    return out


def verify(*parts):
    """验证材料：打印版不印。"""
    return "#verify[\n" + "\n\n".join(parts) + "\n]"


def table3(hdr, rows):
    lines = [f"#three-line(", f"  columns: {len(hdr)},", "  (" + ", ".join(f"[{h}]" for h in hdr) + "),"]
    lines += ["  " + ", ".join(f"[{c}]" for c in r) + "," for r in rows]
    return "\n".join(lines + [")"])


class Steps:
    def __init__(self, part=None):
        self.part, self.n = part, 0

    def __call__(self, title):
        self.n += 1
        return f"#step[{f'({self.part}) ' if self.part else f'{self.n}. '}{title}]"


def pick(lst):
    return "、".join(lst[:-1]) + " 和 " + lst[-1] if len(lst) > 1 else lst[0]


# ---------------------------------------------------------------- 循环展开题
def why_text(body, rules, slot, kk):
    """少一份为什么排不下，按 why_not 找到的矛盾写成文字。"""
    r = why_not(body, rules, slot, kk)
    assert r, "找不到排不下的理由"
    U, est, lst, cap, E = r["U"], r["est"], r["lst"], r["cap"], r["E"]
    n = len(U)
    br = next(x for x in U if x.kind == "BR")
    caps = sorted(cap.values())
    if kk == 1:
        head = f"只有 1 份时共 {n} 条指令：{br.op} 在第 {n - 1} 拍，第 {n} 拍是延迟槽。"
    else:
        head = (f"展开成 {kk} 份共 {n} 条：{br.op} 在第 {n - 1} 拍，延迟槽第 {n} 拍放一条 SD，"
                f"另{CN[len(caps) - 1]}条 SD 最晚在第 {'、'.join(map(str, caps[:-1]))} 拍。")
    name = lambda i: nm(U[i], body)

    def back(i):                       # 从 i 沿着卡住它的相关一直走到 SD
        ch = [i]
        while True:
            c = ch[-1]
            nx = next((j for a, j, w, _ in E if a == c and lst[c] == lst[j] - w), None)
            if nx is None:
                return ch[::-1]
            ch.append(nx)

    def fwd(i):                        # 从 i 往回找最早拍的来历，一直到第 1 拍
        ch = [i]
        while est[ch[-1]] > 1:
            c = ch[-1]
            ch.append(next(a for a, j, w, _ in E if j == c and est[a] + w == est[c]))
        return ch[::-1]

    who = r["who"]
    if r["kind"] == "single" or r["a"] == 1:
        by_sd = {}
        for i in sorted(who, key=lambda i: (lst[i], i)):
            ch = back(i)
            by_sd.setdefault(ch[0], []).append(ch)
        parts = []
        for sd, chs in by_sd.items():
            ch = chs[0]
            cut = next((m for m, j in enumerate(ch) if lst[j] < 1), len(ch) - 1)
            ch = ch[:cut + 1]
            tail = [c[-1] for c in chs] if cut == len(chs[0]) - 1 else [ch[-1]]
            s = f"SD 在第 {lst[sd]} 拍时，它的 " if kk > 1 else f"SD 最晚在第 {lst[sd]} 拍，它的 "
            bits = [f"{name(j)} 最晚在第 {sn(lst[j])} 拍" for j in ch[1:-1]]
            bits.append(f"{pick([name(j) for j in tail])} 最晚在第 {sn(lst[ch[-1]])} 拍")
            parts.append(s + "，".join(bits))
        text = head + "；".join(parts)
        if r["kind"] == "single":
            return text + "，排不下。"
        ops = {U[i].op for i in who}
        what = f"这 {len(who)} 条 {ops.pop()} " if len(ops) == 1 else f"这 {len(who)} 条指令"
        return text + f"。{what}都要排进前 {r['b']} 拍，排不下。"
    ch = fwd(who[0])
    lead = f"{name(ch[0])} 在第 1 拍时，" + "".join(f"{name(j)} 最早第 {est[j]} 拍，" for j in ch[1:-1])
    room = f"第 {cyc(r['a'], r['b'])} 拍只能放 {r['b'] - r['a'] + 1} 条"
    if slot and r["a"] == r["b"] == n:
        room = f"第 {n} 拍是延迟槽，只能放一条"
    return head + lead + f"{pick([name(i) for i in who])} 最早第 {r['a']} 拍；可是{room}，排不下。"


def code_notes(order, slot, amt):
    """调度后代码每行的注释：第几份，延迟槽，基址已改。"""
    seen, notes = set(), {}
    for p, y in enumerate(order):
        if not is_core(y):
            continue
        extra = []
        if slot and p == len(order) - 1:
            extra.append("延迟槽")
        if y.after and y.base not in seen:
            seen.add(y.base)
            a = amt[y.base]
            extra.append(f"{y.base} 已{'减' if a < 0 else '加'} {abs(a)}")
        notes[id(y)] = f"第 {y.copy + 1} 份" + (f"（{'，'.join(extra)}）" if extra else "")
    return lambda x: notes.get(id(x), "")


def unroll_table(U, T, rules, body):
    groups = {}
    for i, j, w, info in deps(U, rules):
        if info[0] == "raw" and info[2] > 0:
            groups.setdefault((U[i].idx, U[j].idx), []).append((T[i], T[j], info[2]))
    rows = []
    for (a, b), ps in sorted(groups.items(), key=lambda kv: min(kv[1])):
        ps.sort()
        lab = f"{nm(body[a], body)} → {nm(body[b], body)}"
        if body[a].kind != "INT" and nm(body[a], body) == body[a].op:
            lab += f"（{body[a].dst}）"
        gaps = [q - p - 1 for p, q, _ in ps]
        assert min(gaps) >= ps[0][2]
        rows.append([lab, "、".join(f"{p}→{q}" for p, q, _ in ps), "、".join(map(str, gaps)), str(ps[0][2])])
    return table3(["相关", "发射拍", "隔开的拍数", "要求停顿"], rows)


def render_unroll(P, rules, part=None):
    body = parse(P["src"])
    slot = True
    st = Steps(part)
    out = []
    rows, p0, *_ = loop_timing(body, rules, slot)
    out.append(st(f"原循环每次迭代 {p0} 拍，其中 {p0 - len(body)} 拍停顿"))
    out.append(verify(raw(timed(rows, body[0].label))))

    if P.get("show_k1"):
        U1, T1, L1 = best_with_stalls(body, rules, slot)
        order1 = [y for _, y in place(U1, T1)]
        rows1, p1, *_ = loop_timing(order1, rules, slot)
        assert p1 == L1 > len(order1)
        check_same(body, 6, [], order1, [], 6)
        x, t, s, why = next(r for r in rows1 if r[0] is not None and r[2])
        pi, xi = order1.index(why[0]), order1.index(x)
        mid = [nm(y, body) for y in order1[pi + 1:xi]]
        out.append(st(f"只调度不展开还剩 {p1 - len(order1)} 拍停顿"))
        out.append(verify(raw(timed(rows1, body[0].label)),
                          f"{nm(why[0], body)} 和 {nm(x, body)} 之间要隔 {why[2]} 拍，能放进去的只有 "
                   f"{pick(mid)} {CN[len(mid)] if len(mid) < 10 else len(mid)} 条，所以要展开。"))

    k, U, maps, T = min_unroll(body, rules, slot)
    order = [y for _, y in place(U, T)]
    rows, pk, *_ = loop_timing(order, rules, slot)
    assert pk == len(order) and not any(r[2] for r in rows), "调度后还有停顿"
    assert [r[1] for r in rows] == sorted(T)
    check_same(body, 4 * k, [], order, [], 4)
    upd = [x for x in U if x.is_update()]
    regs = "，".join(f"第 {c + 1} 份用 {'、'.join(m)}" for c, m in enumerate(maps))
    inc = "、".join(dict.fromkeys(x.op for x in upd))
    out.append(st(f"至少展开成 {k} 份（展开 {k - 1} 次）"))
    out.append(verify(why_text(body, rules, slot, k - 1)))
    out.append(f"{regs}；{inc} 的增量改成 {upd[0].args[-1].lstrip('#')}。")
    out.append(st(f"展开成 {k} 份并调度"))
    out.append(raw(timed(rows, body[0].label, code_notes(order, slot, pointer_steps(U)))))
    out.append(verify("每对相关隔开的拍数：", unroll_table(U, T, rules, body)))
    concl = (f"展开成 {k} 份，循环体 {pk} 拍算 {k} 个元素，每个元素平均 {num(Fraction(pk, k))} 拍"
             f"（原来 {p0} 拍），没有停顿。")
    return out, concl


# ---------------------------------------------------------------- 综合题的软件流水部分
def sp_solve(P, u=1):
    body = parse(P["src"])
    U, maps = unroll(body, u)
    order = expand_order(U, P.get("hint") or canon_idx(body), P["slot"])
    r = sp_eval(U, order, P["rules"], P["slot"], u)
    assert r, "这个顺序定不出级"
    N = u * (r["S"] + 3)
    check_same(body, N, [y for y, _ in r["pro"]] + [r["adj"]], [y for y, _ in r["body"]],
               [y for y, _ in r["epi"]], N // u - r["S"])
    r.update(src=body, U=U, maps=maps)
    return r


def it_name(k, var="i"):
    return f"{var}" if k == 0 else f"{var}+{k}" if var == "i" else f"{var}-{k}"


def render_sp(P, part=None):
    r = sp_solve(P)
    body, U, sig, S = r["src"], r["U"], r["sig"], r["S"]
    rules, slot = P["rules"], P["slot"]
    rows, period, one, t_this, t_next = r["tim"]
    best = sp_min_period(body, rules, slot)
    assert period == best, (period, best)
    n = len(one) - one.count(None)
    st = Steps(part)
    out = []
    order = r["order"]
    groups = {}
    for x in order:
        if is_core(x):
            groups.setdefault(sig[id(x)], []).append(nm(x, body))
    out.append(st("软件流水的分级"))
    text = f"共 {S + 1} 级。循环体里 " + "，".join(
        f"{pick(groups[s])} 取第 ${it_name(s)}$ 次" for s in sorted(groups)) + "。"
    for w in [x for x in U if is_core(x) and x.dst]:
        readers = [v for v in U if is_core(v) and w.dst in v.srcs and v is not w]
        low = [v for v in readers if sig[id(v)] < sig[id(w)]]
        if len(readers) > 1 and low:
            text += (f"{w.dst} 既给 {pick([nm(v, body) for v in readers])} 用，本趟的 {nm(low[0], body)} "
                     f"先读完第 ${it_name(sig[id(low[0])])}$ 次的 {w.dst}，{nm(w, body)} 再装入第 "
                     f"${it_name(sig[id(w)])}$ 次的值。")
    out.append(text)
    out.append(st("装入代码"))
    out.append(raw([cline(None, y.text(), f"第 {j} 次") for y, j in r["pro"]]
                   + [cline(None, r["adj"].text(), f"循环体少执行 {S} 次")]))
    out.append(st("循环体"))
    its = {id(y): j for y, j in r["body"]}
    amt = pointer_steps(U)
    seen = set()

    def note(x):
        if not is_core(x):
            return ""
        extra = []
        if slot and x is r["body"][-1][0]:
            extra.append("延迟槽")
        if x.after and x.base not in seen:
            seen.add(x.base)
            extra.append(f"{x.base} 已{'减' if amt[x.base] < 0 else '加'} {abs(amt[x.base])}")
        return f"第 {it_name(its[id(x)])} 次" + (f"（{'，'.join(extra)}）" if extra else "")
    out.append(raw(timed(rows, body[0].label, note)))
    out.append(st("排空代码"))
    out.append(raw([cline(None, y.text(), f"第 {it_name(d, 'n')} 次") for y, d in r["epi"]]))
    chk = [st("核对循环体里的相关间隔")]
    pos = {id(x): j for j, x in enumerate(one) if x is not None}
    busy = set(t_this[j] for j, x in enumerate(one) if x is not None) | \
        set(t_next[j] for j, x in enumerate(one) if x is not None)
    trows = []
    for a, b, info in raw_pairs(U, rules):
        ya, yb = r["body"][order.index(a)][0], r["body"][order.index(b)][0]
        d = sig[id(a)] - sig[id(b)]
        ta, tb = t_this[pos[id(ya)]], (t_this if d == 0 else t_next)[pos[id(yb)]]
        gap = tb - ta - 1
        stalls = gap - sum(ta < t < tb for t in busy)
        assert gap >= info[2]
        where = f"第 {ta} 拍 → " + (f"第 {tb} 拍" if d == 0 else f"下一趟第 {tb - period} 拍")
        lab = f"{nm(a, body)} → {nm(b, body)}" + ("" if nm(a, body) != a.op else f"（{a.dst}）")
        trows.append([lab, where, f"{gap} 拍" + (f"（含 {stalls} 拍停顿）" if stalls else ""), str(info[2])])
    chk.append(table3(["相关", "位置", "实际隔开", "要求停顿"], trows))
    extra = None
    if period > n:
        D, cyc_edges = rec_cycle(body, rules)
        assert D == period
        k0 = next(j for j, e in enumerate(cyc_edges) if e[0] == "war")
        cyc_edges = cyc_edges[k0:] + cyc_edges[:k0]
        bits = []
        for kind, a, b, info in cyc_edges:
            if kind == "war":
                bits.append(f"{nm(a, body)} 读完 {info[1]}，下一次迭代的 {nm(b, body)} 才能改写它，至少晚 1 拍")
            else:
                bits.append(f"{nm(a, body)} 到 {nm(b, body)} 至少晚 {info[2] + 1} 拍")
        chk.append("；".join(bits) + f"。每次迭代都要走完这一圈，循环体每趟至少 {D} 拍，"
                   f"{n} 条指令要停顿 {D - n} 拍。")
        r2 = sp_solve(P, u=2)
        n2 = len(r2["body"])
        if r2["period"] == n2:
            extra = (n2, r2["period"])
    out.append(verify(*chk))
    return out, period, n, extra


# ---------------------------------------------------------------- SAXPY：超标量和 VLIW
def multi_check(placed, rules, L):
    """多发射：同一拍里先读后写；每个读到的结果都要满足延迟（连看两趟）。"""
    seq = [(t + it * L, y) for it in range(2) for t, y in placed]
    last = {}
    for c in sorted({t for t, _ in seq}):
        grp = [y for t, y in seq if t == c]
        for y in grp:
            for r in y.srcs:
                if r in last:
                    tp, p = last[r]
                    assert c >= tp + lat_of(rules, p, y)[0] + 1, (y.text(), p.text())
        for y in grp:
            if y.dst:
                last[y.dst] = (c, y)


def multi_issue(body, rules, k, caps, cls):
    U, _ = unroll(body, k)
    E = deps(U, rules, order_gap=0)
    lb = max(math.ceil(sum(cls(x) == c for x in U) / cap) for c, cap in caps.items())
    proven = True
    for L in range(lb, 4 * len(U)):
        try:
            T = schedule(U, E, L, False, caps, cls, limit=400_000)
        except Budget:
            T, proven = None, False
        if T:
            break
    # 拍数不变的前提下，让 LD 都排在改它基址的 ADDI 之前，表里的偏移少改几处
    upd = {x.dst: j for j, x in enumerate(U) if x.is_update()}
    late = [(i, upd[x.base], 1, ("late",)) for i, x in enumerate(U) if x.kind == "LD" and x.base in upd]
    try:
        T = schedule(U, E + late, L, False, caps, cls, limit=400_000) or T
    except Budget:
        pass
    placed = place(U, T)
    multi_check(placed, rules, L)
    groups = [[y for t, y in placed if t == c] for c in range(1, L + 1)]
    check_same(body, 4 * k, [], groups, [], 4, cycles=True)
    return L, placed, proven


def render_saxpy():
    P = SAXPY
    body, rules, k = parse(P["src"]), P["rules"], P["k"]
    out = []
    rows, p1, *_ = loop_timing(body, rules, False)
    out.append(f"#step[(1) 单流水线：每个 Y {p1} 拍，其中 {p1 - len(body)} 拍停顿]")
    out.append(verify(raw(timed(rows, body[0].label))))

    U, _ = unroll(body, k)
    T = schedule(U, deps(U, rules) + sym_edges(U), len(U), False)
    assert T
    order = [y for _, y in place(U, T)]
    rows2, p2, *_ = loop_timing(order, rules, False)
    assert p2 == len(order) and not any(r[2] for r in rows2)
    check_same(body, 4 * k, [], order, [], 4)
    out.append(f"#step[(2) 展开 {k} 次并调度：{p2} 拍]")
    out.append(raw(timed(rows2, body[0].label)))
    out.append(f"每个 Y 要 {ratio(p2, k)} 拍，加速比 {ratio(p1, Fraction(p2, k))}。")
    res = [p2]

    machines = [
        ("两路超标量", {"I": 1, "F": 1}, lambda x: "F" if x.kind == "FP" else "I",
         [("I", "整数指令"), ("F", "浮点指令")]),
        ("VLIW", {"M": 2, "F": 2, "I": 1},
         lambda x: "M" if x.kind in ("LD", "SD") else "F" if x.kind == "FP" else "I",
         [("M", "访存 1"), ("M", "访存 2"), ("F", "浮点 1"), ("F", "浮点 2"), ("I", "整数")]),
    ]
    for no, (title, caps, cls, cols) in zip(("(3)", "(4)"), machines):
        L, placed, proven = multi_issue(body, rules, k, caps, cls)
        assert proven
        res.append(L)
        out.append(f"#step[{no} {title}：{L} 拍]")
        cells = [f"[拍]"] + [f"[{h}]" for _, h in cols]
        for c in range(1, L + 1):
            grp = {key: [y for t, y in placed if t == c and cls(y) == key] for key in caps}
            cells.append(f"[{c}]")
            for key, _ in cols:
                cells.append(f"[`{grp[key].pop(0).short()}`]" if grp[key] else "[]")
        w = len(cols) + 1
        lines = [f"#table(columns: {w}, stroke: 0.4pt, align: center,"]
        lines += ["  " + ", ".join(cells[i:i + w]) + "," for i in range(0, len(cells), w)]
        out.append("\n".join(lines) + "\n)")
        out.append(f"每个 Y 要 {ratio(L, k)} 拍，加速比 {ratio(p1, Fraction(L, k))}。")

    per = [Fraction(x, k) for x in res]
    sp = lambda x: ratio(p1, x).split("= ")[-1].split("approx ")[-1].rstrip("$")
    out.append(f"#concl[单流水线每个 Y {p1} 拍；展开调度后 {num(per[0])} 拍（加速比 {sp(per[0])}）；"
               f"两路超标量 {num(per[1])} 拍（加速比 {sp(per[1])}）；VLIW {num(per[2])} 拍（加速比 {sp(per[2])}）。]")
    return out


# ---------------------------------------------------------------- 生成
def write(name, parts):
    os.makedirs(GEN_DIR, exist_ok=True)
    with open(os.path.join(GEN_DIR, name), "w", encoding="utf-8", newline="\n") as f:
        f.write(HEAD + "\n\n".join(parts) + "\n")


def render_all():
    for P in UNROLL:
        out, concl = render_unroll(P, P["rules"])
        write(f"unroll-{P['id']}-{P['no']}.typ", out + [f"#concl[{concl}]"])
    for P in SP:
        if not P.get("unroll"):
            continue
        out1, c1 = render_unroll(P, P.get("urules", P["rules"]), part="1")
        out2, period, n, extra = render_sp(P, part="2")
        if P.get("ask") == "fix":
            c2 = f"软件流水循环体每次迭代 {period} 拍，真数据冲突带来的停顿已经消除，不需要再调度。"
        elif period == n:
            c2 = f"软件流水循环体每次迭代 {period} 拍，没有停顿。"
        else:
            c2 = f"软件流水循环体每次迭代 {period} 拍，含 {period - n} 拍停顿"
            c2 += (f"；把软件流水循环再展开 1 次可以消除，一趟 {extra[0]} 拍做 2 个元素。" if extra else "。")
        write(f"unroll-{P['id']}-{P['no']}.typ", out1 + out2 + [f"#concl[(1) {c1}(2) {c2}]"])
    write("unroll-saxpy.typ", render_saxpy())


def main():
    """生成全部片段。"""
    render_all()


if __name__ == "__main__":
    main()
