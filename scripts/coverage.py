# 核对解析书是否覆盖了全部真题：每道题恰好被 exam-q 或 also-q 引用一次。
# 在项目根目录运行（Windows）：python scripts/coverage.py
import json
import re
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
items = {}
for f in sorted((root / "data/exams").glob("*.typ")):
    if f.stem.startswith("_"):
        continue
    for no, topic in re.findall(r'\(no: "([^"]+)"[^)]*?topic: "([a-z-]+)"', f.read_text(encoding="utf-8")):
        items[(f.stem, no)] = topic

out = subprocess.run(
    ["typst", "query", "--root", ".", "book/main.typ", "<used-q>", "--field", "value"],
    cwd=root, capture_output=True, text=True, encoding="utf-8",
)
if out.returncode != 0:
    sys.exit(out.stderr)
used = [(d["exam"], d["no"]) for d in json.loads(out.stdout)]

count = {}
for k in used:
    count[k] = count.get(k, 0) + 1
missing = sorted(k for k in items if k not in count)
dup = sorted(k for k, c in count.items() if c > 1)
unknown = sorted(k for k in count if k not in items)
print(f"题目 {len(items)} 道，引用 {len(used)} 次")
for name, ks in (("未覆盖", missing), ("重复引用", dup), ("不存在", unknown)):
    if ks:
        print(name + "：")
        for k in ks:
            print(f"  {k[0]} {k[1]} ({items.get(k, '?')})")
