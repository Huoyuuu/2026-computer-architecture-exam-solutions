"""循环相关分析。

每道题写成数据：原循环（下标是循环变量加常数，支持二维数组）和手写的改写代码。
程序按执行顺序模拟一段迭代，找出全部真相关、反相关、输出相关：
- 真相关：读到的是哪次写的值（最后一次写），被覆盖之前没被读的值不算；
- 反相关：读之后、同一元素的下一次写（同一条语句自己的写不算）；
- 输出相关：同一元素前后两次写。
再按真相关图里有没有包含循环间边的环判断能否并行；
改写代码要整段执行一遍和原循环比较结果，并检查每个并行循环没有循环携带相关。
输出 book/parts/gen/dep-<id>-<no>.typ（展开、相关表、能否并行）和 dep-<id>-<no>-code.typ（改写代码、结论）。
"""
import itertools
import os
import re
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GEN = os.path.join(ROOT, "book", "parts", "gen")
SUB = re.compile(r"([A-Za-z]\w*)\s*\[([^\]]*)\]")
TYPES = {"true": "真相关", "anti": "反相关", "output": "输出相关"}
PRIME = ["", "′", "″", "‴"]


# ---------- 语句 ----------

def parse_part(p, vars):
    p = p.replace(" ", "")
    names = [v for v in vars if re.search(r"\b%s\b" % v, p)]
    assert len(names) <= 1, p
    env = {x: 0 for x in vars}
    off = eval(p, {}, env)
    if names:
        env[names[0]] = 1
        assert eval(p, {}, env) == off + 1, "下标必须是循环变量加常数：" + p
        return (names[0], off)
    return (None, off)


def render_part(v, off):
    if v is None:
        return str(off)
    return v if off == 0 else "%s%+d" % (v, off)


def render_elem(arr, parts):
    return "%s[%s]" % (arr, ",".join(render_part(v, o) for v, o in parts))


class Stmt:
    def __init__(self, text, name="", vars=()):
        self.text, self.name, self.vars = text.strip(), name, tuple(vars)
        lhs, rhs = self.text.split("=", 1)
        w = SUB.fullmatch(lhs.strip())
        self.write = (w[1], tuple(parse_part(p, vars) for p in w[2].split(",")))
        self.reads = []
        for m in SUB.finditer(rhs):
            acc = (m[1], tuple(parse_part(p, vars) for p in m[2].split(",")))
            if acc not in self.reads:
                self.reads.append(acc)
        py = SUB.sub(lambda m: "M[%r][(%s,)]" % (m[1], m[2]), self.text)
        self.code = compile(py, "<stmt>", "exec")

    def shifted(self, dist):
        """把语句平移 dist 次迭代后的文字（下标写成紧凑形式）。"""
        sh = dict(zip(self.vars, dist))

        def f(m):
            parts = [parse_part(p, self.vars) for p in m[2].split(",")]
            return render_elem(m[1], [(v, o + sh.get(v, 0) if v else o) for v, o in parts])
        return SUB.sub(f, self.text)


def elem(parts, env):
    return tuple(env[v] + o if v else o for v, o in parts)


# ---------- 相关分析 ----------

def analyze(stmts, vars, K=5):
    """模拟 (2K+1)^维数 次迭代，返回以中间那次迭代为源的相关和“被覆盖”说明。"""
    nd = len(vars)
    mid = (K,) * nd
    last_w, readers, log = {}, defaultdict(list), defaultdict(list)
    deps = []

    def add(t, src, dst, e):
        if src[0] != mid:
            return
        s = stmts[src[1]]
        env = dict(zip(vars, src[0]))
        acc = [a for a in [s.write] + s.reads if (a[0], elem(a[1], env)) == e][0]
        rel = render_elem(e[0], [(v, c - env[v]) if v else (None, c) for (v, _), c in zip(acc[1], e[1])])
        d = (t, src[1], dst[1], tuple(b - a for a, b in zip(src[0], dst[0])), rel)
        if d not in deps:
            deps.append(d)

    for it in itertools.product(range(2 * K + 1), repeat=nd):
        env = dict(zip(vars, it))
        for si, s in enumerate(stmts):
            inst = (it, si)
            for a in s.reads:
                e = (a[0], elem(a[1], env))
                if e in last_w:
                    add("true", last_w[e], inst, e)
                if inst not in readers[e]:
                    readers[e].append(inst)
                    log[e].append(("r", inst))
            e = (s.write[0], elem(s.write[1], env))
            for r in readers[e]:
                if r != inst:
                    add("anti", r, inst, e)
            if e in last_w:
                add("output", last_w[e], inst, e)
            readers[e] = [inst] if inst in readers[e] else []
            last_w[e] = inst
            log[e].append(("w", inst))

    # 被覆盖之前没被读的写：之后的读取读到的是覆盖它的那次写
    kills = []
    for e, ev in log.items():
        ws = [i for i, (k, _) in enumerate(ev) if k == "w"]
        for a, b in zip(ws, ws[1:]):
            w, w2 = ev[a][1], ev[b][1]
            if w[0] != mid or any(k == "r" for k, _ in ev[a + 1:b]):
                continue
            nxt = ws[ws.index(b) + 1] if ws.index(b) + 1 < len(ws) else len(ev)
            rs = [i for k, i in ev[b + 1:nxt] if k == "r"]
            if rs:
                env = dict(zip(vars, w[0]))
                parts = stmts[w[1]].write[1]
                rel = render_elem(e[0], [(v, c - env[v]) if v else (None, c) for (v, _), c in zip(parts, e[1])])
                dd = lambda x: tuple(q - p for p, q in zip(w[0], x[0]))
                kills.append((w[1], rel, (w2[1], dd(w2)), [(r[1], dd(r)) for r in rs]))
    return deps, kills


def carried(d):
    return any(d[3])


def label(stmts, vars, si, dist):
    name = stmts[si].name
    if len(vars) == 1:
        return name + PRIME[dist[0]]
    if dist[:-1] == (0,) * (len(vars) - 1) and dist[-1] in (0, 1):
        return name + PRIME[dist[-1]]
    return "%s(%s)" % (name, ",".join(render_part(v, o) for v, o in zip(vars, dist)))


def scope(vars, dist):
    if not any(dist):
        return "循环内"
    if len(vars) == 1:
        return "循环间（距离 %d）" % dist[0]
    lv = vars[[i for i, x in enumerate(dist) if x][0]]
    return "循环间（$%s$ 循环，距离 $(%s)$）" % (lv, ", ".join(map(str, dist)))


def recurrences(stmts, deps):
    """真相关图里含循环间边的强连通分量。"""
    n = len(stmts)
    reach = [[False] * n for _ in range(n)]
    for t, a, b, _, _ in deps:
        if t == "true":
            reach[a][b] = True
    for k in range(n):
        for i in range(n):
            for j in range(n):
                reach[i][j] = reach[i][j] or (reach[i][k] and reach[k][j])
    seen, recs = set(), []
    for i in range(n):
        if i in seen:
            continue
        comp = [j for j in range(n) if j == i or (reach[i][j] and reach[j][i])]
        seen.update(comp)
        edges = [d for d in deps if d[0] == "true" and d[1] in comp and d[2] in comp]
        if any(carried(d) for d in edges):
            recs.append((comp, edges))
    return recs


# ---------- 执行与改写检查 ----------

class Arr(dict):
    def __init__(self, name):
        super().__init__()
        self.name = name

    def __missing__(self, k):
        return hash((self.name, k)) % 1000003 + 1


def S(text, comment=""):
    return ("s", text, comment)


def For(var, lo, hi, body, seq=False, copy=False, comment=""):
    return ("for", var, lo, hi, body, seq, copy, comment)


def run(prog):
    M = type("Mem", (dict,), {"__missing__": lambda self, k: self.setdefault(k, Arr(k))})()

    def ex(items, env, vs):
        for it in items:
            if it[0] == "s":
                exec(Stmt(it[1], vars=vs).code, env)
                continue
            v, body = it[1], it[4]
            if all(b[0] == "s" for b in body):
                codes = [Stmt(b[1], vars=vs + (v,)).code for b in body]
                for x in range(it[2], it[3] + 1):
                    env[v] = x
                    for c in codes:
                        exec(c, env)
            else:
                for x in range(it[2], it[3] + 1):
                    env[v] = x
                    ex(body, env, vs + (v,))
    ex(prog, {"M": M}, ())
    return M


def innermost(loop, vars=()):
    vars = vars + (loop[1],)
    body = loop[4]
    if len(body) == 1 and body[0][0] == "for":
        return innermost(body[0], vars)
    assert all(b[0] == "s" for b in body)
    return [Stmt(b[1], vars=vars) for b in body], vars


def check_rewrite(q):
    orig, rew = run(q["loop"]), run(q["rewrite"])
    alias = q.get("alias", {})
    names = {a for s in q["stmts"] for a in [s.write[0]] + [r[0] for r in s.reads]}
    for x in names:
        y = alias.get(x)
        keys = set(orig[x]) | set(rew[x]) | (set(rew[y]) if y else set())
        for k in keys:
            got = rew[y][k] if y and k in rew[y] else rew[x][k]
            assert orig[x][k] == got, (q["id"], x, k)
    notes = []
    loops = [it for it in q["rewrite"] if it[0] == "for"]
    for n, lp in enumerate(loops, 1):
        stmts, vars = innermost(lp)
        deps, _ = analyze(stmts, vars, K=3)
        car = [d for d in deps if carried(d)]
        pre = "第 %d 个循环：" % n if sum(not x[6] for x in loops) > 1 else ""
        if lp[5]:
            assert any(d[0] == "true" for d in car), "顺序循环应当有循环间真相关"
            notes.append(pre + "有循环间的真相关，只能按迭代顺序执行")
            continue
        assert not car, (q["id"], "改写后的循环仍有循环携带相关", car)
        if lp[6]:
            continue
        written = []
        for s in stmts:
            e = render_elem(*s.write)
            if e not in written:
                written.append(e)
        warr = {s.write[0] for s in stmts}
        ronly = []
        for s in stmts:
            for a in s.reads:
                if a[0] not in warr and a[0] not in ronly:
                    ronly.append(a[0])
        it = "$%s$" % vars[0] if len(vars) == 1 else "$(%s)$" % ", ".join(vars)
        txt = pre + "第 %s 次迭代写 %s，别的迭代不读写%s" % (it, "、".join("`%s`" % e for e in written), "这些元素" if len(written) > 1 else "它")
        if ronly:
            txt += "；%s 只读不写" % "、".join("`%s`" % a for a in ronly)
        notes.append(txt)
    return notes


def render_c(prog, ind=""):
    lines = []
    for it in prog:
        if it[0] == "s":
            lines.append((ind + it[1] + ";", it[2]))
        else:
            v = it[1]
            lines.append((ind + "for (%s = %d; %s <= %d; %s = %s + 1) {" % (v, it[2], v, it[3], v, v), it[7]))
            lines += render_c(it[4], ind + "    ")
            lines.append((ind + "}", ""))
    return lines


def code_block(lines):
    w = max(len(c) for c, _ in lines) + 2
    out = [(c.ljust(w) + "/* %s */" % m) if m else c for c, m in lines]
    return "```\n" + "\n".join(out) + "\n```"


# ---------- 生成 ----------

def join(xs):
    return "、".join(xs)


def gen(q):
    vars = q["vars"]
    stmts = q["stmts"]
    deps, kills = analyze(stmts, vars)
    L = lambda si, d: label(stmts, vars, si, d)
    nd = len(vars)
    zero = (0,) * nd

    # 展开
    if nd == 1:
        maxd = max([1] + [d[3][0] for d in deps])
        inst = [(si, (k,)) for k in range(maxd + 1) for si in range(len(stmts))]
    else:
        inner = zero[:-1] + (1,)
        inst = [(si, zero) for si in range(len(stmts))] + [(si, inner) for si in range(len(stmts))]
        for d in deps:
            if (d[2], d[3]) not in inst:
                inst.append((d[2], d[3]))
    texts = [(L(si, d), stmts[si].shifted(d)) for si, d in inst]
    terms = [m[0] for _, t in texts for m in SUB.finditer(t)]
    tw = max(len(t) for t in terms)
    lw = max(len(l) for l, _ in texts)
    lst = []
    for l, t in texts:
        lst.append(("%s: %s" % (l.ljust(lw), SUB.sub(lambda m: m[0].ljust(tw), t))).rstrip())
    out = ["#import \"/book/lib.typ\": *", "", "#step[展开%s]" % ("两次" if nd > 1 or maxd == 1 else "%d 次" % (maxd + 1))]
    if nd > 1:
        out.append("内层循环展开两次，带 ′ 的是第 $%s + 1$ 次迭代；括号里写迭代号的是用到的外层迭代的语句。" % vars[-1])
    out += ["```", *lst, "```", "", "#step[相关]"]

    order = {"true": 0, "anti": 1, "output": 2}
    deps.sort(key=lambda d: (carried(d), order[d[0]], d[1], d[3], d[2]))
    rows = ["#three-line(", "  columns: 4,", "  ([语句对], [变量], [相关类型], [循环内/循环间]),"]
    for t, a, b, dist, e in deps:
        rows.append("  [%s → %s], [`%s`], [%s], [%s]," % (L(a, zero), L(b, dist), e, TYPES[t], scope(vars, dist)))
    rows.append(")")
    out += rows
    kl = []
    for w, e, (w2, d2), rs in kills:
        rl = join(L(si, d) for si, d in rs)
        kl.append("%s 写的 `%s` 在被读之前已被 %s 覆盖，%s 读到的是 %s 的值，所以 %s 与 %s 没有真相关。" % (
            L(w, zero), e, L(w2, d2), rl, L(w2, d2), L(w, zero), rl))
    if kl:
        out += ["#verify[", *kl, "]"]

    # 能否并行
    recs = recurrences(stmts, deps)
    ct = [d for d in deps if carried(d) and d[0] == "true"]
    cn = [d for d in deps if carried(d) and d[0] != "true"]
    arrow = lambda d: "%s → %s" % (L(d[1], zero), L(d[2], d[3]))
    out += ["", "#step[能否并行]"]
    j = []
    if recs:
        inrec = set()
        for comp, edges in recs:
            inrec.update(comp)
            names = join(stmts[i].name for i in comp)
            if len(comp) == 1:
                j.append("%s 是 %s 对自己的循环间真相关（递推），%s 必须按迭代顺序执行。" % (
                    join(arrow(d) for d in edges), names, names))
            else:
                j.append("%s连成环，%s 必须按迭代顺序执行。" % (
                    join("%s（%s）" % (arrow(d), "循环间" if carried(d) else "循环内") for d in edges), names))
        rest = [s.name for i, s in enumerate(stmts) if i not in inrec]
        j.append("整个循环不能并行。" + ("%s 不在环上，可以拆成单独的循环并行执行。" % join(rest) if rest else ""))
        verdict = "%s 构成循环间的递推，整个循环不能并行%s" % (
            "；".join(join(stmts[i].name for i in c) for c, _ in recs),
            "，%s 可以拆出来并行" % join(rest) if rest else "")
    else:
        if ct:
            j.append("循环间的真相关有 %s，不成环，可以并行。" % join(arrow(d) for d in ct))
            verdict = "循环间的真相关不成环，可以开发循环级并行"
        else:
            j.append("循环间没有真相关，可以并行。")
            verdict = "循环间没有真相关，可以开发循环级并行"
    if cn:
        j.append("循环间的反相关、输出相关可以改名消除。")
    out.append("".join(j))

    # 改写代码和结论
    code = ["#import \"/book/lib.typ\": *", ""]
    if q.get("rewrite"):
        notes = check_rewrite(q)
        code += [code_block(render_c(q["rewrite"])), "#verify[" + "。".join(notes) + "。]", ""]

    def summary(ds):
        g1 = defaultdict(list)
        for t, a, b, dist, e in ds:
            g1[(a, e, L(b, dist))].append(TYPES[t])
        g2 = defaultdict(list)
        for (a, e, bl), ts in g1.items():
            g2[(a, e, "和".join(ts))].append(bl)
        return "；".join("%s 与 %s 在 `%s` 上%s" % (L(a, zero), join(bs), e, ts) for (a, e, ts), bs in g2.items())
    intra = [d for d in deps if not carried(d)]
    inter = [d for d in deps if carried(d)]
    c = []
    if intra:
        c.append("循环内：" + summary(intra) + "。")
    if inter:
        c.append("循环间：" + summary(inter) + "。")
    c.append(verdict + "。")
    code.append("#concl[%s]" % "".join(c))

    base = os.path.join(GEN, "dep-%s-%s" % (q["id"], q["no"].replace("(", "-").replace(")", "")))
    for path, lines in ((base + ".typ", out), (base + "-code.typ", code)):
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(lines) + "\n")
    return deps, kills, recs


# ---------- 题目 ----------

def problem(id, no, var, lo, hi, body, rewrite=None, alias=None, inner=None):
    """body: [(名字, 语句)]；inner=(变量, 下界, 上界) 表示二维循环。"""
    vars = (var,) + ((inner[0],) if inner else ())
    stmts = [Stmt(t, n, vars) for n, t in body]
    inner_body = [S(t, n) for n, t in body]
    loop = [For(var, lo, hi, [For(*inner, inner_body)] if inner else inner_body)]
    return dict(id=id, no=no, vars=vars, stmts=stmts, loop=loop, rewrite=rewrite, alias=alias or {})


Q = [
    problem("2023", "4", "I", 1, 999, [
        ("s1", "A[I] = B[I] + C[I]"),
        ("s2", "B[I] = A[I] + D[I]"),
        ("s3", "A[I+1] = A[I+1] + E[I]"),
        ("s4", "B[I+1] = C[I] + D[I]"),
    ], rewrite=[
        S("A[1] = B[1] + C[1]", "第 1 次的 s1"),
        S("B[1] = A[1] + D[1]", "第 1 次的 s2"),
        For("I", 2, 999, [
            S("A[I] = A[I] + E[I-1]", "第 I-1 次的 s3"),
            S("B[I] = C[I-1] + D[I-1]", "第 I-1 次的 s4"),
            S("A[I] = B[I] + C[I]", "s1"),
            S("B[I] = A[I] + D[I]", "s2"),
        ]),
        S("A[1000] = A[1000] + E[999]", "第 999 次的 s3"),
        S("B[1000] = C[999] + D[999]", "第 999 次的 s4"),
    ]),
    problem("2022", "4", "i", 1, 1000, [
        ("s1", "a[i,j] = a[i,j+1] + b[i,j]"),
        ("s2", "c[i,j] = a[i,j] + d[i+1,j]"),
        ("s3", "d[i,j] = 3*e[i,j]"),
    ], inner=("j", 1, 500), rewrite=[
        For("i", 1, 1000, [For("j", 1, 500, [
            S("a1[i,j] = a[i,j+1] + b[i,j]", "s1，a 改名 a1"),
            S("c[i,j] = a1[i,j] + d[i+1,j]", "s2"),
            S("d1[i,j] = 3*e[i,j]", "s3，d 改名 d1"),
        ])]),
    ], alias={"a": "a1", "d": "d1"}),
    problem("2020", "3", "I", 2, 1000, [
        ("s1", "A[I] = A[I] + B[I]"),
        ("s2", "C[I+1] = A[I] + D[I]"),
        ("s3", "A[I-1] = B[I] + E[I]"),
        ("s4", "E[I-1] = 3*D[I]"),
        ("s5", "B[I+1] = 2*D[I] + E[I]"),
    ], rewrite=[
        S("A[2] = A[2] + B[2]", "第 2 次的 s1"),
        S("C[3] = A[2] + D[2]", "第 2 次的 s2"),
        S("X[1] = B[2] + E[2]", "第 2 次的 s3"),
        S("Y[1] = 3*D[2]", "第 2 次的 s4"),
        For("I", 3, 1000, [
            S("B[I] = 2*D[I-1] + E[I-1]", "第 I-1 次的 s5"),
            S("A[I] = A[I] + B[I]", "s1"),
            S("C[I+1] = A[I] + D[I]", "s2"),
            S("X[I-1] = B[I] + E[I]", "s3，A 改名 X"),
            S("Y[I-1] = 3*D[I]", "s4，E 改名 Y"),
        ]),
        S("B[1001] = 2*D[1000] + E[1000]", "第 1000 次的 s5"),
        For("I", 1, 999, [S("A[I] = X[I]"), S("E[I] = Y[I]")], copy=True, comment="拷回，也可以并行"),
    ]),
    problem("2019", "3", "I", 2, 1000, [
        ("s1", "A[I] = C[I] + B[I]"),
        ("s2", "C[I+1] = A[I] + D[I]"),
        ("s3", "A[I-1] = B[I]"),
        ("s4", "B[I+1] = 2*D[I]"),
    ], rewrite=[
        For("I", 2, 1000, [S("B[I+1] = 2*D[I]", "s4")]),
        For("I", 2, 1000, [
            S("A[I] = C[I] + B[I]", "s1"),
            S("C[I+1] = A[I] + D[I]", "s2"),
        ], seq=True, comment="递推，顺序执行"),
        For("I", 2, 1000, [S("A[I-1] = B[I]", "s3")]),
    ]),
    problem("2018", "3", "i", 1, 999, [
        ("s1", "a[i] = b[i] + c[i]"),
        ("s2", "b[i] = a[i] + d[i]"),
        ("s3", "a[i+1] = a[i] + e[i]"),
        ("s4", "b[i+1] = c[i] + d[i]"),
    ], rewrite=[
        S("a[1] = b[1] + c[1]", "第 1 次的 s1"),
        S("b[1] = a[1] + d[1]", "第 1 次的 s2"),
        S("T[2] = a[1] + e[1]", "第 1 次的 s3"),
        For("i", 2, 999, [
            S("b[i] = c[i-1] + d[i-1]", "第 i-1 次的 s4"),
            S("a[i] = b[i] + c[i]", "s1"),
            S("b[i] = a[i] + d[i]", "s2"),
            S("T[i+1] = a[i] + e[i]", "s3，a 改名 T"),
        ]),
        S("b[1000] = c[999] + d[999]", "第 999 次的 s4"),
        S("a[1000] = T[1000]", "s3 最后一次的结果"),
    ]),
    problem("2012", "3", "I", 1, 99, [
        ("s1", "A[I] = B[I] + C[I]"),
        ("s2", "D[I] = A[I] + D[I]"),
        ("s3", "A[I+1] = A[I] + E[I]"),
        ("s4", "B[I-1] = A[I] + E[I]"),
    ], rewrite=[
        For("I", 1, 99, [
            S("A[I] = B[I] + C[I]", "s1"),
            S("D[I] = A[I] + D[I]", "s2"),
            S("T[I+1] = A[I] + E[I]", "s3，A 改名 T"),
            S("S[I-1] = A[I] + E[I]", "s4，B 改名 S"),
        ]),
        S("A[100] = T[100]", "s3 最后一次的结果"),
        For("I", 0, 98, [S("B[I] = S[I]")], copy=True, comment="拷回，也可以并行"),
    ]),
    problem("2011", "3", "I", 1, 99, [
        ("s1", "A[I] = B[I] + C[I] + D[I]"),
        ("s2", "B[I] = A[I] + D[I]"),
        ("s3", "C[I+1] = D[I] + E[I]"),
        ("s4", "D[I+1] = 2*E[I]"),
    ], rewrite=[
        For("I", 1, 99, [S("D[I+1] = 2*E[I]", "s4")]),
        For("I", 1, 99, [S("C[I+1] = D[I] + E[I]", "s3")]),
        For("I", 1, 99, [S("A[I] = B[I] + C[I] + D[I]", "s1"), S("B[I] = A[I] + D[I]", "s2")]),
    ]),
    problem("2010", "3", "I", 2, 100, [
        ("s1", "A[I] = B[I] + A[I]"),
        ("s2", "C[I+1] = A[I] + D[I]"),
        ("s3", "A[I-1] = 2*B[I]"),
        ("s4", "B[I+1] = 2*B[I]"),
    ], rewrite=[
        For("I", 2, 100, [S("B[I+1] = 2*B[I]", "s4")], seq=True, comment="递推，顺序执行"),
        For("I", 2, 100, [S("A[I] = B[I] + A[I]", "s1"), S("C[I+1] = A[I] + D[I]", "s2")]),
        For("I", 2, 100, [S("A[I-1] = 2*B[I]", "s3")]),
    ]),
    problem("2007", "8", "i", 1, 100, [
        ("S1", "A[i] = A[i] + B[i]"),
        ("S2", "B[i+1] = C[i] + D[i]"),
    ], rewrite=[
        S("A[1] = A[1] + B[1]", "第 1 次的 S1"),
        For("i", 1, 99, [
            S("B[i+1] = C[i] + D[i]", "第 i 次的 S2"),
            S("A[i+1] = A[i+1] + B[i+1]", "第 i+1 次的 S1"),
        ]),
        S("B[101] = C[100] + D[100]", "第 100 次的 S2"),
    ]),
]


if __name__ == "__main__":
    os.makedirs(GEN, exist_ok=True)
    for q in Q:
        deps, kills, recs = gen(q)
        # 自查：真相关的源一定在汇之前；被覆盖的写不出现在真相关里
        for t, a, b, dist, e in deps:
            assert dist > (0,) * len(dist) or (dist == (0,) * len(dist) and a < b)
        for w, e, (w2, d2), rs in kills:
            for si, d in rs:
                assert not any(x[0] == "true" and x[1] == w and x[2] == si and x[3] == d for x in deps)
        print(q["id"], q["no"], "相关 %d 个" % len(deps),
              "递推 " + "、".join("".join(q["stmts"][i].name for i in c) for c, _ in recs) if recs else "可并行")
        for t, a, b, dist, e in deps:
            print("   ", TYPES[t], q["stmts"][a].name, "->", q["stmts"][b].name, dist, e)
