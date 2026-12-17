"""详解版例题，复用原调度器计算另一种存储延迟。"""
import unroll as u


def chart(head, rows):
    def row(values):
        return ", ".join("[" + str(v) + "]" for v in values)
    return f"#chart({len(head)}, ({row(head)}),\n" + ",\n".join(map(row, rows)) + ")"


def pipeline(bypass):
    ops = [("LD R1,0(R2)", 1, (2,)), ("ADD R3,R1,R4", 3, (1, 4)),
           ("SUB R5,R3,R6", 5, (3, 6))]
    ready, lines, fetch = {}, [], 1
    for name, dst, src in ops:
        ex = max(fetch + 2, *(ready.get(r, 0) for r in src))
        ready[dst] = ex + (2 if name.startswith("LD") else 1) if bypass else ex + 3
        lines.append([name] + [""] * (fetch - 1) + ["IF", "ID"] +
                     ["等"] * (ex - fetch - 2) + ["EX", "MEM", "WB"])
        fetch = ex - 1
    n = len(lines[-1]) - 1
    assert n == (8 if bypass else 11)
    return chart(["指令", *range(1, n + 1)], [r + [""] * (n + 1 - len(r)) for r in lines])


def scoreboard():
    # 每条指令独占一个不同的功能部件。读、写各用一拍，状态在拍末更新。
    ops = [("MULTD", 0, 2, 4, 5), ("ADDD", 6, 0, 8, 2),
           ("SUBD", 8, 10, 12, 1), ("DIVD", 6, 14, 16, 4)]
    rows, writers = [], {}
    for op, dst, a, b, span in ops:
        issue = max(rows[-1][1] + 1 if rows else 1, writers.get(dst, 0) + 1)
        read = max(issue, writers.get(a, 0), writers.get(b, 0)) + 1
        end = read + span
        write = max([end] + [r[2] for r, prev in zip(rows, ops) if dst in prev[2:4]]) + 1
        writers[dst] = write
        rows.append([f"{op} F{dst},F{a},F{b}", issue, read, end, write])
    assert [r[4] for r in rows] == [8, 12, 10, 19]
    def state(t, row):
        _, i, r, e, w = row
        if t < i:
            return "等写权" if t >= 4 else ""
        if t == i:
            return "流出"
        if t < r:
            return "等 F0"
        if t == r:
            return "读数"
        if t <= e:
            return f"执行 {t-r}"
        if t < w:
            return "等旧值被读"
        return "写回" if t == w else ""
    body = [[i, *(state(i, r) for r in rows)] for i in range(1, rows[-1][-1] + 1)]
    table = chart(["拍", *(r[0] for r in rows)], body)
    # 第 5 拍末，Q 保存未写回的较早生产者，R 表示已就绪且尚未读取。
    active, units = {}, []
    for (op, dst, a, b, _), (_, issue, read, _, write) in zip(ops, rows):
        if issue <= 5 < write:
            q = [active.get(x, "") for x in (a, b)]
            flags = ["是" if read > 5 and not tag else "否" for tag in q]
            units.append([op, "是", f"F{dst}", f"F{a}", f"F{b}", *q, *flags])
            active[dst] = op
        else:
            units.append([op, "否"] + [""] * 7)
    assert units[1][-4:] == ["MULTD", "", "否", "是"]
    return table, chart("部件 Busy Fi Fj Fk Qj Qk Rj Rk".split(), units)


def protocols():
    memory = 0
    caches = [("I", 0), ("I", 0)]
    rows = []
    for cpu, new in [(0, None), (1, None), (0, 1), (0, 2), (1, None), (1, 3)]:
        state, value = caches[cpu]
        other, remote = caches[1-cpu]
        if new is None:
            assert state == "I"
            if other == "D":
                memory = remote
                caches[1-cpu] = ("V", remote)
            caches[cpu] = ("V", memory)
            event = "读得 " + str(memory)
            bus = "Read-blk" + ("，脏块写回" if other == "D" else "")
        else:
            event = "写 " + str(new)
            if state == "V":
                caches[1-cpu] = ("I", 0)
                memory = new
                caches[cpu] = ("R", new)
                bus = "Write-inv，写通过"
            else:
                assert state == "R" and other == "I"
                caches[cpu] = ("D", new)
                bus = "本地写"
        rows.append([f"P{cpu+1} {event}", *(s if s == "I" else f"{s}({v})" for s, v in caches), memory, bus])
    assert rows[4][1:4] == ["V(2)", "V(2)", 2]
    return chart(["操作", "Cache 1", "Cache 2", "主存", "总线动作"], rows)


def network():
    paths = []
    for src, dst in [(0, 1), (4, 3), (4, 6)]:
        x, steps = src, []
        for bit in (2, 1, 0):
            y = ((x << 1) & 7) | (x >> 2)
            x = (y & 6) | ((dst >> bit) & 1)
            steps.append(f"{y} → {x}")
        assert x == dst
        paths.append([src, f"{dst}（{dst:03b}）", *steps])
    return chart(["入口", "目的端", "第 1 级", "第 2 级", "第 3 级"], paths)


def main():
    summary = []
    for p in u.SP[:2]:
        rules = p["rules"]
        store = next(r for r in rules if r[1] == "SD")
        for r in (rules, [store] + [x for x in rules if x != store]):
            body = u.parse(p["src"])
            k, seq, _, _ = u.min_unroll(body, r, True)
            summary.append([p["id"], u.lat_of(r, body[3], body[4])[0], k, len(seq), f"{len(seq)/k:g}"])
        alt, result = u.render_unroll(p, r)
        title = f"#step[另一种解法　按浮点运算到 SD 的专门规定取 {store[2]} 拍]"
        u.write(f"detail-{p['id']}.typ", [title, *alt, f"#concl[{result}]"])
    assert [r[2] for r in summary] == [4, 3, 3, 2]
    score, units = scoreboard()
    examples = {"forward": pipeline(True), "stall": pipeline(False), "score": score, "units": units,
                "cache": protocols(), "omega": network(),
                "compare": chart(["年份", "乘法到 SD 的间隔", "最少份数", "总拍数", "拍 / 元素"], summary)}
    for name, table in examples.items():
        u.write(f"detail-{name}.typ", ['#import "/book/detail-style.typ": chart', table])


if __name__ == "__main__":
    main()
