"""互连网络路由。

E 立方体路由：从第 1 维（最低位）到第 n 维，方向位为 1 就沿该维走一步。
多播：各目的的路径合并成树，网络流量 = 树的边数，传输距离 = 最长路径的步数；
几个源同时多播时，流量相加，并检查两棵树有没有共用的通道。
Ω 网络：8×8，每级先均匀洗牌（循环左移一位），再按目的地址从高到低的一位选上/下出口；
同一级两条路径要同一个输出端就是冲突（阻塞）；最少分几次通过用穷举着色算。
输出 book/parts/gen/net-<id>-<no>.typ。
"""
import itertools
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GEN = os.path.join(ROOT, "book", "parts", "gen")


def b(x, n):
    return format(x, "0%db" % n)


def ecube(s, d, n):
    path = [s]
    for i in range(n):
        if (s ^ d) >> i & 1:
            path.append(path[-1] ^ (1 << i))
    assert path[-1] == d
    return path


def edges(path):
    return list(zip(path, path[1:]))


def chain(path, n=None):
    return " -> ".join("%d (%s)" % (x, b(x, n)) if n else str(x) for x in path)


def dims(r, n):
    return [i + 1 for i in range(n) if r >> i & 1]


def write(name, lines):
    with open(os.path.join(GEN, name), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(["#import \"/book/lib.typ\": *", ""] + lines) + "\n")


# ---------- E 立方体 ----------

def multicast(s, ds, n, sep="；"):
    """返回 (说明行, 树的边集, 距离, 结论里的写法)。"""
    paths = [ecube(s, d, n) for d in ds]
    lines = []
    for d, p in zip(ds, paths):
        r = s ^ d
        lines.append("- $%d = %s$，$%d = %s$，$R = %s xor %s = %s$，走第 %s 维：\\" % (
            s, b(s, n), d, b(d, n), b(s, n), b(d, n), b(r, n), "、".join(map(str, dims(r, n)))))
        lines.append("  $%s$，%d 步。" % (chain(p, n), len(p) - 1))
    tree = set(e for p in paths for e in edges(p))
    c = 0
    while all(len(p) > c + 1 for p in paths) and len({p[c + 1] for p in paths}) == 1:
        c += 1
    terms = ([c] if c else []) + [len(p) - 1 - c for p in paths]
    assert sum(terms) == len(tree), "分叉之后的支路又有公共部分"
    dist = max(len(p) - 1 for p in paths)
    if c:
        merge = "公共路径 $%s$。" % chain(paths[0][:c + 1])
        tail = "$%s$ 后分为 %s" % (chain(paths[0][:c + 1]), " 和 ".join("$%s$" % chain(p[c:]) for p in paths))
    else:
        merge = "第一步分别走第 %s 维，没有公共路径。" % " 维和第 ".join(
            str(dims(p[0] ^ p[1], n)[0]) for p in paths)
        tail = sep.join("$%s$" % chain(p) for p in paths)
    merge += "流量 $%s = %d$，距离 %d。" % (" + ".join(map(str, terms)), len(tree), dist)
    return lines, merge, tree, dist, tail


def ecube_q(q):
    N, casts = q["N"], q["casts"]
    n = N.bit_length() - 1
    assert 1 << n == N
    head = "%d 个节点，地址 %d 位。" % (N, n)
    out = []
    if len(casts) == 1 and len(casts[0][1]) == 1:
        # 单播：逐维写
        s, d = casts[0][0], casts[0][1][0]
        r = s ^ d
        out.append(head + "$%d = %s$，$%d = %s$。" % (s, b(s, n), d, b(d, n)))
        out += ["", "#step[逐维异或]",
                "$R = %s xor %s = %s$：%s，要走第 %s 维。" % (
                    b(s, n), b(d, n), b(r, n),
                    "，".join("$r_%d = %d$" % (i + 1, r >> i & 1) for i in range(n)),
                    "、".join(map(str, dims(r, n)))),
                "", "#step[路由]"]
        cur, i = s, 0
        while i < n:
            if r >> i & 1:
                nxt = cur ^ (1 << i)
                out.append("- 第 %d 维：$r_%d = 1$，$%s -> %s$，到 %d 号节点。" % (i + 1, i + 1, b(cur, n), b(nxt, n), nxt))
                cur, i = nxt, i + 1
            else:
                j = i
                while j < n and not r >> j & 1:
                    j += 1
                if j - i == 1:
                    out.append("- 第 %d 维：$r_%d = 0$，不走。" % (i + 1, i + 1))
                else:
                    out.append("- 第 %s 维：不走。" % "、".join(str(k + 1) for k in range(i, j)))
                i = j
        p = ecube(s, d, n)
        assert cur == d
        out += ["", "#concl[$%s$，共 %d 步。]" % (chain(p, n), len(p) - 1)]
        return out, None

    out.append(head)
    trees, dists, tails, terms = [], [], [], []
    for s, ds in casts:
        lines, merge, tree, dist, tail = multicast(s, ds, n, "，" if len(casts) > 1 else "；")
        title = "%d 号节点发给 %s" % (s, "和 ".join("%d 号" % d for d in ds)) if len(casts) > 1 else "逐个目的节点路由"
        out += ["", "#step[%s]" % title] + lines
        if len(casts) > 1:
            out.append("- " + merge)
        else:
            out += ["", "#step[合并公共路径]", merge]
        trees.append(tree)
        dists.append(dist)
        tails.append(tail)
    total = sum(len(t) for t in trees)
    if len(casts) > 1:
        shared = set.intersection(*trees)
        out += ["", "#step[合计]",
                "两组多播用到的通道互不相同，没有冲突。" if not shared else
                "通道 %s 被两组多播同时使用，有冲突。" % "、".join("$%d -> %d$" % e for e in sorted(shared))]
        concl = "；".join("%d 号的多播：%s" % (s, t) for (s, _), t in zip(casts, tails))
        concl += "。网络流量 $%s = %d$，传输距离 %d。" % (" + ".join(str(len(t)) for t in trees), total, max(dists))
    else:
        concl = tails[0] + "。网络流量 %d，传输距离 %d。" % (total, max(dists))
    out += ["", "#concl[%s]" % concl]
    return out, (total, max(dists), trees)


ECUBE = [
    dict(id="2022", no="8", N=32, casts=[(4, [14, 21]), (19, [8, 12])]),
    dict(id="2020", no="6", N=32, casts=[(6, [5, 11])]),
    dict(id="2019", no="8", N=32, casts=[(2, [22, 31])]),
    dict(id="2018", no="6", N=32, casts=[(8, [7, 13])]),
    dict(id="2013", no="5b", N=32, casts=[(13, [23, 18])]),
    dict(id="2012", no="6", N=32, casts=[(6, [21, 13])]),
    dict(id="2010", no="6", N=16, casts=[(4, [9, 13])]),
    dict(id="2009", no="5", N=32, casts=[(3, [17])]),
    dict(id="2008", no="6", N=32, casts=[(5, [28])]),
    dict(id="B", no="7", N=16, casts=[(15, [4])]),
]


# ---------- Ω 网络 ----------

def parse_cycles(txt):
    p = {}
    for grp in txt.replace(" ", ",").split(")"):
        xs = [int(x) for x in grp.strip("(, ").split(",") if x]
        for a, c in zip(xs, xs[1:] + xs[:1]):
            p[a] = c
    return p


def omega(q):
    N = q["N"]
    n = N.bit_length() - 1
    p = parse_cycles(q["perm"])
    assert sorted(p) == list(range(N)) and sorted(p.values()) == list(range(N))
    shuf = lambda x: ((x << 1) | (x >> (n - 1))) & (N - 1)
    route = {}
    for s in range(N):
        d, l, hops = p[s], s, []
        for k in range(n):
            a = shuf(l)
            o = (a & ~1) | (d >> (n - 1 - k) & 1)
            hops.append((a >> 1, o & 1, o))
            l = o
        assert l == d
        route[s] = hops
    # 冲突：同一级同一输出端
    conf = []
    for k in range(n):
        use = {}
        for s in range(N):
            use.setdefault(route[s][k][2], []).append(s)
        for o, ss in sorted(use.items()):
            if len(ss) > 1:
                conf.append((k, o, ss))
    assert all(k < n - 1 for k, _, _ in conf), "最后一级输出就是目的端，不应冲突"
    # 最少分几次：穷举着色
    pairs = {frozenset(c) for _, _, ss in conf for c in itertools.combinations(ss, 2)}
    best = None
    for m in range(1, N + 1):
        for col in itertools.product(range(m), repeat=N):
            if len(set(col)) == m and all(col[a] != col[c] for a, c in map(tuple, pairs)):
                groups = [[s for s in range(N) if col[s] == g] for g in range(m)]
                groups = sorted(groups, key=lambda g: (-len(g), g))
                key = ([-len(g) for g in groups], groups)
                if best is None or key < bkey:
                    best, bkey = groups, key
        if best:
            break
    for g in best:
        assert not any(frozenset(c) in pairs for c in itertools.combinations(g, 2))

    arrow = lambda s: "$%d -> %d$" % (s, p[s])
    ud = ["上", "下"]
    out = ["#step[写出置换]",
           "$p$：%s。" % "，".join(arrow(s) for s in order_by_cycles(q["perm"])),
           "", "#step[逐级路由]",
           "开关从上到下编号 0 到 %d。“上”“下”是该开关接通的输出端。" % (N // 2 - 1), "",
           "#three-line(", "  columns: %d," % (n + 3),
           "  ([源 $%s$], [目的 $%s$], %s, [经过的线路])," % (
               " ".join("s_%d" % i for i in range(n - 1, -1, -1)),
               " ".join("d_%d" % i for i in range(n - 1, -1, -1)),
               ", ".join("[第 %d 级]" % (k + 1) for k in range(n)))]
    for s in range(N):
        out.append("  [%d (%s)], [%d (%s)], %s, [%s]," % (
            s, b(s, n), p[s], b(p[s], n),
            ", ".join("[开关 %d %s]" % (sw, ud[u]) for sw, u, _ in route[s]),
            ", ".join(b(o, n) for _, _, o in route[s])))
    out += [")", "", "#step[通过网络的情况]",
            "#if detailed [实线从 0–3 号入口出发，虚线从 4–7 号入口出发。圆圈标出争用的输出端。] else [红圈是两条路径争用同一输出端的位置。]", "",
            FIG.replace("@P@", ", ".join(str(p[s]) for s in range(N)))
               .replace("@C@", ", ".join("(%.1f, %d)" % (2.5 + 3 * k, o) for k, o, _ in conf)),
            "", "#step[找阻塞]"]
    for k, o, ss in conf:
        out.append("- 第 %d 级开关 %d：%s 都要%s输出端（线路 %s），阻塞。" % (
            k + 1, o >> 1, " 和 ".join(arrow(s) for s in ss), ud[o & 1], b(o, n)))
    out.append("- 第 %d 级的输出就是目的端，各不相同，不会阻塞。" % n)
    where = []
    for k in range(n):
        sws = sorted({o >> 1 for kk, o, _ in conf if kk == k})
        if sws:
            where.append("第 %d 级开关 %s" % (k + 1, "、开关 ".join(map(str, sws))))
    cn = "一二三四五六七八"
    if conf:
        concl = "有阻塞。阻塞发生在%s。分%s次通过可以实现：%s。" % (
            " 和 ".join(where), "一两三四五六七八"[len(best) - 1],
            "，".join("第%s次 %s" % (cn[i], "、".join(arrow(s) for s in g)) for i, g in enumerate(best)))
    else:
        concl = "没有阻塞，一次通过。"
    out += ["", "#concl[%s]" % concl]
    return out, conf, best


def order_by_cycles(txt):
    xs = []
    for grp in txt.split(")"):
        xs += [int(x) for x in grp.strip("( ").split()]
    return xs


FIG = r"""#align(center, cetz.canvas({
  import cetz.draw: *
  let y(i) = -0.6 * i
  let shuf(i) = calc.rem(2 * i, 8) + calc.quo(i, 4)
  let p = (@P@)
  let cols = if detailed { (black, luma(100), luma(65), black, luma(110), black, luma(80), luma(45)) } else { (blue, olive, orange, purple, teal, maroon, navy, green.darken(30%)) }
  for (x0, x1) in ((0.3, 1.5), (2.5, 4.5), (5.5, 7.5)) {
    for i in range(8) {
      line((x0, y(i)), (x1, y(shuf(i))), stroke: 0.4pt + luma(200))
    }
  }
  for k in range(3) {
    let xs = 2 + 3 * k
    content((xs, 0.6), text(size: 7.5pt)[第 #(k + 1) 级])
    for m in range(4) {
      rect((xs - 0.5, y(2 * m) + 0.25), (xs + 0.5, y(2 * m + 1) - 0.25), stroke: 0.6pt)
    }
  }
  for i in range(8) {
    content((0.2, y(i)), text(size: 7.5pt, str(i)), anchor: "east")
    content((9.1, y(i)), text(size: 7.5pt, str(i)), anchor: "west")
  }
  for s in range(8) {
    let d = p.at(s)
    let pts = ((0.3, y(s)),)
    let l = s
    for k in range(3) {
      let a = shuf(l)
      let o = a - calc.rem(a, 2) + calc.rem(calc.quo(d, calc.pow(2, 2 - k)), 2)
      let xs = 2 + 3 * k
      pts.push((xs - 0.5, y(a)))
      pts.push((xs + 0.5, y(o)))
      l = o
    }
    pts.push((9, y(d)))
    let style = if detailed and s >= 4 { (paint: cols.at(s), thickness: 0.9pt, dash: "dashed") } else { 0.9pt + cols.at(s) }
    line(..pts, stroke: style)
  }
  for (x, i) in (@C@,) {
    circle((x, y(i)), radius: 0.13, stroke: 1pt + (if detailed {black} else {red}))
  }
}))"""

OMEGA = [dict(id="2011", no="6", N=8, perm="(0 1 6 4 7)(2 5)(3)")]


if __name__ == "__main__":
    os.makedirs(GEN, exist_ok=True)
    for q in ECUBE:
        out, res = ecube_q(q)
        write("net-%s-%s.typ" % (q["id"], q["no"]), out)
        if res:
            total, dist, trees = res
            # 自查：流量等于各棵树边数之和，每棵树是以源为根的树（边数 = 节点数 - 1）
            for (s, ds), t in zip(q["casts"], trees):
                nodes = {x for e in t for x in e}
                assert len(t) == len(nodes) - 1 and s in nodes and all(d in nodes for d in ds)
            assert total == sum(len(t) for t in trees)
            print(q["id"], q["no"], "流量", total, "距离", dist)
        else:
            print(q["id"], q["no"], "单播")
    for q in OMEGA:
        out, conf, best = omega(q)
        write("net-%s-%s.typ" % (q["id"], q["no"]), out)
        print(q["id"], q["no"], "冲突", [(k + 1, o, ss) for k, o, ss in conf], "分组", best)
