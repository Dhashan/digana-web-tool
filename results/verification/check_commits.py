"""Check the Runs tab's commit hashes (Notebook column, and commits named in Settings/Notes) and dataset hashes
(Dataset version column, and file hashes named in Settings/Notes). Returns rows in the sheet_check format."""
import re

from sheet_lib import ROOT, commit_exists, git, load_tab, sha256

HEX = re.compile(r"\b(?=[0-9a-f]*[a-f])(?=[0-9a-f]*\d)[0-9a-f]{7,64}\b|\b\d{7}\b")
FILE_HASH = re.compile(r"([0-9a-f]{6,})…([0-9a-f]*)")
DATASETS = {  # how each Dataset-version label names its file
    "Unified 2023-2025": ("data/raw/Digana_Unified_Monthly_Dataset_2023-2025.xlsx", "Digana_Unified_Monthly_Dataset_2023-2025.xlsx"),
    "Clean monthly 2023-2025": ("data/processed/digana_monthly_clean.csv", None),
    "Reference milk 1962-1975": ("data/raw/Reference_Monthly_Milk_Production_1962-1975.xlsx", "Reference_Monthly_Milk_Production_1962-1975.xlsx"),
    "Shortfall test copy 2023-2025": ("data/processed/digana_monthly_shortfall_test.csv", None),
}
FILE_BY_PREFIX = {"f65809e3": "data/processed/reference_versions.csv", "0c698f87": "data/processed/digana_monthly_clean.csv",
                  "573fff35": "data/processed/digana_monthly_shortfall_test.csv"}


def changed_files(c):
    return git("show", "--name-only", "--format=", c).splitlines()


def full(c):
    return git("rev-parse", "--short=7", c)


def row(r, col, claim, number, source, location, value, status, note):
    return dict(tab="Runs", sheet_row=r, column=col, claim=claim, number=number, source=source, location=location,
                output_value=value, status=status, note=note)


def readme_hash(name):
    for line in (ROOT / "data/raw/README.md").read_text(encoding="utf-8").splitlines():
        if line.startswith(f"| {name} |"):
            return line.rstrip(" |").split("|")[-1].strip()
    return None


def check():
    runs = load_tab("runs")
    out = []
    run_commit = {}
    for r, cells in sorted(runs.items()):
        if r == 1:
            continue
        nbcell = cells[2]
        nb = nbcell.split()[0]
        m = re.search(r"@ ([0-9a-f]{7})", nbcell)
        if m:
            run_commit[cells[0]] = m.group(1)
    run_commit["RUN-007"] = full(git("log", "--format=%h", "--grep=Recalibrate outlier"))
    for r, cells in sorted(runs.items()):
        if r == 1:
            continue
        run, nbcell, dsv = cells[0], cells[2], cells[3]
        nb = nbcell.split()[0]
        # RUN-007 names its commit by message
        if "commit '" in nbcell:
            msg = re.search(r"commit '([^']+)'", nbcell).group(1)
            hits = git("log", "--format=%h %s", f"--grep={msg.split(';')[0]}").splitlines()
            h = hits[0].split()[0] if len(hits) == 1 else ""
            ok = bool(h) and f"notebooks/{nb}" in changed_files(h)
            out.append(row(r, "Notebook", nbcell, f"commit '{msg}'", "git log --grep", f"git log --oneline --grep=\"Recalibrate outlier\"",
                           h, "MATCH" if ok else "MISMATCH", f"found {len(hits)} commit(s); {nb} changed in {h}: {ok}"))
        for h in HEX.findall(nbcell):
            exists = commit_exists(h)
            if not exists:
                out.append(row(r, "Notebook", nbcell, h, "git log", "", "", "MISMATCH", "commit does not exist"))
                continue
            files = changed_files(h)
            ctx = nbcell[:nbcell.find(h)]
            used = re.findall(r"RUN-\d+", nbcell[max(0, nbcell.find(h) - 25):nbcell.find(h)])
            if f"notebooks/{nb}" in files:
                status, note = "MATCH", f"{nb} changed in {h}"
            elif used and run_commit.get(used[-1]) == h:
                status, note = "MATCH", f"the run used {used[-1]}'s outputs, committed in {h}"
            elif any(f"notebooks/{other}" in files for other in re.findall(r"\d\d_[\w]+\.ipynb", nbcell[len(nb):])):
                status, note = "MATCH", f"another notebook named in the cell changed in {h}"
            elif "design fixed first" in ctx:
                status, note = "MATCH", f"design commit; files: {', '.join(files)}"
            else:
                status, note = "MISMATCH", f"{nb} not changed in {h} (files: {', '.join(files[:6])})"
            later = git("log", "--format=%h", f"{h}..HEAD", "--", f"notebooks/{nb}").split()
            if later and h == (re.search(r"@ ([0-9a-f]{7})", nbcell) or [None, None])[1]:
                note += f"; {nb} changed again later in {', '.join(later)}"
            out.append(row(r, "Notebook", nbcell, h, "git", f"git show --name-only {h}", git("log", "-1", "--format=%h %ad %s", "--date=short", h),
                           status, note))
        # Dataset version
        label = dsv.split(",")[0].split(" (")[0]
        hm = re.search(r"\(([0-9a-f]{8,})", dsv)
        if label in DATASETS and hm:
            path, readme_name = DATASETS[label]
            actual = sha256(path)
            parts = [f"SHA-256 of {path} on disk = {actual[:16]}…"]
            ok = actual.startswith(hm.group(1))
            if readme_name:
                rh = readme_hash(readme_name)
                parts.append(f"data/raw/README.md lists {rh}")
                ok = ok and rh == hm.group(1)[:12]
            out.append(row(r, "Dataset version", dsv, hm.group(1), path + (" and data/raw/README.md" if readme_name else ""), "SHA-256",
                           actual[:len(hm.group(1))], "MATCH" if ok else "MISMATCH", "; ".join(parts)))
        else:
            out.append(row(r, "Dataset version", dsv, "", "", "", "", "NOT FOUND", "label not recognised"))
        # commits and file hashes named in Settings / Notes / Metrics
        for c, colname in ((5, "Settings"), (6, "Metrics"), (7, "Notes")):
            text = cells[c]
            for fm in FILE_HASH.finditer(text):
                pre, suf = fm.groups()
                path = FILE_BY_PREFIX.get(pre[:8])
                actual = sha256(path) if path else ""
                ok = bool(path) and actual.startswith(pre) and actual.endswith(suf)
                out.append(row(r, colname, text[max(0, fm.start() - 40):fm.end() + 10], fm.group(0), path or "", "SHA-256",
                               (actual[:len(pre)] + "…" + (actual[-len(suf):] if suf else "")) if actual else "",
                               "MATCH" if ok else "MISMATCH", "file hash named in the text"))
            for fm in re.finditer(r"\b[0-9a-f]{64}\b", text):
                out.append(row(r, colname, "SHA-256 " + fm.group(0)[:12] + "…", fm.group(0), "data/processed/digana_monthly_clean.csv",
                               "SHA-256", sha256("data/processed/digana_monthly_clean.csv"),
                               "MATCH" if sha256("data/processed/digana_monthly_clean.csv") == fm.group(0) else "MISMATCH", "full hash"))
            masked = FILE_HASH.sub("", re.sub(r"\b[0-9a-f]{64}\b", "", text))
            for h in HEX.findall(masked):
                ok = commit_exists(h)
                out.append(row(r, colname, text[max(0, text.find(h) - 50):text.find(h) + 10], h, "git", f"git show {h}",
                               git("log", "-1", "--format=%h %ad %s", "--date=short", h) if ok else "",
                               "MATCH" if ok else "MISMATCH", "commit named in the text exists" if ok else "commit does not exist"))
    return out


if __name__ == "__main__":
    for x in check():
        print(x["sheet_row"], x["column"], x["number"][:20], x["status"], "|", x["output_value"][:60], "|", x["note"][:120])
