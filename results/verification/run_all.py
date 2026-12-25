"""Run notebooks 01-18 in numeric order, each in a new kernel, logging to rerun_log.csv. Stops at the first failure."""
import csv, subprocess, sys, time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOG = ROOT / "results/verification/rerun_log.csv"
JUPYTER = ROOT / ".venv/Scripts/jupyter.exe"
notebooks = sorted((ROOT / "notebooks").glob("[0-9][0-9]_*.ipynb"))
assert [int(p.name[:2]) for p in notebooks] == list(range(1, 19)), [p.name for p in notebooks]

with open(LOG, "w", newline="", encoding="utf-8") as f:
    csv.writer(f).writerow(["notebook", "start", "end", "runtime_s", "result"])
for nb in notebooks:
    start, t0 = datetime.now(), time.perf_counter()
    r = subprocess.run([str(JUPYTER), "nbconvert", "--to", "notebook", "--execute", "--inplace",
                        "--ExecutePreprocessor.timeout=-1", "--ExecutePreprocessor.kernel_name=digana-venv",
                        f"notebooks/{nb.name}"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    end, rt = datetime.now(), time.perf_counter() - t0
    result = "PASS" if r.returncode == 0 else "FAIL"
    with open(LOG, "a", newline="", encoding="utf-8") as f:
        csv.writer(f).writerow([nb.name, start.strftime("%Y-%m-%d %H:%M:%S"), end.strftime("%Y-%m-%d %H:%M:%S"), f"{rt:.1f}", result])
    print(f"{nb.name}: {result} ({rt:.1f} s)", flush=True)
    if r.returncode != 0:
        print(r.stderr[-6000:], flush=True)
        sys.exit(1)
print("ALL PASS")
