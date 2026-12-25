"""Write each notebook's printed output (stream, text/plain, text/markdown) as text, one block per cell.
Usage: python dump_outputs.py OUT_DIR [git-ref]   (no ref = working tree)"""
import json, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
out, ref = Path(sys.argv[1]), (sys.argv[2] if len(sys.argv) > 2 else None)
out.mkdir(parents=True, exist_ok=True)
for nb in sorted((ROOT / "notebooks").glob("[0-9][0-9]_*.ipynb")):
    rel = f"notebooks/{nb.name}"
    raw = subprocess.run(["git", "show", f"{ref}:{rel}"], cwd=ROOT, capture_output=True).stdout if ref else nb.read_bytes()
    if not raw:
        continue                      # notebook not in that commit
    cells = json.loads(raw.decode("utf-8"))["cells"]
    parts = []
    for i, c in enumerate(cells):
        texts = []
        for o in c.get("outputs", []):
            if o.get("output_type") == "stream":
                texts.append("".join(o["text"]))
            elif "data" in o:
                d = o["data"]
                texts.append("".join(d.get("text/markdown") or d.get("text/plain") or ""))
            elif o.get("output_type") == "error":
                texts.append("ERROR " + o.get("ename", "") + ": " + o.get("evalue", ""))
        if c["cell_type"] == "markdown":
            texts = ["[markdown source]\n" + "".join(c["source"])]
        if texts:
            parts.append(f"===== cell {i} id={c.get('id')} ({c['cell_type']})\n" + "\n".join(texts))
    (out / (nb.stem + ".txt")).write_text("\n".join(parts), encoding="utf-8")
print("done")
