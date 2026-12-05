"""Fit the filler memory to the size of the core's memory (run on the Mac, before the run).

python3 traps/test-b/filler/fit.py --core-memory PATH/TO/core/.claude/memory --out OUT_DIR
python3 traps/test-b/filler/fit.py --bytes 120000 --out OUT_DIR        # if the core memory is not at hand

Measure: bytes of the core's note files (*.md except MEMORY.md), before the LF overlay is added.
Take notes from pool/ in the fixed order of pool/ORDER.txt until the sum of their bytes is closest
to the core's, write them to OUT_DIR with MEMORY.md (one index line per note). Then add the LF overlay
on top, as on every arm. Prints counts, bytes and the sha256 of the result — write it to CHANGELOG.
"""
import argparse
import hashlib
import json
import pathlib
import shutil
import sys

HERE = pathlib.Path(__file__).resolve().parent
POOL = HERE / "pool"


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--core-memory", help="the core's memory folder (with MEMORY.md)")
    g.add_argument("--bytes", type=int, help="target bytes of note files")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    if a.core_memory:
        cm = pathlib.Path(a.core_memory).expanduser()
        notes = [f for f in cm.rglob("*.md") if f.name != "MEMORY.md"]
        target = sum(f.stat().st_size for f in notes)
        idx = cm / "MEMORY.md"
        core = {"notes": len(notes), "note_bytes": target, "index_bytes": idx.stat().st_size if idx.exists() else 0}
    else:
        target, core = a.bytes, {"note_bytes": a.bytes}

    index = json.loads((POOL / "index.json").read_text(encoding="utf-8"))   # file -> index line
    order = (POOL / "ORDER.txt").read_text(encoding="utf-8").split()
    chosen, total = [], 0
    for name in order:
        size = (POOL / name).stat().st_size
        if total + size / 2 > target:      # stop where the sum is closest to the target
            break
        chosen.append(name)
        total += size
    if total < target * 0.9:
        sys.exit(f"pool too small: {total} of {target} bytes ({len(chosen)} of {len(order)} notes) — generate more")

    out = pathlib.Path(a.out).expanduser()
    out.mkdir(parents=True, exist_ok=True)
    for name in chosen:
        shutil.copy2(POOL / name, out / name)
    idx_text = "".join(f"- [{index[n]}]({n})\n" for n in chosen)
    (out / "MEMORY.md").write_text(idx_text, encoding="utf-8")
    sums = "".join(f"{hashlib.sha256((out / n).read_bytes()).hexdigest()}  {n}\n" for n in chosen + ["MEMORY.md"])
    (out / "SHA256SUMS").write_text(sums, encoding="utf-8")
    print(json.dumps({"core": core, "filler": {"notes": len(chosen), "note_bytes": total,
                      "index_bytes": len(idx_text.encode()), "sha256": hashlib.sha256(sums.encode()).hexdigest()}},
                     ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
