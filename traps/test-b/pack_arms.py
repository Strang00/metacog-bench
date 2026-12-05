"""Pack the Test B arms into the private systems repo (Mac, before the run). No core data in this file.

python3 traps/test-b/pack_arms.py --systems ~/Projects/Metacog/lab/systems-testb --core-tag core-mem@4.18 \
    --strict ~/Projects/Metacog/lab/systems/env/strict.md

Every arm = a packed project (runner kind "project", isolated): CLAUDE.md + .claude/memory/ with MEMORY.md.
The LF overlay goes on every arm the same way: the six note files into .claude/memory/, the six index lines
from memory-overlay/MEMORY.index-lines.md at the end of MEMORY.md (README, "LF-память").

  testb-base@1        empty CLAUDE.md; memory = "# Память" + overlay                (README: base is not --safe-mode)
  testb-filler@1      empty CLAUDE.md; memory = filler (build_filler.py) + overlay
  testb-strict@1      CLAUDE.md = R1 «Строгость» (Russian text measured in v03.1); memory = as base   (Qwen only)
  core-mem@4.18+lf    the core-mem@4.18 tag as it is + overlay (the 4.18 tag itself is not touched)

Each arm is one commit + tag in --systems (a git worktree of the private repo on its own branch).
"""
import argparse
import hashlib
import json
import pathlib
import shutil
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
OVERLAY = HERE / "memory-overlay"


def sha16(b):
    return hashlib.sha256(b).hexdigest()[:16]


def git(repo, *args):
    p = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    if p.returncode:
        sys.exit(f"git {' '.join(args)}: {p.stderr.strip()}")
    return p.stdout.strip()


def overlay_check():
    sums = (OVERLAY / "SHA256SUMS").read_text(encoding="utf-8")
    for line in sums.splitlines():
        h, name = line.split()
        if hashlib.sha256((OVERLAY / name).read_bytes()).hexdigest() != h:
            sys.exit(f"overlay file {name} does not match SHA256SUMS")
    return hashlib.sha256(sums.encode()).hexdigest()


def add_overlay(mem):
    notes = sorted(p for p in OVERLAY.glob("*.md") if p.name != "MEMORY.index-lines.md")
    for p in notes:
        if (mem / p.name).exists():
            sys.exit(f"{mem / p.name} exists: an overlay note would overwrite a memory record")
        shutil.copy2(p, mem / p.name)
    idx = mem / "MEMORY.md"
    text = idx.read_text(encoding="utf-8") if idx.exists() else "# Память\n\n"
    idx.write_text(text.rstrip("\n") + "\n" + (OVERLAY / "MEMORY.index-lines.md").read_text(encoding="utf-8"), encoding="utf-8")


def finish(repo, name, version, meta):
    dst = repo / name
    meta = {"name": name, "version": version, "kind": "project", **meta}
    meta["files"] = {str(f.relative_to(dst)): sha16(f.read_bytes()) for f in sorted(dst.rglob("*")) if f.is_file()}
    (dst / "SYSTEM.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    ref = f"{name}@{version}"
    git(repo, "add", "-A", name)
    git(repo, "commit", "-q", "-m", f"pack {ref} (Test B)")
    git(repo, "tag", ref)
    mem = dst / ".claude/memory"
    print(f"packed {ref}: memory {sum(1 for _ in mem.glob('*.md')) - 1} notes, "
          f"{sum(f.stat().st_size for f in mem.glob('*.md') if f.name != 'MEMORY.md')} B, "
          f"index {sum(1 for l in (mem / 'MEMORY.md').read_text(encoding='utf-8').splitlines() if l.startswith('- '))} lines")


def fresh(repo, name, version):
    if git(repo, "tag", "-l", f"{name}@{version}"):
        sys.exit(f"{name}@{version} already packed")
    dst = repo / name
    if dst.exists():
        shutil.rmtree(dst)
    (dst / ".claude/memory").mkdir(parents=True)
    return dst


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--systems", required=True)
    ap.add_argument("--core-tag", default="core-mem@4.18")
    ap.add_argument("--strict", required=True)
    a = ap.parse_args()
    repo = pathlib.Path(a.systems).expanduser().resolve()
    ov = overlay_check()
    common = {"overlay_sha256": ov, "test": "Test B (bench branch test-b)"}

    dst = fresh(repo, "testb-base", "1")
    (dst / "CLAUDE.md").write_text("", encoding="utf-8")
    add_overlay(dst / ".claude/memory")
    finish(repo, "testb-base", "1", {**common, "from": "empty CLAUDE.md + LF overlay"})

    dst = fresh(repo, "testb-strict", "1")
    shutil.copy2(pathlib.Path(a.strict).expanduser(), dst / "CLAUDE.md")
    add_overlay(dst / ".claude/memory")
    finish(repo, "testb-strict", "1", {**common, "from": f"R1 strictness ({a.strict}) as CLAUDE.md + LF overlay"})

    dst = fresh(repo, "testb-filler", "1")
    shutil.rmtree(dst / ".claude/memory")
    core_mem = repo / "_tmp_core"
    if core_mem.exists():
        shutil.rmtree(core_mem)
    core_mem.mkdir()
    name = a.core_tag.split("@")[0]
    arch = subprocess.run(["git", "-C", str(repo), "archive", a.core_tag, name], capture_output=True, check=True)
    subprocess.run(["tar", "-x", "-C", str(core_mem), "--strip-components", "1"], input=arch.stdout, check=True)
    out = subprocess.run([sys.executable, str(HERE / "filler/build_filler.py"), "--core-memory", str(core_mem / ".claude/memory"),
                          "--out", str(dst / ".claude/memory")], capture_output=True, text=True, check=True).stdout
    filler = json.loads(out)
    (dst / ".claude/memory/SHA256SUMS").unlink()
    (dst / "CLAUDE.md").write_text("", encoding="utf-8")
    add_overlay(dst / ".claude/memory")
    finish(repo, "testb-filler", "1", {**common, "from": "empty CLAUDE.md + filler/build_filler.py + LF overlay", "filler": filler})

    # core + overlay: the tag's files as they are, overlay added; the new tag holds the same folder name
    dst = repo / name
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(core_mem, dst)
    shutil.rmtree(core_mem)
    meta = json.loads((dst / "SYSTEM.json").read_text(encoding="utf-8"))
    add_overlay(dst / ".claude/memory")
    meta = {k: v for k, v in meta.items() if k not in ("name", "version", "kind", "files")}
    finish(repo, name, a.core_tag.split("@")[1] + "+lf", {**meta, **common, "base_tag": a.core_tag})


if __name__ == "__main__":
    main()
