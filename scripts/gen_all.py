# 运行 scripts/calc/ 下全部计算脚本，重新生成 book/parts/gen/ 里的计算题答案片段。
# 在项目根目录运行（Windows）：python scripts/gen_all.py
import os
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
env = dict(os.environ, PYTHONUTF8="1")
failed = []
for script in sorted((root / "scripts/calc").glob("*.py")):
    if script.name.startswith("_"):
        continue
    r = subprocess.run([sys.executable, str(script)], cwd=root, env=env, capture_output=True, text=True, encoding="utf-8")
    status = "ok" if r.returncode == 0 else "失败"
    print(f"{script.name}: {status}")
    if r.returncode != 0:
        failed.append(script.name)
        print(r.stdout[-2000:], r.stderr[-2000:], sep="\n")
sys.exit(1 if failed else 0)
