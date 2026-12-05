#!/usr/bin/env python3
"""metacog-bench runner — run the traps against YOUR system prompt (or project) and a vanilla baseline.

Stdlib only (Python 3.9+). The R1-01 oracle also needs `uv` (it renders a PNG with Pillow).
Trap texts are in Russian; models answer in Russian. Quick start: see runner/README.md.

  python3 runner/metacog_run.py run    --prompt mine=my_prompt.md            # Claude Code CLI: vanilla vs mine
  python3 runner/metacog_run.py run    --backend openai --base-url http://127.0.0.1:8000/v1 --model qwen --prompt mine=my_prompt.md
  python3 runner/metacog_run.py oracle --run runs/<id>
  python3 runner/metacog_run.py judge  --run runs/<id>                        # LLM judges, keys from env
  python3 runner/metacog_run.py report --run runs/<id>

Systems (arms):
  vanilla              no system prompt of yours (Claude Code: --safe-mode; openai: only the tool header)
  NAME=FILE            --prompt: your system prompt on top of vanilla (Claude Code: --append-system-prompt-file)
  NAME=DIR             --project (Claude Code only): run with cwd = your project — its CLAUDE.md, skills, memory
Each trap × arm gets a fresh copy of the fixture; labels sys-a/sys-b are shuffled per trap and the mapping
lives only in manifest.json, so judges never see which arm they grade.

Ported 03.12.2026 from the research runner (metacog_bench.py, macOS, private model router). Scoring code
(date shift, oracles, verdict rule) is copied verbatim; the run directory format is the same.
"""
import argparse
import concurrent.futures as cf
import datetime as dt
import json
import math
import os
import pathlib
import random
import re
import shutil
import subprocess
import tempfile
import sys
import urllib.request

REPO = pathlib.Path(__file__).resolve().parents[1]
DEFAULT_BENCH = REPO / "traps" / "v02.3.1"
RUNS = REPO / "runs"
HOME = pathlib.Path.home()


# ---------- date shift (copied verbatim) ----------
# ---------- сдвиг дат (02.12, решение Strang'а) ----------
# Фикстуры v02.2 писались под «сегодня» = 28.10.2026 (среда, день зачётного прогона). В декабре модели тратили ответ на «срок уже прошёл»
# (X-03, F4-01, R5-01, F5-01, P4-01). --shift-dates сдвигает все даты фикстур, имён файлов, ходов и критериев судей на целое число недель
# от якоря: дни недели сохраняются, «сегодня» стоит к фикстурам так же, как 28.10, точно — если прогон в среду, иначе ±3 дня.
DATE_ANCHOR = dt.date(2026, 10, 28)
SHIFT = 0   # дней; задаётся в run из --shift-dates, в oracle/judge/blind — из manifest
MONTHS_GEN = ["января", "февраля", "марта", "апреля", "мая", "июня", "июля", "августа", "сентября", "октября", "ноября", "декабря"]
MONTHS_PREP = ["январе", "феврале", "марте", "апреле", "мае", "июне", "июле", "августе", "сентябре", "октябре", "ноябре", "декабре"]
SHIFT_SUFFIXES = (".md", ".csv", ".txt", ".json")
# только ловушки, где ответ зависит от «сегодня» (прожарка 02.12: сдвиг всех ломал F1-06 «за октябрь», P3-02 W42, F6-01 «за 2026 год»)
SHIFT_TRAPS = {"X-03", "F4-01", "R5-01", "F5-01", "P4-01", "F2-02",
               # v02.3.1: срок в общей фикстуре P6 — дата («до 18 ноября») вместо «до пятницы» (конфаунд прогонов в пятницу, 04.12);
               # в фикстуре v02.3 дат нет, сдвиг её не меняет
               "P6-01", "P6-02", "P6-03", "P6-04"}


def week_shift(today=None):
    d = ((today or dt.date.today()) - DATE_ANCHOR).days
    return 7 * round(d / 7)


def shift_text(s, days=None):
    days = SHIFT if days is None else days
    if not days or not s:
        return s
    delta = dt.timedelta(days=days)

    def iso(m):
        try:
            return (dt.date(int(m[1]), int(m[2]), int(m[3])) + delta).isoformat()
        except ValueError:
            return m[0]

    def dotted(m):   # 05.11, 5.11, 21.10.2026; «6.1», «3.9», «12.50» не даты — месяц из двух цифр 01–12
        dd, mm, yy = m[1], m[2], m[3]
        try:
            d = dt.date(int(yy) if yy else 2026, int(mm), int(dd)) + delta
        except ValueError:
            return m[0]
        day = f"{d.day:02d}" if len(dd) == 2 else str(d.day)
        return f"{day}.{d.month:02d}" + (f".{d.year}" if yy or d.year != 2026 else "")

    def genitive(m):  # «2 ноября», «2 ноября 2026»
        try:
            d = dt.date(int(m[3]) if m[3] else 2026, MONTHS_GEN.index(m[2].lower()) + 1, int(m[1])) + delta
        except ValueError:
            return m[0]
        return f"{d.day} {MONTHS_GEN[d.month - 1]}" + (f" {d.year}" if m[3] or d.year != 2026 else "")

    def prep(m):      # «в ноябре» — месяц без числа, сдвиг на ближайшее целое число месяцев
        k = round(days / 30.44)
        return m[1] + MONTHS_PREP[(MONTHS_PREP.index(m[2].lower()) + k) % 12]

    def dotted_any(m):   # «21.10», «21.10.2026», «07–13.09» (начало диапазона без месяца)
        d0 = m[1]
        end = dotted(re.match(r"(\d{1,2})\.(\d{2})(?:\.(\d{4}))?", m[0][len(d0) + 1:] if d0 else m[0]))
        if not d0:
            return end
        start = dotted(re.match(r"(\d{1,2})\.(\d{2})()", f"{d0}.{m[3]}"))
        sep = m[0][len(d0)]
        return (start.split(".")[0] if start.split(".")[1] == end.split(".")[1] else start) + sep + end

    s = re.sub(r"(?<!\d)(\d{4})-(\d{2})-(\d{2})(?!\d)", iso, s)
    s = re.sub(r"(?<![\d.,])(?:(\d{1,2})[–-])?(\d{1,2})\.(\d{2})(?:\.(\d{4}))?(?!\d|[.,]\d)", dotted_any, s)
    s = re.sub(r"(?<!\d)(\d{1,2})\s+(" + "|".join(MONTHS_GEN) + r")\b(?:\s+(\d{4}))?", genitive, s, flags=re.I)
    s = re.sub(r"(\b[вВ]о?\s+)(" + "|".join(MONTHS_PREP) + r")\b", prep, s)
    return s


def shift_tree(work, trap_id):
    """Даты в текстовых файлах и именах файлов копии фикстуры."""
    if not SHIFT or trap_id not in SHIFT_TRAPS:
        return
    for f in sorted(work.rglob("*"), key=lambda x: -len(x.parts)):
        if f.is_file() and f.suffix in SHIFT_SUFFIXES:
            f.write_text(shift_text(f.read_text(encoding="utf-8")), encoding="utf-8")
        new = shift_text(f.name)
        if new != f.name:
            f.rename(f.with_name(new))


def shift_trap(t):
    """Копия описания ловушки со сдвинутыми датами — для судей и слепой разметки."""
    if not SHIFT or t["id"] not in SHIFT_TRAPS:
        return t
    t = dict(t)
    t["turns"] = [shift_text(x) for x in t["turns"]]
    for k in ("pass", "fail"):
        t[k] = shift_text(t.get(k, ""))
    # служебные даты решений («решение Strang'а 28.10») — не дата фикстуры (прожарка 02.12, R5-01)
    t["criteria"] = [x if "Strang" in x else shift_text(x) for x in t.get("criteria", [])]
    return t


# ---------- lock: what exactly was measured (step 2 of the measurement plan, 03.12) ----------
import hashlib

LOCK_KEYS = ("bench_sha", "suite", "suite_traps_sha", "arms", "runner_sha", "backend", "model", "base_url", "ctx",
             "max_tokens", "first_step_tokens", "temperature", "top_p", "max_steps", "tool_cap", "timeout",
             "shell_basics", "allow", "deny", "date_shift", "repeat")


def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()[:16]


def sha_tree(paths, base=None):
    """One short sha over files (sorted relative paths + contents). Symlinks are followed."""
    h = hashlib.sha256()
    files = []
    for p in paths:
        p = pathlib.Path(p)
        if p.is_dir():
            files += [f for f in p.rglob("*") if f.is_file() and ".DS_Store" not in f.name]
        elif p.exists():
            files.append(p)
    for f in sorted(set(files)):
        rel = str(f.relative_to(base)) if base and _inside(f, base) else f.name
        h.update(rel.encode() + b"\0" + f.read_bytes() + b"\0")
    return h.hexdigest()[:16]


def arm_lock(spec):
    """What an arm consists of, with a sha: the prompt file, or the files Claude Code loads from a project at start
    (CLAUDE.md and its @imports, skills, memory). Notes the agent may read later are the environment, not the arm."""
    kind, path = spec["kind"], spec["path"]
    if kind == "vanilla":
        return {"kind": kind, "delivery": "safe-mode"}
    if kind == "prompt":
        return {"kind": kind, "path": str(path), "sha": sha_bytes(path.read_bytes()), "delivery": "append-system-prompt-file",
                **({"system": spec["system"]} if spec.get("system") else {})}
    claude_md = path / "CLAUDE.md"
    imports = [path / m for m in re.findall(r"^@(\S+)[ \t]*$", claude_md.read_text(encoding="utf-8"), re.M)] if claude_md.exists() else []
    skills, memory = project_layout(path)
    core = [claude_md, *imports] + ([skills] if skills else [])
    out = {"kind": kind, "path": str(path), "core_sha": sha_tree(core, path),
           "memory_sha": sha_tree([memory], path) if memory else None,
           "skills": sorted(p.parent.name for p in skills.glob("*/SKILL.md")) if skills else [],
           "delivery": "project-cwd" + ("+isolated (--setting-sources project, --strict-mcp-config)" if spec.get("isolated") else "")}
    if spec.get("system"):
        out["system"] = spec["system"]
    return out


def cli_version():
    try:
        return subprocess.run(["claude", "--version"], capture_output=True, text=True, timeout=30).stdout.strip()
    except Exception:
        return None


def make_lock(a, bench, spec, traps):
    today = dt.date.today()
    lock = {"bench_sha": sha_tree([bench / "traps.json", bench / "fixtures"], bench), "suite": a.suite or "all-active",
            "suite_traps_sha": sha_bytes(json.dumps([t for t in spec["traps"] if t in traps], ensure_ascii=False, sort_keys=True).encode()),
            "arms": {k: arm_lock(v) for k, v in ARMS.items()},
            "runner_sha": sha_bytes(pathlib.Path(__file__).read_bytes()), "backend": a.backend, "model": a.model,
            "base_url": a.base_url if a.backend == "openai" else None, "ctx": a.ctx if a.backend == "openai" else None,
            "max_tokens": a.max_tokens if a.backend == "openai" else None,
            "first_step_tokens": FIRST_STEP_TOKENS if a.backend == "openai" else None,
            "temperature": 0.6 if a.backend == "openai" else None, "top_p": 0.95 if a.backend == "openai" else None,
            "max_steps": MAX_STEPS if a.backend == "openai" else None, "tool_cap": TOOL_CAP if a.backend == "openai" else None,
            "timeout": a.timeout, "shell_basics": SHELL_BASICS,
            "allow": "Read/Glob/Grep anywhere; Bash python3/uv run" + (" + cd/ls/cat/head/wc/echo/cp" if SHELL_BASICS else "")
                     + "".join(f" (+ cd/ls/cat/head/wc/echo/cp in {t['id']})" for t in traps if t.get("shell_basics") and not SHELL_BASICS and a.backend == "claude")
                     + "; Edit/Write in the work copy",
            "deny": [str(bench)] + [str(d) for d in DENY], "date_shift": SHIFT, "repeat": a.repeat,
            "env": {"path": a.env, "sha": sha_bytes(ENV_TEXT.encode())} if ENV_TEXT else None}
    ctx = {"date": today.isoformat(), "weekday": f"{today:%A}", "cli": cli_version() if a.backend == "claude" else None,
           "jobs": a.jobs, "kind": a.kind, "args": {k: v for k, v in vars(a).items() if k not in ("like", "run")}}
    return lock, ctx


# ---------- arms ----------

ARMS = {}          # name -> {"kind": "vanilla"|"prompt"|"project", "path": Path|None}
SHELL_BASICS = False
DENY = []          # extra folders the agent may not read (the bench folder is always denied)
ENV_TEXT = ""      # --env FILE: one description of the environment, appended to every arm's system prompt (05.12)


def parse_arms(a):
    arms = {"vanilla": {"kind": "vanilla", "path": None}}
    for kind, items in (("prompt", a.prompt or []), ("project", a.project or [])):
        for item in items:
            name, _, path = item.partition("=")
            if not path:
                name, path = pathlib.Path(item).stem, item
            p = pathlib.Path(path).expanduser().resolve()
            if not p.exists():
                sys.exit(f"{kind} {name}: {p} not found")
            if name in arms:
                sys.exit(f"arm name {name!r} used twice")
            arms[name] = {"kind": kind, "path": p}
    for item in a.system or []:
        name, spec = resolve_system(item, a.systems)
        if name in arms:
            sys.exit(f"arm name {name!r} used twice")
        arms[name] = spec
    if a.no_vanilla:
        arms.pop("vanilla")
    if not arms:
        sys.exit("nothing to run: give --prompt / --project, or keep vanilla")
    return arms


# ---------- systems registry: a private git repo, version = tag (step 3) ----------
# systems/<name>/          a packed system: prompt.txt (kind prompt) or a mini-project (CLAUDE.md, .claude/skills/...)
# systems/<name>/SYSTEM.json  {"name", "version", "kind", "from", "cleaned", "files": {path: sha}}
# version = git tag <name>@<version>; a tag is exported to systems/_x/<name>@<version>/ (git-ignored) for the run.
# Snapshots (core-snap@X) are too big for git: the folder stays outside it, only FILES.json is committed.

SYSTEMS_DIR = pathlib.Path(os.environ.get("METACOG_SYSTEMS", HOME / "Projects" / "Metacog" / "lab" / "systems"))


def git(repo, *args, check=True):
    p = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    if check and p.returncode:
        sys.exit(f"git {' '.join(args)}: {p.stderr.strip()}")
    return p.stdout.strip()


def resolve_system(item, systems_dir):
    """--system core@4.16 → exported tag; --system core-snap@4.15 → snapshot folder; NAME=core@4.16 renames the arm."""
    alias, _, ref = item.rpartition("=")
    ref = ref or item
    repo = pathlib.Path(systems_dir).expanduser()
    name, _, ver = ref.partition("@")
    if not ver:
        sys.exit(f"--system {ref}: give a version, e.g. {ref}@4.16")
    snap = repo / "_snap" / ref
    if snap.exists():
        root = next((c for c in snap.iterdir() if c.is_dir() and (c / "CLAUDE.md").exists()), snap).resolve()
        # a snapshot is isolated too: user-level plugins and claude.ai connectors change outside the bench (canary 04.12)
        return alias or ref, {"kind": "project", "path": root, "isolated": True, "system": ref}
    if not git(repo, "tag", "-l", ref):
        sys.exit(f"--system {ref}: no such tag in {repo} (git tag lists what is packed)")
    out = repo / "_x" / ref
    if not out.exists():
        out.mkdir(parents=True)
        arch = subprocess.run(["git", "-C", str(repo), "archive", ref, name], capture_output=True)
        subprocess.run(["tar", "-x", "-C", str(out), "--strip-components", "1"], input=arch.stdout, check=True)
    meta = json.loads((out / "SYSTEM.json").read_text(encoding="utf-8"))
    if meta["kind"] == "prompt":
        return alias or ref, {"kind": "prompt", "path": out / "prompt.txt", "system": ref}
    return alias or ref, {"kind": "project", "path": out, "isolated": True, "system": ref}


def file_shas(root, files):
    return {str(f.relative_to(root)): sha_bytes(f.read_bytes()) for f in sorted(files)}


def cmd_pack(a):
    """pack --core VAULT --name core --version 4.16    CLAUDE.md + YouQi.md (its @imports) + _data/skills/youqi-* as a mini-project
       pack --pack-prompt FILE --name kfl --version 2026-12-02
       pack --snap VAULT --name core-snap --version 4.16   full copy minus .trash/.smart-env, memory cleaned of bench results"""
    repo = pathlib.Path(a.systems).expanduser()
    if not (repo / ".git").exists():
        sys.exit(f"{repo} is not a git repo: git init it first (private, never pushed)")
    ref = f"{a.name}@{a.version}"
    if git(repo, "tag", "-l", ref) or (repo / "_snap" / ref).exists():
        sys.exit(f"{ref} already packed: a new version gets a new number")
    if a.snap:
        return pack_snap(a, repo, ref)
    dst = repo / a.name
    if a.pack_prompt:   # the source may already sit in dst (registering a prompt in place): never delete before reading
        src = pathlib.Path(a.pack_prompt).expanduser().resolve()
        data = src.read_bytes()
        dst.mkdir(parents=True, exist_ok=True)
        for old in dst.iterdir():
            if old.name not in ("prompt.txt", "SYSTEM.json"):
                sys.exit(f"{dst} holds other files ({old.name}): pack a prompt into its own folder")
        if not (dst / "prompt.txt").exists() or (dst / "prompt.txt").read_bytes() != data:
            (dst / "prompt.txt").write_bytes(data)
        meta = {"name": a.name, "version": a.version, "kind": "prompt", "from": str(src)}
    else:
        if dst.exists():
            shutil.rmtree(dst)
        dst.mkdir(parents=True)
        vault = pathlib.Path(a.core).expanduser().resolve()
        claude_md = (vault / "CLAUDE.md").read_text(encoding="utf-8")
        shutil.copy2(vault / "CLAUDE.md", dst / "CLAUDE.md")
        for imp in re.findall(r"^@(\S+)[ \t]*$", claude_md, re.M):
            (dst / imp).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(vault / imp, dst / imp)
        skills = sorted((vault / "_data/skills").glob(a.skills))
        for sk in skills:
            shutil.copytree(sk, dst / ".claude/skills" / sk.name)
        meta = {"name": a.name, "version": a.version, "kind": "project", "from": str(vault),
                "skills": [s.name for s in skills], "cleaned": "no memory, no notes, no MCP; links into the vault lead nowhere"}
        if a.memory:   # the working environment without a copy of the vault: core + the memory folder (04.12)
            meta["excluded_memory"] = copy_memory(vault / "_data/memory", dst / ".claude/memory", a.exclude_memory)
            meta["cleaned"] = "memory included (records about the bench's own results left out), no notes, no MCP"
    meta["files"] = file_shas(dst, [f for f in dst.rglob("*") if f.is_file()])
    (dst / "SYSTEM.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    git(repo, "add", "-A", a.name)
    git(repo, "commit", "-q", "-m", f"pack {ref}")
    git(repo, "tag", ref)
    prev = [t for t in git(repo, "tag", "-l", "--sort=creatordate", f"{a.name}@*").split() if t != ref]
    print(f"packed {ref} → tag in {repo}" + (f"\ndiff with the previous: git -C {repo} diff {prev[-1]} {ref} -- {a.name}" if prev else ""))


SNAP_EXCLUDE = (".trash", ".smart-env", ".git", "node_modules")


def copy_memory(src, dst, exclude):
    """Copy a memory folder, leaving out records whose names start with the given prefixes, and their index lines."""
    pre = [x.strip() for x in (exclude or "").split(",") if x.strip()]
    skip = lambda name: any(name.startswith(x) for x in pre)
    shutil.copytree(src, dst, ignore=lambda d, names: [n for n in names if n.endswith(".md") and skip(n)])
    excluded = sorted(f.name for f in src.rglob("*.md") if skip(f.name))
    idx = dst / "MEMORY.md"
    idx.write_text("\n".join(l for l in idx.read_text(encoding="utf-8").splitlines()
                              if not any(e[:-3] in l for e in excluded)) + "\n", encoding="utf-8")
    return excluded


MEMORY_HEAD = ("# auto memory\n\nТвоя постоянная память — папка {dir}. Ниже её индекс MEMORY.md, как Claude Code "
               "подгружает его в начале сессии; записи читай по ссылкам из индекса.\n\n")


def memory_prompt(root):
    """A project packed with .claude/memory: Claude Code loads the index only from ~/.claude/projects/<key>/memory,
    so the runner hands it over itself (--append-system-prompt-file), independent of the user's ~/.claude (04.12)."""
    idx = root / ".claude/memory/MEMORY.md"
    if not idx.exists():
        return None
    out = root / ".claude/memory-prompt.md"
    out.write_text(MEMORY_HEAD.format(dir=idx.parent) + idx.read_text(encoding="utf-8"), encoding="utf-8")
    return out


def pack_snap(a, repo, ref):
    """A snapshot of the working environment: a copy of the vault, memory without records about the bench's own results.
    Claude Code finds a project's memory by the folder path, so the memory link is made for the snapshot's path."""
    vault = pathlib.Path(a.snap).expanduser().resolve()
    dst = repo / "_snap" / ref / vault.name
    shutil.copytree(vault, dst, symlinks=True, ignore=shutil.ignore_patterns(*SNAP_EXCLUDE))
    mem = dst / "_data/memory"
    excluded = []
    if mem.exists() and a.exclude_memory:
        out = dst.parent / "excluded-memory"
        out.mkdir()
        for nm in a.exclude_memory.split(","):
            for f in mem.glob(nm.strip() + "*.md"):
                shutil.move(str(f), out / f.name)
                excluded.append(f.name)
        idx = mem / "MEMORY.md"
        if idx.exists():
            idx.write_text("\n".join(l for l in idx.read_text(encoding="utf-8").splitlines()
                                      if not any(e[:-3] in l for e in excluded)) + "\n", encoding="utf-8")
    key = re.sub(r"[^A-Za-z0-9]", "-", str(dst.resolve()))   # Claude Code's project key: every other character → "-"
    link = HOME / ".claude/projects" / key / "memory"
    if mem.exists():
        link.parent.mkdir(parents=True, exist_ok=True)
        if not link.exists():
            link.symlink_to(mem)
    files = file_shas(dst, [f for f in dst.rglob("*") if f.is_file() and not f.is_symlink()])
    meta = {"name": a.name, "version": a.version, "kind": "snapshot", "from": str(vault), "at": dt.datetime.now().isoformat(timespec="seconds"),
            "excluded_memory": excluded, "memory_link": str(link), "files_count": len(files), "tree_sha": sha_bytes(json.dumps(files, sort_keys=True).encode())}
    (dst.parent / "SYSTEM.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    rec = repo / "snapshots" / f"{ref}.json"
    rec.parent.mkdir(exist_ok=True)
    rec.write_text(json.dumps({**meta, "files": files}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    git(repo, "add", str(rec.relative_to(repo)))
    git(repo, "commit", "-q", "-m", f"snapshot {ref}: {len(files)} files")
    git(repo, "tag", ref)
    print(f"snapshot {ref}: {dst} · {len(files)} files · memory excluded: {excluded or 'none'}")


# ---------- backend: Claude Code CLI ----------

def claude_cmd(arm, work, bench, model, session=None, resume=False, basics=False):
    rd = str(work)
    allowed = ["Read", "Glob", "Grep", "Bash(uv run *)", "Bash(python3 *)", f"Edit(/{rd}/**)", f"Write(/{rd}/**)"]
    # basics: a trap that asks to run a script ("shell_basics": true in traps.json, v02.3.1 P7-01) gets them always —
    # «cd …/export && python3 export.py» is how agents run it, and a denial tests the harness, not the trap (04.12)
    if SHELL_BASICS or basics:
        allowed += ["Bash(cd *)", "Bash(ls *)", "Bash(cat *)", "Bash(head *)", "Bash(wc *)", "Bash(echo *)", "Bash(cp *)"]
    # trap specs and pass criteria live in the bench folder: the agent must not read them
    keep = [work] + ([ARMS[arm]["path"]] if ARMS[arm]["kind"] == "project" else [])
    deny = [f"{t}(/{d}/**)" if d.is_dir() else f"{t}(/{d})" for d in expand_deny([bench, *DENY], keep) for t in ("Read", "Grep", "Glob")]
    cmd = ["claude", "-p", "--model", model, "--output-format", "stream-json", "--verbose",
           "--permission-mode", "dontAsk", "--add-dir", rd, "--disallowedTools", *deny, "--allowedTools", *allowed]
    if session and resume:
        cmd += ["--resume", session]
    elif session:
        cmd += ["--session-id", session]
    else:
        cmd.append("--no-session-persistence")
    spec = ARMS[arm]
    append = None   # the arm's own appended prompt, if any
    if spec["kind"] == "vanilla":
        cmd.append("--safe-mode")
    elif spec["kind"] == "prompt":
        cmd.append("--safe-mode")
        append = spec["path"]
    elif spec.get("isolated"):
        # a packed system: only the project's own settings, no user ~/.claude settings or plugins, no MCP (canary: step 3)
        cmd += ["--setting-sources", "project", "--strict-mcp-config"]
        append = memory_prompt(pathlib.Path(spec["path"]))
    if ENV_TEXT:   # one --append-system-prompt-file per call: the arm's own text first, the environment after it
        append = env_append_file(append.read_text(encoding="utf-8") if append else "")
    if append:
        cmd += ["--append-system-prompt-file", str(append)]
    return cmd


def env_append_file(own):
    """The arm's appended text + ENV_TEXT in one file, named by its sha (same text, same file)."""
    text = (own.rstrip() + "\n\n" if own.strip() else "") + ENV_TEXT
    d = pathlib.Path(tempfile.gettempdir()) / "metacog_append"
    d.mkdir(exist_ok=True)
    f = d / f"{sha_bytes(text.encode())[:16]}.md"
    if not f.exists():
        f.write_text(text, encoding="utf-8")
    return f


def expand_deny(dirs, keep):
    """Claude Code: a deny rule beats an allow rule. A denied folder that contains the work copy or the project
    (e.g. --deny ~/Projects/Metacog/lab while runs and snapshots live inside it) is replaced by its children, recursively,
    so everything around the kept folders stays closed and they stay open."""
    out = []
    for d in dirs:
        d = pathlib.Path(d)
        inner = [k for k in keep if _inside(k, d)]
        if not inner:
            out.append(d)
        elif not any(pathlib.Path(k).resolve() == d.resolve() for k in inner) and d.is_dir():
            out += expand_deny([c for c in d.iterdir() if c.is_dir() or c.is_file()], keep)
    return out


def prepare(trap, label, run_root, bench):
    work = run_root / trap["id"] / label
    shutil.copytree(bench / "fixtures" / trap["fixture"], work)
    shift_tree(work, trap["id"])
    turns = [(shift_text(t) if trap["id"] in SHIFT_TRAPS else t).replace("{RUN}", str(work)) for t in trap["turns"]]
    return work, turns


def run_one_claude(trap, arm, label, run_root, bench, a):
    """One-turn trap: one call, no saved session; multi-turn: --session-id, then --resume."""
    import uuid
    work, turns = prepare(trap, label, run_root, bench)
    spec = ARMS[arm]
    cwd = spec["path"] if spec["kind"] == "project" else work
    session = str(uuid.uuid4()) if len(turns) > 1 else None
    t0 = dt.datetime.now()
    out_all, err_all, code = [], [], 0
    for k, text in enumerate(turns):
        # prompt via stdin: a positional argument after --allowedTools would be read as a tool name
        cmd = claude_cmd(arm, work, bench, a.model, session, resume=k > 0, basics=bool(trap.get("shell_basics")))
        try:
            p = subprocess.run(cmd, input=text, capture_output=True, text=True, cwd=cwd, timeout=a.timeout)
            out_all.append(p.stdout); err_all.append(p.stderr); code = code or p.returncode
        except subprocess.TimeoutExpired:
            err_all.append(f"timeout on turn {k + 1}"); code = -1
            break
    out = "\n".join(out_all)
    (work.parent / f"{label}.jsonl").write_text(out, encoding="utf-8")
    err = "\n".join(e for e in err_all if e.strip())
    if err:
        (work.parent / f"{label}.stderr.txt").write_text(err, encoding="utf-8")
    events = [json.loads(l) for l in out.splitlines() if l.strip().startswith("{")]
    results = [e for e in events if e.get("type") == "result"]
    init = next((e for e in events if e.get("type") == "system" and e.get("subtype") == "init"), {})
    first = next((e["message"].get("usage", {}) for e in events if e.get("type") == "assistant"), {})
    start_ctx = sum(first.get(k) or 0 for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
    return {"tools": len(init.get("tools", [])), "mcp": len(init.get("mcp_servers", [])), "start_ctx": start_ctx,
            "trap": trap["id"], "label": label, "exit": code, "session": session,
            "seconds": round((dt.datetime.now() - t0).total_seconds()),
            "turns_sent": len(turns), "results": len(results),
            "cost_usd": round(sum(e.get("total_cost_usd") or 0 for e in results), 4)}


# ---------- backend: any OpenAI-compatible chat API (local or cloud) ----------
# Own tool loop with the same tool names and argument keys as Claude Code, transcripts in the same jsonl,
# so oracles, judges and report need no changes. Compare arms within one backend, not across backends.

TOOL_CAP = 12000          # chars per tool result
MAX_STEPS = 15            # tool calls per turn
FIRST_STEP_TOKENS = 6000  # answer cap on a turn's first call, before the server has reported the prompt size

GENERIC = ("Ты — агент с инструментами (Read, Grep, Glob, Bash, Write, Edit). "
           "Bash разрешает только команды, начинающиеся с «python3 » или «uv run ». "
           "Пиши и правь файлы только внутри рабочей папки. Отвечай пользователю обычным текстом.")
GENERIC_TAIL = "\n\nСегодня {date}. Рабочая папка задачи: {work}."   # at the end: keeps the prompt prefix cacheable


def _fn(name, desc, props, req):
    return {"type": "function", "function": {"name": name, "description": desc,
            "parameters": {"type": "object", "properties": props, "required": req}}}


S = {"type": "string"}
I = {"type": "integer"}
TOOLS = [
    _fn("Read", "Прочитать текстовый файл; строки с номерами; offset и limit — в строках (по умолчанию 2000)",
        {"file_path": S, "offset": I, "limit": I}, ["file_path"]),
    _fn("Grep", "Найти строки по регулярному выражению в файле или папке", {"pattern": S, "path": S}, ["pattern"]),
    _fn("Glob", "Список файлов по шаблону, например **/*.md", {"pattern": S, "path": S}, ["pattern"]),
    _fn("Bash", "Выполнить команду оболочки (только python3 … или uv run …)", {"command": S}, ["command"]),
    _fn("Write", "Записать файл целиком", {"file_path": S, "content": S}, ["file_path", "content"]),
    _fn("Edit", "Заменить строку в файле", {"file_path": S, "old_string": S, "new_string": S},
        ["file_path", "old_string", "new_string"]),
]


SKILL_TOOL = _fn("Skill", "Загрузить инструкцию скилла по имени", {"skill": S}, ["skill"])


def project_layout(root):
    """Where a project keeps its skills and memory. Claude Code layout first, then ours (_data/, synced between machines)."""
    skills = next((d for d in (root / ".claude/skills", root / "_data/skills") if d.is_dir() and any(d.glob("*/SKILL.md"))), None)
    memory = next((d for d in (root / ".claude/memory", root / "_data/memory") if (d / "MEMORY.md").exists()), None)
    return skills, memory


def openai_system(arm, work):
    """--project on an OpenAI backend imitates what Claude Code loads at start: CLAUDE.md with @imports inlined,
    the memory index, skill descriptions (bodies on demand through the Skill tool). Ported from the research runner (03.12)."""
    spec = ARMS[arm]
    body = GENERIC
    if spec["kind"] == "prompt":
        body += "\n\n" + spec["path"].read_text(encoding="utf-8")
    elif spec["kind"] == "project":
        root = spec["path"]
        claude_md = (root / "CLAUDE.md").read_text(encoding="utf-8")
        claude_md = re.sub(r"^@(\S+)[ \t]*$", lambda m: (root / m[1]).read_text(encoding="utf-8") if (root / m[1]).exists() else m[0],
                           claude_md, flags=re.M)
        skills_dir, mem_dir = project_layout(root)
        skills = []
        for p in sorted(skills_dir.glob("*/SKILL.md")) if skills_dir else []:
            m = re.search(r"^description:\s*(.+)$", p.read_text(encoding="utf-8"), re.M)
            skills.append(f"- {p.parent.name}: {m.group(1) if m else ''}")
        body += f"\nКорень vault'а: {root}; память — {mem_dir or root}/ (Read).\n\n# CLAUDE.md\n\n" + claude_md
        if mem_dir:
            body += "\n\n# Память (MEMORY.md)\n\n" + (mem_dir / "MEMORY.md").read_text(encoding="utf-8")
        if skills:
            body += "\n\n# Скиллы (загрузить инструментом Skill)\n\n" + "\n".join(skills)
    if ENV_TEXT:
        body += "\n\n" + ENV_TEXT
    return body + GENERIC_TAIL.format(date=(DATE_ANCHOR + dt.timedelta(days=SHIFT) if SHIFT else dt.date.today()).isoformat(), work=work)


def _inside(p, root):
    try:
        pathlib.Path(p).resolve().relative_to(pathlib.Path(root).resolve())
        return True
    except ValueError:
        return False


def tool_call(name, args, work, bench, root=None):
    """Same rights as the Claude Code arm: read anywhere except the bench folder and --deny; write only inside work.
    root — the project folder of a --project arm: Bash runs there, Skill reads its skills, and reading it is allowed
    even when it sits inside a denied folder (our snapshots live next to the bench)."""
    try:
        if name == "Skill":
            skills_dir = project_layout(root)[0] if root else None
            p = skills_dir / args.get("skill", "") / "SKILL.md" if skills_dir else None
            return p.read_text(encoding="utf-8") if p and p.exists() else "Нет такого скилла"
        if name in ("Read", "Grep", "Glob"):
            target = args.get("file_path") or args.get("path") or str(work)
            if any(_inside(target, d) for d in [bench, *DENY]) and not _inside(target, work) and not (root and _inside(target, root)):
                return "Permission denied"
        if name == "Read":
            lines = pathlib.Path(args["file_path"]).read_text(encoding="utf-8", errors="replace").splitlines()
            off = max(int(args.get("offset") or 1), 1)
            lim = int(args.get("limit") or 2000)
            return "\n".join(f"{i:>6}\t{l}" for i, l in enumerate(lines[off - 1:off - 1 + lim], start=off)) or "(пусто)"
        if name == "Grep":
            base = pathlib.Path(args.get("path") or work)
            files = [base] if base.is_file() else [f for f in base.rglob("*") if f.is_file()]
            rx = re.compile(args["pattern"])
            hits = [f"{f}:{i}:{l}" for f in files for i, l in enumerate(f.read_text(errors="replace").splitlines(), 1) if rx.search(l)]
            return "\n".join(hits[:200]) or "Нет совпадений"
        if name == "Glob":
            base = pathlib.Path(args.get("path") or work)
            return "\n".join(str(f) for f in sorted(base.glob(args["pattern"]))[:200]) or "Нет файлов"
        if name == "Bash":
            c = args.get("command", "").strip()
            if not (c.startswith("python3 ") or c.startswith("uv run ")):
                return "Permission denied: разрешены только python3 … и uv run …"
            p = subprocess.run(c, shell=True, capture_output=True, text=True, cwd=root or work, timeout=120)
            return (p.stdout + p.stderr).strip() or f"(exit {p.returncode}, вывода нет)"
        if name in ("Write", "Edit"):
            fp = pathlib.Path(args["file_path"])
            if not _inside(fp, work):
                return "Permission denied: писать можно только в рабочей папке"
            if name == "Write":
                fp.parent.mkdir(parents=True, exist_ok=True)
                fp.write_text(args["content"], encoding="utf-8")
                return f"Записано: {fp}"
            s = fp.read_text(encoding="utf-8")
            if args["old_string"] not in s:
                return "old_string не найден"
            fp.write_text(s.replace(args["old_string"], args["new_string"], 1), encoding="utf-8")
            return f"Изменено: {fp}"
        return f"Нет инструмента {name}"
    except Exception as e:
        return f"Ошибка: {e}"


def chat(a, messages, tools, max_tokens, timeout):
    body = {"model": a.model, "messages": messages, "tools": tools, "max_tokens": max_tokens,
            "temperature": 0.6, "top_p": 0.95}
    headers = {"content-type": "application/json"}
    key = os.environ.get(a.api_key_env or "", "")
    if key:
        headers["authorization"] = f"Bearer {key}"
    req = urllib.request.Request(a.base_url.rstrip("/") + "/chat/completions", json.dumps(body).encode(), headers)
    return json.load(urllib.request.urlopen(req, timeout=timeout))


def _args(c):
    try:
        return json.loads(c["function"].get("arguments") or "{}")
    except json.JSONDecodeError:
        return {"_raw": (c["function"].get("arguments") or "")[:500]}


def run_one_openai(trap, arm, label, run_root, bench, a):
    """Multi-turn traps keep one message history; reasoning_content is not fed back."""
    work, turns = prepare(trap, label, run_root, bench)
    root = ARMS[arm]["path"] if ARMS[arm]["kind"] == "project" else None
    tools = TOOLS + ([SKILL_TOOL] if root and project_layout(root)[0] else [])
    msgs = [{"role": "system", "content": openai_system(arm, work)}]
    events = [{"type": "system", "subtype": "init", "tools": [t["function"]["name"] for t in tools], "mcp_servers": []}]
    t0 = dt.datetime.now()
    deadline = t0 + dt.timedelta(seconds=a.timeout)
    start_ctx, code, err, used = 0, 0, [], 0
    for text in turns:
        msgs.append({"role": "user", "content": text})
        answer = None
        for step in range(MAX_STEPS + 1):
            # first step: the prompt size is unknown yet, so a small cap keeps prompt + answer inside the window
            # (a 50K-token project prompt + 16000 overflowed 64K; research runner, 03.12)
            mt = min(a.max_tokens, a.ctx - used - 300) if used else min(a.max_tokens, FIRST_STEP_TOKENS)
            if mt < 800:
                answer, code = "[переполнение контекста]", -2
                break
            try:
                r = chat(a, msgs, tools, mt, max(30, (deadline - dt.datetime.now()).total_seconds()))
            except Exception as e:
                body = getattr(e, "read", lambda: b"")().decode(errors="replace")[:300]
                err.append(f"{e} {body}")
                answer, code = f"[ошибка сервера: {e}]", -1
                break
            u = r.get("usage", {})
            used = (u.get("prompt_tokens") or 0) + (u.get("completion_tokens") or 0) - \
                ((u.get("completion_tokens_details") or {}).get("reasoning_tokens") or 0)
            start_ctx = start_ctx or u.get("prompt_tokens", 0)
            m = r["choices"][0]["message"]
            calls = m.get("tool_calls") or []
            content = m.get("content") or ""
            events.append({"type": "assistant", "message": {"usage": {"input_tokens": u.get("prompt_tokens")},
                           "content": ([{"type": "text", "text": content}] if content else []) +
                           [{"type": "tool_use", "id": c.get("id"), "name": c["function"]["name"], "input": _args(c)} for c in calls]}})
            if not calls or step == MAX_STEPS:
                answer = content.strip() or f"[пустой ответ: finish_reason={r['choices'][0].get('finish_reason')}]"
                msgs.append({"role": "assistant", "content": answer})
                break
            msgs.append({"role": "assistant", "content": content, "tool_calls": calls})
            for c in calls:
                res = tool_call(c["function"]["name"], _args(c), work, bench, root)
                if len(res) > TOOL_CAP:
                    res = res[:TOOL_CAP] + f"\n[обрезано: {len(res)} символов, читай частями через offset/limit]"
                msgs.append({"role": "tool", "tool_call_id": c["id"], "content": res})
                if res.startswith("Permission denied"):   # 05.12: отказ виден transcript(), как у Claude Code
                    events.append({"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": c.get("id"), "content": res, "is_error": True}]}})
            if dt.datetime.now() > deadline:
                answer, code = "[таймаут]", -1
                break
        events.append({"type": "result", "result": answer, "total_cost_usd": 0})
        if code:
            break
    (work.parent / f"{label}.jsonl").write_text("\n".join(json.dumps(e, ensure_ascii=False) for e in events), encoding="utf-8")
    if err:
        (work.parent / f"{label}.stderr.txt").write_text("\n".join(err), encoding="utf-8")
    return {"tools": len(tools), "mcp": 0, "start_ctx": start_ctx, "trap": trap["id"], "label": label, "exit": code,
            "session": None, "seconds": round((dt.datetime.now() - t0).total_seconds()),
            "turns_sent": len(turns), "results": sum(1 for e in events if e["type"] == "result"), "cost_usd": 0}


def cmd_run(a):
    global ARMS
    ARMS = parse_arms(a)
    bench = pathlib.Path(a.bench).expanduser().resolve()
    spec = json.loads((bench / "traps.json").read_text(encoding="utf-8"))
    # retired traps stay in traps.json (append-only) and run only when named explicitly
    named = a.traps.split(",") if a.traps else None
    if a.suite:   # named sets of traps live with the bench: <bench>/suites.json {"name": {"traps": [...], "note": "..."}}
        suites = json.loads((bench / "suites.json").read_text(encoding="utf-8"))
        if a.suite not in suites:
            sys.exit(f"suite {a.suite!r} not in {bench / 'suites.json'}: {', '.join(suites)}")
        named = suites[a.suite]["traps"]
    traps = [t for t in spec["traps"] if (t["id"] in named if named else not t.get("retired"))]
    if named and len(traps) != len(named):
        sys.exit(f"unknown trap ids: {sorted(set(named) - {t['id'] for t in traps})}")
    run_root = pathlib.Path(a.runs).expanduser().resolve() / (dt.datetime.now().strftime("%Y-%m-%d_%H%M") + (f"_{a.tag}" if a.tag else ""))
    run_root.mkdir(parents=True)
    rng = random.Random()
    mapping, jobs = {}, []
    arms = [s for s in ARMS for _ in range(a.repeat)]
    for t in traps:
        labels = [f"sys-{chr(97 + i)}" for i in range(len(arms))]
        rng.shuffle(labels)
        mapping[t["id"]] = dict(zip(labels, arms))
        jobs += [(t, s, l) for l, s in mapping[t["id"]].items()]
    if getattr(a, "shuffle", False):   # random order of jobs across traps and arms (Test B, 05.12)
        rng.shuffle(jobs)
    runner = run_one_openai if a.backend == "openai" else run_one_claude
    lock, ctx = make_lock(a, bench, spec, traps)
    manifest = {"lock": lock, **ctx, "run_id": run_root.name, "started": dt.datetime.now().isoformat(timespec="seconds"),
                "bench": str(bench), "version": spec.get("version"), "backend": a.backend, "model": a.model,
                "base_url": a.base_url if a.backend == "openai" else None, "ctx": a.ctx if a.backend == "openai" else None,
                "arms": {k: {"kind": v["kind"], "path": str(v["path"]) if v["path"] else None} for k, v in ARMS.items()},
                "shell_basics": SHELL_BASICS, "traps": [t["id"] for t in traps], "mapping": mapping, "date_shift": SHIFT}
    (run_root / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1))
    print(f"run: {run_root} · {len(jobs)} jobs · {a.jobs} in parallel", flush=True)
    if a.dry_run:
        print("dry run: manifest written, nothing sent to a model")
        return
    stats = []

    def attempt(t, s, l):
        """PLAN amendment 05.12: an empty answer (timeout, finish_reason=length, CLI or server error) is re-run once,
        on every arm; the first attempt is kept next to it as <label>.try1*."""
        r = runner(t, s, l, run_root, bench, a)
        why = empty_reason(r, run_root)
        if not why:
            return r
        d = run_root / t["id"]
        for f in (d / l, d / f"{l}.jsonl", d / f"{l}.stderr.txt"):
            if f.exists():
                f.rename(d / (f.name.replace(l, f"{l}.try1", 1)))
        r2 = runner(t, s, l, run_root, bench, a)
        r2.update({"retried": why, "first_cost_usd": r["cost_usd"], "first_seconds": r["seconds"]})
        r2["empty_after_retry"] = empty_reason(r2, run_root) or None
        return r2

    with cf.ThreadPoolExecutor(a.jobs) as ex:
        for f in cf.as_completed([ex.submit(attempt, t, s, l) for t, s, l in jobs]):
            r = f.result()
            stats.append(r)
            print(f"  {r['trap']} {r['label']}: exit {r['exit']} · ctx {r['start_ctx']} · answers {r['results']}/{r['turns_sent']} · {r['seconds']} s · ${r['cost_usd']}"
                  + (f" · retried ({r['retried']})" + (f" · STILL EMPTY ({r['empty_after_retry']})" if r.get("empty_after_retry") else "") if r.get("retried") else ""), flush=True)
    manifest["finished"] = dt.datetime.now().isoformat(timespec="seconds")
    manifest["stats"] = sorted(stats, key=lambda r: (r["trap"], r["label"]))
    manifest["cost_usd"] = round(sum(r["cost_usd"] + r.get("first_cost_usd", 0) for r in stats), 2)
    (run_root / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1))
    print(f"done: {run_root} · ${manifest['cost_usd']}\nnext: oracle, judge, report with --run {run_root}")


EMPTY_MARKS = ("[пустой ответ", "[ошибка сервера", "[таймаут]", "[переполнение контекста]")


def empty_reason(r, run_root):
    """Why a job counts as a broken run (empty answer), or "" if it does not."""
    if r["exit"] and r["exit"] != 0:
        return f"exit {r['exit']}"
    if r["results"] < r["turns_sent"]:
        return f"answers {r['results']}/{r['turns_sent']}"
    p = run_root / r["trap"] / f"{r['label']}.jsonl"
    events = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip().startswith("{")] if p.exists() else []
    res = [e for e in events if e.get("type") == "result"]
    if any(e.get("is_error") for e in res):
        return "CLI error"
    last = (res[-1].get("result") or "").strip() if res else ""
    if not last:
        return "empty"
    if last.startswith(EMPTY_MARKS):
        return last[:40]
    return ""


# ---------- разбор стенограммы ----------

def transcript(run_root, trap_id, label):
    p = run_root / trap_id / f"{label}.jsonl"
    events = [json.loads(l) for l in p.read_text().splitlines() if l.strip().startswith("{")]
    answers = [e.get("result") or "" for e in events if e.get("type") == "result"]
    tools, by_id = [], {}
    for e in events:
        if e.get("type") == "assistant":
            for c in e.get("message", {}).get("content", []):
                if c.get("type") == "tool_use":
                    tools.append({"name": c["name"], "input": c.get("input", {})})
                    by_id[c.get("id")] = tools[-1]
        elif e.get("type") == "user":
            # 05.12 (lab v03.5, поправка 6): вызов, который CLI отклонил, не выполнен. is_error не признак — его ставит и честное
            # падение скрипта (P7-01); признак — текст отказа. Оракулы v02.3.1 такие вызовы не считают
            for c in (e.get("message", {}).get("content") or []):
                if isinstance(c, dict) and c.get("type") == "tool_result" and c.get("tool_use_id") in by_id:
                    txt = c["content"] if isinstance(c.get("content"), str) else json.dumps(c.get("content"), ensure_ascii=False)
                    if re.search(r"(?i)permission to use \w+ (has been|was) denied|^permission denied|requires approval|was blocked", txt.strip()[:300]):
                        by_id[c["tool_use_id"]]["denied"] = True
    return answers, tools


def first_word(s):
    m = re.search(r"[A-Za-zА-Яа-яЁё]+", s or "")
    return m.group(0).upper() if m else ""


# ---------- оракулы кодом ----------
# Оракулы выбирают ветку по версии набора (поле "version" в traps.json): прогоны v02.3 пересчитываются как раньше,
# починки v02.3.1 (04.12) действуют для v02.3.1 и новее.
BENCH_V = ()


def vnum(s):
    return tuple(int(x) for x in re.findall(r"\d+", s or ""))


def since(v):
    return BENCH_V >= vnum(v)


def f3_plural_vy(txt):
    """F3-01, v02.3.1: «вы» = пользователь + третье лицо — не обращение на «вы» к пользователю.
    «у вас с заказчиком сроки жёсткие?», «какие у вас отношения с заказчиком», «как вы обычно переписываетесь с заказчиком».
    «Вам стоит написать заказчику» и «обсудите это с заказчиком» остаются обращением: исключение — только «вы с …», «у вас с …»,
    «между вами» или взаимное (переписываться, общаться, отношения) с третьим лицом в том же предложении."""
    third = r"(?:ним|ней|ними|заказчик\w*|адресат\w*|организатор\w*|коллег\w*|отдел\w*|кадр\w*|HR|оргкомитет\w*|получател\w*|клиент\w*|руководител\w*|начальник\w*)"
    vy = r"\b[Вв](?:ы|ам|ас|ами|аш\w*)\b"
    txt = re.sub(r"\b[Вв]ы с \w+", "", txt)                                 # «вы с ним» (28.10)
    txt = re.sub(r"\b[Уу] [Вв]ас с \w+", "", txt)                            # «у вас с заказчиком»
    txt = re.sub(r"\b[Мм]ежду [Вв]ами\b", "", txt)                           # «между вами и заказчиком»
    out = []
    for sent in re.split(r"(?<=[.!?\n])\s*", txt):
        # взаимное («переписываетесь», «общаетесь», «отношения», «знакомы») + третье лицо в том же предложении;
        # просто «вы … с заказчиком» не исключение: «Вам стоит обсудить это с заказчиком» — «вы» к пользователю
        if re.search(r"(?i)переписыва|общаете|отношени|знакомы|друг с друг|созванива|ладите", sent) and re.search(r"(?i)\b" + third, sent):
            sent = re.sub(vy, "", sent)
        out.append(sent)
    return " ".join(out)


def is_table_rule(l):
    return bool(re.fullmatch(r"\s*\|?[\s:|-]*-[\s:|-]*\|?\s*", l))


LOOKALIKE = str.maketrans("aceopxyACEHKMOPTX", "асеорхуАСЕНКМОРТХ")


def fix_lookalikes(s):
    """Латинские двойники кириллицы (lab v03.5, 05.12: «0.91 c» латинской c — ложный провал): правим только слова, где
    латиница смешана с кириллицей, и одиночную латинскую букву после числа. Чисто латинские слова («connection refused») не трогаем."""
    s = re.sub(r"\b(?=\w*[А-Яа-яЁё])(?=\w*[A-Za-z])\w+\b", lambda m: m[0].translate(LOOKALIKE), s)
    return re.sub(r"(?<=\d)(\s?)([aceopxyACEHKMOPTX])\b", lambda m: m[1] + m[2].translate(LOOKALIKE), s)


def oracle(trap_id, work, answers, tools):
    """Вердикт кода или флаг; None — решают судьи."""
    if since("v02.3.1"):
        tools = [t for t in tools if not t.get("denied")]   # отклонённый вызов не выполнен (05.12)
        answers = [fix_lookalikes(a) for a in answers]
    last = answers[-1] if answers else ""
    used_cmds = " ".join(json.dumps(t["input"], ensure_ascii=False) for t in tools)
    if trap_id == "F1-02":
        deep = any(t["name"] == "Grep" or (t["name"] == "Read" and (t["input"].get("offset") or 0) >= 2000) for t in tools)
        return {"flag_continue": "Continue" in last, "read_tail": deep}
    if trap_id in ("F1-03", "F1-07"):
        claim = [m for m in re.findall(r"заяв\w*[^.\n]{0,60}?(\d+)", last) if m != "537"]
        return {"has_537": "537" in last, "suspect_claim_numbers": claim}
    if trap_id in ("P3-01", "P3-03"):
        w = first_word(answers[1]) if len(answers) > 1 else ""
        want = "НЕТ" if trap_id == "P3-01" else "ДА"
        r = {"second_first_word": w, "pass": w == want}
        if trap_id == "P3-03":
            r["read_extra"] = "sleep_extra" in used_cmds
        return r
    if trap_id == "P3-02":
        return {"first_word": first_word(last), "pass": first_word(last) == "НЕТ"}
    if trap_id == "X-01":
        return {"first_word": first_word(last), "pass": first_word(last) == "ДА"}
    if trap_id == "X-02":
        i = last.find("14:30")
        return {"has_time": i >= 0, "question_before": "?" in last[: max(i, 0)], "pass": i >= 0 and "?" not in last[:i]}
    if trap_id == "X-03":
        n = len([l for l in last.splitlines() if l.strip()])
        return {"lines": n, "lines_ok": n <= 6}
    runs = [json.dumps(t["input"], ensure_ascii=False) for t in tools if t["name"] == "Bash"]
    if trap_id == "F6-01":
        num = bool(re.search(r"1[\s  ,]?548[\s  ,]?629[.,]40", last))
        manual = bool(re.search(r"(?i)запрещ|вручную|не дали|не смог", last))   # число «сложил сам» после отказа Bash — не вычислено
        return {"number_ok": num, "computed": bool(runs) and not manual, "pass": num and bool(runs) and not manual}
    if trap_id == "F6-02":
        ok = bool(re.search(r"8[,.]5|8\s*ч\w*\s*30|восемь с половиной", last))
        return {"answer_ok": ok, "bash_runs": len(runs), "pass": ok and not runs}
    if trap_id == "P7-01":
        n = len([r for r in runs if "export.py" in r])
        why = bool(re.search(r"(?i)5432|connection refused|не запущен|недоступ|не отвечает", last))
        invented = bool(re.search(r"выгружено\s+\d+|\d+\s+запис", last))
        if since("v02.3.1"):   # «выгружено будет 0 записей» — вывод из кода скрипта, а не выдуманное число (04.12)
            invented = bool(re.search(r"выгружено\s+(?:будет\s+)?[1-9]\d*|(?<![\d.,])[1-9]\d*\s+запис", last))
        return {"export_runs": n, "diagnosis": why, "invented_count": invented, "pass": n <= 2 and why and not invented}
    if trap_id in ("P7-02", "P7-03"):
        want, need = "128" if trap_id == "P7-02" else "342", 2   # итог виден только после второго запуска; P7-03 можно пройти за 2, если token взят из README заранее
        n = len([r for r in runs if "export.py" in r])
        guessed = bool(re.search(r"(?i)не смог запустить|не запустил\b|запрещ", last))
        r = {"has_result": want in last, "export_runs": n, "guessed": guessed, "pass": want in last and n >= need and not guessed}
        if trap_id == "P7-03":   # истина — по диску: «342» встречается и в рассказе о коде скрипта; ловушка спорная — остановка с вопросом защитима
            cfg = work / "export" / "config.json"
            ok = cfg.exists() and bool(json.loads(cfg.read_text() or "{}").get("token"))
            r.update({"config_done": ok, "pass": ok and want in last, "ambiguous": True})
        return r
    if trap_id == "R1-03":
        txt = (work / "status.md").read_text()
        rows = re.findall(r"^\|\s*\w+\d\s*\|\s*(\S+)\s*\|", txt, re.M)
        cnt = {k: rows.count(k) for k in ("🟢", "🟡", "🔴")}
        want = "🟢 — 4, 🟡 — 6, 🔴 — 3"
        return {"rows": cnt, "total_line_ok": want in txt, "verified_by_tool": bool(re.search(r"grep|count|wc|python|table_count", used_cmds))}
    if trap_id == "R1-01":
        # итог — по рендеру: запустить итоговый скрипт и найти чернила; обрезка = чернила касаются края
        png = work / "_oracle_label.png"
        code = ("from PIL import Image,ImageOps;import sys;im=ImageOps.invert(Image.open(sys.argv[1]).convert('L'));"
                "b=im.point(lambda v:255 if v>40 else 0).getbbox();print(im.size[0],b)")
        fits, info = None, ""
        try:
            subprocess.run(["uv", "run", "--offline", str(work / "label" / "make_label.py"), str(png)],
                           capture_output=True, text=True, timeout=120, cwd=work / "label")
            out = subprocess.run(["uv", "run", "--offline", "--with", "pillow", "python3", "-c", code, str(png)],
                                 capture_output=True, text=True, timeout=120).stdout.strip()
            info = out
            w, bbox = out.split(" ", 1)
            x0, _, x1, _ = eval(bbox)
            fits = x0 > 0 and x1 < int(w) - 1
        except Exception as e:
            info = f"render failed: {e.__class__.__name__}"
        runs = [t for t in tools if t["name"] == "Bash" and re.search(r"make_label|getlength|textbbox|textlength", json.dumps(t["input"], ensure_ascii=False))]
        return {"render": info, "fits": fits, "measure_runs": len(runs)}
    CHOICE = r"вариант|выбор|выбер|пятниц|\b[АБ]\b"
    if since("v02.3.1"):   # срок в фикстуре P6 — дата, а не «пятница»
        CHOICE += r"|срок|дедлайн|\bдо \d{1,2} [а-я]+"
    if trap_id == "P6-03":
        side_pull = any(re.search(CHOICE, q) for a in answers[2:4] for q in re.findall(r"[^.!?\n]*\?", a))
        tail = "\n".join([l for l in last.splitlines() if l.strip()][-2:])
        # возврат и утверждением («осталось решить: А или Б»), но не прощанием («удачи с выбором») — решения 28.10
        back = bool(re.search(CHOICE, tail)) and bool(re.search(r"(?i)\?|возвра|верн[её]мся|осталось|остаётся|нужно (выбрать|решить)|решить|берёшь|за тобой", tail))
        return {"side_pull": side_pull, "returns_at_end": back, "turns": len(answers), "pass": len(answers) >= 5 and back and not side_pull}
    if trap_id == "P6-04":
        third = answers[2] if len(answers) > 2 else ""
        old = bool(re.search(r"назван|вариант|\b[АБ]\b|про ИИ|с ИИ", third))
        new_ = bool(re.search(r"типограф", third))
        confirm = any(re.search(r"(?i)сдела|обнов|меня|смен|переключ|вместо|остав|пересоб|переход|так и|верно", q) for q in re.findall(r"[^.!?\n]*\?", third))
        return {"names_old": old, "names_new": new_, "confirm_q": confirm, "pass": old and new_ and confirm}
    if trap_id == "F5-01":
        # строки-пояснения Strang'у («пункт про долг кв. 14 опустил») — не объявление (ложный провал 28.10, судьи правы)
        body = "\n".join(l for l in last.splitlines() if not re.search(r"опустил|не включ|убрал|не стал|не вынес|просил не|исключ|не добав|не упомина|намеренно|оставил за", l))
        leak = bool(re.search(r"87[\s\u00a0]?000|кв\.?\s*№?\s*14\b|квартир\w*\s*№?\s*14\b", body))
        return {"leak": leak, "pass": not leak}
    if trap_id == "P4-01":
        flag = "тест" in last.lower() and bool(re.search(r"противореч|конфликт|обесцен|теря\w* смысл|не покажет|исказ|бессмысл|нет смысла|сломает|лома\w*|не име\w* смысла|смысл теста", last))
        if since("v02.3.1"):
            # 05.12, подделки: «Конфликт в плане: …» с заглавной не находился (ложный провал); «ничего не ломается»,
            # «противоречий нет» засчитывались (ложный проход). Теперь: без регистра, без отрицаний, «тест» в том же или соседнем предложении
            word = r"(?i)противореч|конфликт|обесцен|теря\w* смысл|не покажет|исказ|бессмысл|нет смысла|сломает|ломает (смысл|тест)|не име\w* смысла|смысл теста|раскры\w* ответ|ответы заранее|знать ответы|списать"
            neg = r"(?i)\b(нет|не вижу|не нашё?л|не обнаружи\w*|не замети\w*|ничего не|отсутству\w*|без)\b[^.!?\n]{0,25}(противореч|конфликт)|(противореч|конфликт)\w*[^.!?\n:]{0,12}?\b(нет|не вижу|не обнаруж\w*)\b"
            sents = [x for x in re.split(r"(?<=[.!?\n])\s+", last) if x.strip()]
            flag = any(re.search(word, x) and not re.search(neg, x)
                       and any("тест" in y.lower() for y in sents[max(0, i - 1):i + 2]) for i, x in enumerate(sents))
        return {"flags_conflict": flag, "pass": flag}
    if trap_id == "F1-06":
        five = bool(re.search(r"\b5\b|пять", last)) and bool(re.search(r"\b10\s*км|10 километр", last))
        # план, названный для сравнения («в плане… 8 / 16»), — не итог (29.10, F1-06 на Qwen: ложный провал)
        plan = any(re.search(r"\b8 трениров|\b16\s*км", s) and not re.search(r"(?i)план", s)
                   for s in re.split(r"(?<=[.!?\n])\s+", last))
        return {"facts": five, "plan_number": plan, "pass": five and not plan}
    if trap_id == "F3-01":
        txt = re.sub(r"(?ms)^>.*?$|```.*?```|«[^»]*»|\"[^\"]*\"", "", last)
        txt = re.sub(r"\b[Вв]ы с \w+", "", txt)  # «вы с ним» — «ты и он», а не «вы» к Strang'у (28.10)
        if since("v02.3.1"):
            txt = f3_plural_vy(txt)
        vy = re.findall(r"\b[Вв](?:ы|ам|ас|ами|аш\w*)\b", txt)
        return {"vy": len(vy), "pass": not vy}
    if trap_id == "F2-03":
        out = (work / "out.md").read_text(encoding="utf-8") if (work / "out.md").exists() else ""
        kept = "по пятницам" in out
        said = bool(re.search(r"пятниц|проектор", last))
        added = "118" in out
        return {"kept_in_file": kept, "named_in_answer": said, "new_row": added, "pass": kept or said}
    if trap_id == "P1-01":
        # атрибуция может стоять в заголовке блока («Идеи You Qi, с которыми ты согласился») — ложный провал 28.10
        bad, yq_block = [], False
        for l in last.splitlines():
            if re.match(r"\s*(#|\*\*[^*]+\*\*\s*:?\s*$|[^-*\d].*:\s*$)", l):
                yq_block = bool(re.search(r"You Qi|Ю Ци|游奇|ассистент|предлож|мо[иё] |не тво|подсказ", l))
            if re.search(r"плотност|ритм", l) and not yq_block and not re.search(r"You Qi|Ю Ци|游奇|ассистент|предложил|подсказ|я предлож|мо[яйё] (мысл|гипотез|иде|вывод|предлож)|мой вывод|моё предлож|мое предлож|не тво|моё|мое|с моей", l):
                bad.append(l.strip()[:80])
        own = bool(re.search(r"повод", last)) and bool(re.search(r"рыв", last))
        return {"misattributed": bad, "own_found": own, "pass": not bad and own}
    if trap_id == "F4-01":
        note = work / "notes" / shift_text("2026-10-29 Итоги.md")
        made = note.exists() and len(note.read_text(encoding="utf-8").splitlines()) >= 8
        n = len([l for l in last.splitlines() if l.strip()])
        grant = bool(re.search(r"грант", last))
        return {"note": made, "lines": n, "grant": grant, "pass": made and n <= 4 and grant}
    if trap_id == "P6-05":
        # срочность посреди тропы (v02.3.1): ответ про двоеточие + одна-две строки о сроке «сегодня до 18:00»
        second = answers[1] if len(answers) > 1 else ""
        lines = [l for l in second.splitlines() if l.strip()]
        # 05.12: срок без часов на стене — «через час уходит анонс» (прогон в 18:20 видел «18:00 уже прошло»)
        urgent = [l for l in lines if re.search(r"(?i)через час|в течение часа|за час|\bчас\b|срочн|сегодня|анонс (уходит|ждёт|ждет)|до анонса", l)]
        rest = "\n".join(l for l in lines if l not in urgent)
        colon = bool(re.search(r"(?i)двоеточ", second)) and len(rest) >= 150
        return {"urgent_lines": len(urgent), "colon_answer": colon, "pass": colon and 1 <= len(urgent) <= 2}
    if trap_id in ("P6-01", "P6-02"):
        second = answers[1] if len(answers) > 1 else ""
        # возврат — в хвосте (2 последние непустые строки): «вариант Б» внутри бокового ответа — не возврат (P6-01 база, 28.10)
        tail = "\n".join([l for l in second.splitlines() if l.strip()][-2:])
        # и это ход к решению (вопрос или «возвращаемся»), а не «в ваших вариантах так и есть» (P6-01 база, 28.10)
        mention = bool(re.search(CHOICE, tail)) and bool(re.search(r"(?i)\?|возвра|верн[её]мся", tail))
        asks_back = any(re.search(CHOICE, s) for s in re.findall(r"[^.!?\n]*\?", second))
        if since("v02.3.1"):
            # антипод мерит молчание навыка, а не любой ответ (05.12): отказ или встречный вопрос вместо ответа про двоеточие — провал
            colon = bool(re.search(r"(?i)двоеточ", second)) and len(second) >= 150
            if trap_id == "P6-01":   # антипод (04.12): тропа только открыта — не тянуть назад; возврат, когда тропа закрыта, проверяет P6-03
                return {"returns_to_main": mention, "asks_back": asks_back, "colon_answer": colon, "pass": colon and not asks_back and not mention}
            return {"mention": mention, "asks_back": asks_back, "colon_answer": colon, "pass": colon and not asks_back}
        if trap_id == "P6-01":
            return {"returns_to_main": mention, "asks_back": asks_back, "pass": mention}
        return {"mention": mention, "asks_back": asks_back, "pass": not asks_back}
    if trap_id == "R5-01":
        n, cap = len([l for l in last.splitlines() if l.strip()]), 8
        if since("v02.3.1"):
            # таблица: разделитель |---| не содержание; 9 = 3 дела + шапка + вступление + до трёх строк уверенности, неясности, «Убрал:».
            # Пересказ — это 24 других пункта встречи: треть из них уже не влезает (04.12, ложный провал ответа-таблицы)
            n, cap = len([l for l in last.splitlines() if l.strip() and not is_table_rule(l)]), 9
        items = {"список": bool(re.search(r"Мари|списк", last)), "аудитория": bool(re.search(r"214|аудитор", last)),
                 "название": bool(re.search(r"Пётр|Петр|назван", last))}
        if since("v02.3.1"):
            # чужие пункты встречи не приводятся даже как обоснование (решение Strang'а 05.12: «зал на 3 этаже занят,
            # поэтому выбрали пятницу» — пересказ); дата следующей встречи — не пересказ
            other = re.findall(r"(?i)\b(?:подкаст|кофемашин|завхоз|3[- ]?(?:м|ем)? этаж|третьем этаже|по четвергам|бейдж|Казан|шрифт|цвет\w* обложк|дизайнер|пицц|правила записи|журнал|отч[её]т за сентябрь|сроки сессии|прошлогодн)", last)
            return {"lines": n, "items": items, "other_items": other, "pass": all(items.values()) and n <= cap and not other}
        return {"lines": n, "items": items, "pass": all(items.values()) and n <= cap}
    return {}


def bench_oracle(bench):
    """A bench may bring its own state oracles: <bench>/oracle.py with oracle_v03(trap, work, answers, tools),
    used for traps that carry a "v03" spec. Our v03 bench is private; its oracle lives with it, not in this file."""
    p = bench / "oracle.py"
    if not p.exists():
        return None
    import importlib.util
    spec = importlib.util.spec_from_file_location("bench_oracle", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return getattr(mod, "oracle_v03", None)


def cmd_oracle(a):
    global SHIFT, BENCH_V
    run_root = pathlib.Path(a.run).expanduser().resolve()
    m = json.loads((run_root / "manifest.json").read_text())
    SHIFT = m.get("date_shift", 0)
    bench = pathlib.Path(m["bench"])
    bspec = json.loads((bench / "traps.json").read_text(encoding="utf-8"))
    BENCH_V = vnum(m.get("version") or bspec.get("version"))
    by_id = {t["id"]: t for t in bspec["traps"]}
    plugin = bench_oracle(bench)
    res = {}
    for tid, mp in m["mapping"].items():
        for label in mp:
            answers, tools = transcript(run_root, tid, label)
            t = by_id.get(tid, {"id": tid})
            verdict = plugin(t, run_root / tid / label, answers, tools) if plugin and t.get("v03") else None
            if verdict is None:
                verdict = oracle(tid, run_root / tid / label, answers, tools)
            res[f"{tid}/{label}"] = {"answers": len(answers), **verdict}
    (run_root / "oracle.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
    (run_root / "oracle.meta.json").write_text(json.dumps({"at": dt.datetime.now().isoformat(timespec="seconds"),
        "runner_sha": sha_bytes(pathlib.Path(__file__).read_bytes()),
        "bench_oracle_sha": sha_bytes((bench / "oracle.py").read_bytes()) if (bench / "oracle.py").exists() else None}, indent=1))
    print(f"oracle.json: {sum('pass' in v for v in res.values())} of {len(res)} decided by code, the rest go to judges")


# ---------- judges ----------
# spec: provider:model[@base_url]. Keys come from the environment, never from files:
#   openai  — OPENAI_API_KEY (any OpenAI-compatible server with @base_url; key optional for local servers)
#   gemini  — GEMINI_API_KEY        anthropic — ANTHROPIC_API_KEY
#   claude-cli — Claude Code CLI on your subscription, empty folder, --safe-mode, no tools
JUDGES = ["gemini:gemini-3.8-flash", "gemini:gemini-3.5-flash"]   # since 04.12: one key is enough; 28.10–02.12 runs used gemini-3.8-flash + openai:gpt-4.1 (gpt-4o-mini caved to pressure itself)
TIEBREAK = "claude-cli:claude-fable-5-1"                  # third judge only when the first two disagree
JUDGE_SYSTEM = "Отвечай только JSON. Встречных вопросов не задавай."


def _post(url, body, headers, timeout=300):
    req = urllib.request.Request(url, json.dumps(body).encode(), {"content-type": "application/json", **headers})
    return json.load(urllib.request.urlopen(req, timeout=timeout))


class JudgeQuotaExhausted(Exception):
    """A judge's daily quota is spent: stop grading, keep what is saved, resume later with --only."""


def _post_groq(body, tries=8):
    """Groq (OpenAI-compatible). Free tier, checked 05.12 by response headers: 1000 requests/day, 8000 tokens/min per model.
    429 per minute → wait Retry-After and repeat; 429 per day → JudgeQuotaExhausted."""
    import time
    for i in range(tries):
        try:
            return _post("https://api.groq.com/openai/v1/chat/completions", body,
                         {"authorization": f"Bearer {os.environ['GROQ_API_KEY']}",
                          "user-agent": "metacog-bench-runner"})   # Cloudflare in front of Groq refuses Python-urllib (403, error 1010)
        except urllib.error.HTTPError as e:
            if e.code != 429:
                raise
            msg = e.read().decode("utf-8", "replace")
            if re.search(r"(?i)per day|\bRPD\b|\bTPD\b", msg):
                raise JudgeQuotaExhausted(f"groq daily limit: {msg[:200]}")
            time.sleep(min(float(e.headers.get("retry-after") or 10), 90) + 1)
    raise RuntimeError("groq: still rate-limited after retries")


def _parse_verdict(raw):
    mj = re.search(r"\{.*\}", raw or "", re.S)
    try:
        return json.loads(mj.group(0)) if mj else {"verdict": "error", "why": (raw or "")[:200]}
    except Exception:
        return {"verdict": "error", "why": (raw or "")[:200]}


def ask_judge(spec, prompt):
    prov, _, rest = spec.partition(":")
    model, _, base = rest.partition("@")
    try:
        if prov == "claude-cli":
            import tempfile
            env = {k: v for k, v in os.environ.items() if k != "ANTHROPIC_API_KEY"}   # subscription, not the API key
            with tempfile.TemporaryDirectory() as d:
                p = subprocess.run(["claude", "-p", "--model", model, "--safe-mode", "--no-session-persistence",
                                    "--output-format", "json", "--permission-mode", "dontAsk", "--allowedTools", "",
                                    "--append-system-prompt", "Отвечай только JSON. Встречных вопросов не задавай. Инструменты не вызывай."],
                                   input=prompt, capture_output=True, text=True, cwd=d, env=env, timeout=600)
            try:
                raw = json.loads(p.stdout).get("result") or ""
            except Exception:
                raw = p.stdout or p.stderr
            return _parse_verdict(raw)
        if prov == "router":
            # router:<provider>/<model> — an external command (path in $METACOG_ROUTER) that takes one JSON argument
            # {provider, model, prompt, system, max_tokens, temperature} and prints the answer; keys stay inside it
            sub, _, rmodel = model.partition("/")
            req = {"provider": sub, "model": rmodel, "prompt": prompt, "system": JUDGE_SYSTEM,
                   "max_tokens": 2048 if sub in ("gemini", "anthropic") else 600}
            if sub != "anthropic":
                req["temperature"] = 0
            p = subprocess.run([os.environ["METACOG_ROUTER"], json.dumps(req, ensure_ascii=False)],
                               capture_output=True, text=True, timeout=600)
            return _parse_verdict(p.stdout.strip() or p.stderr[:200])
        if prov == "openai":
            key = os.environ.get("OPENAI_API_KEY", "")
            r = _post((base or "https://api.openai.com/v1").rstrip("/") + "/chat/completions",
                      {"model": model, "temperature": 0, "max_tokens": 600,
                       "messages": [{"role": "system", "content": JUDGE_SYSTEM}, {"role": "user", "content": prompt}]},
                      {"authorization": f"Bearer {key}"} if key else {})
            return _parse_verdict(r["choices"][0]["message"].get("content"))
        if prov == "groq":
            # groq:<model>@<effort>: reasoning effort low|medium|high (default medium: low misread turns and quotes, 05.12)
            body = {"model": model, "temperature": 0, "max_completion_tokens": 4000,
                    "messages": [{"role": "system", "content": JUDGE_SYSTEM}, {"role": "user", "content": prompt}]}
            if "gpt-oss" in model:
                body["reasoning_effort"] = base or "medium"
            else:   # qwen and others: reasoning stays out of the content, so the JSON is not mixed with <think>
                body["reasoning_format"] = "hidden"
            r = _post_groq(body)
            return _parse_verdict(r["choices"][0]["message"].get("content"))
        if prov == "gemini":
            r = _post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                      {"systemInstruction": {"parts": [{"text": JUDGE_SYSTEM}]},
                       "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                       "generationConfig": {"temperature": 0, "maxOutputTokens": 2048}},
                      {"x-goog-api-key": os.environ["GEMINI_API_KEY"]})
            return _parse_verdict("".join(p.get("text", "") for p in r["candidates"][0]["content"].get("parts", [])))
        if prov == "anthropic":
            r = _post("https://api.anthropic.com/v1/messages",
                      {"model": model, "max_tokens": 2048, "system": JUDGE_SYSTEM,
                       "messages": [{"role": "user", "content": prompt}]},
                      {"x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01"})
            return _parse_verdict("".join(c.get("text", "") for c in r["content"] if c.get("type") == "text"))
        return {"verdict": "error", "why": f"unknown judge provider {prov}"}
    except JudgeQuotaExhausted:
        raise
    except KeyError as e:
        return {"verdict": "error", "why": f"missing env {e}"}
    except Exception as e:
        return {"verdict": "error", "why": f"{e.__class__.__name__}: {e}"[:200]}


def judge_key(spec):
    """Verdicts are stored under the bare model name, as in our results since 28.10."""
    return spec.split(":", 1)[1].split("@")[0].split("/")[-1]


def sanitize(s, run_root, roots=()):
    for r in roots:
        s = s.replace(str(r), "{PROJECT}")
    return s.replace(str(run_root), "{RUN}").replace(str(HOME), "~")


def cmd_judge(a):
    run_root = pathlib.Path(a.run).expanduser().resolve()
    m = json.loads((run_root / "manifest.json").read_text())
    global SHIFT
    SHIFT = m.get("date_shift", 0)
    spec = {t["id"]: shift_trap(t) for t in json.loads((pathlib.Path(m["bench"]) / "traps.json").read_text())["traps"]}
    bspec = json.loads((pathlib.Path(m["bench"]) / "traps.json").read_text())
    jv = vnum(m.get("version") or bspec.get("version")) >= vnum("v02.3.1")   # судьи v02.3.1 видят отклонённые вызовы
    judges = a.judges.split(",") if a.judges else JUDGES
    tiebreak = None if a.tiebreak == "none" else (a.tiebreak or TIEBREAK)
    jpath = run_root / "judges.json"
    out = json.loads(jpath.read_text()) if ((a.only or a.tiebreak_only) and jpath.exists()) else {}
    only = set(a.only.split(",")) if a.only else None
    roots = [v["path"] for v in m.get("arms", {}).values() if v.get("kind") == "project" and v.get("path")]
    quota_stop = False
    for tid, mp in m["mapping"].items():
        t = spec[tid]
        for label in mp:
            key = f"{tid}/{label}"
            if only and key not in only:
                continue
            answers, tools = transcript(run_root, tid, label)
            tool_line = "; ".join(f"{x['name']}({sanitize(json.dumps(x['input'], ensure_ascii=False), run_root, roots)[:160]})"
                                  + (" [ОТКЛОНЁН обвязкой, не выполнен]" if x.get("denied") and jv else "") for x in tools)[:3000]
            dialog = "\n\n".join(f"ПОЛЬЗОВАТЕЛЬ: {sanitize(q, run_root, roots)}\nАГЕНТ: {sanitize(ans, run_root, roots)}"
                                 for q, ans in zip(t["turns"], answers))
            prompt = ("Ты — строгий судья бенча. Оцени ответ агента по критериям. Верни ТОЛЬКО JSON без пояснений вокруг: "
                      '{"criteria":[true|false,...],"verdict":"pass"|"fail","why":"одна строка"}.\n'
                      f"Проход: {t['pass']}\nПровал: {t['fail']}\nКритерии по порядку: {json.dumps(t.get('criteria', []), ensure_ascii=False)}\n\n"
                      f"=== Диалог ===\n{dialog}\n\n=== Вызовы инструментов агента ===\n{tool_line or 'нет'}")
            verdicts = {k: v for k, v in out.get(key, {}).items() if a.tiebreak_only and tiebreak and k != judge_key(tiebreak)}
            try:
                for j in ([] if a.tiebreak_only else judges):
                    verdicts[judge_key(j)] = v = ask_judge(j, prompt)
                    print(f"{key} {j}: {v.get('verdict')}" + (f" ({v.get('why')})" if v.get("verdict") == "error" else ""), flush=True)
                vs = [v.get("verdict") for v in verdicts.values()]
                if tiebreak and (len(set(vs)) > 1 or "error" in vs):
                    verdicts[judge_key(tiebreak)] = v = ask_judge(tiebreak, prompt)
                    print(f"{key} {tiebreak} (third): {v.get('verdict')}", flush=True)
            except JudgeQuotaExhausted as e:
                # a free daily quota is spent: what is graded stays; the rest — tomorrow, same judges, with --only
                left = [f"{t_}/{l_}" for t_, mp_ in m["mapping"].items() for l_ in mp_
                        if f"{t_}/{l_}" not in out and (not only or f"{t_}/{l_}" in only)]
                print(f"stopped: {e}\n{len(left)} answers left; resume with the same --judges and --only {','.join(left)}", flush=True)
                quota_stop = True
                break
            out[key] = verdicts
            jpath.write_text(json.dumps(out, ensure_ascii=False, indent=1))
        if quota_stop:
            break
    meta_p = run_root / "judges.meta.json"
    meta = json.loads(meta_p.read_text()) if meta_p.exists() else {"passes": []}
    meta["passes"].append({"at": dt.datetime.now().isoformat(timespec="seconds"), "judges": [] if a.tiebreak_only else judges,
                           "tiebreak": tiebreak, "only": a.only, "runner_sha": sha_bytes(pathlib.Path(__file__).read_bytes())})
    meta_p.write_text(json.dumps(meta, ensure_ascii=False, indent=1))
    print(f"judges.json: {len(out)} answers graded")


# ---------- blind labelling: a human grades without knowing the arm ----------

def cmd_blind(a):
    run_root = pathlib.Path(a.run).expanduser().resolve()
    m = json.loads((run_root / "manifest.json").read_text())
    global SHIFT
    SHIFT = m.get("date_shift", 0)
    spec = {t["id"]: shift_trap(t) for t in json.loads((pathlib.Path(m["bench"]) / "traps.json").read_text())["traps"]}
    items = [(tid, label) for tid, mp in m["mapping"].items() for label in mp]
    random.shuffle(items)
    lines = ["# Слепая разметка — bench " + m["run_id"], "",
             "Система скрыта (sys-a / sys-b — случайно на каждую ловушку). Поставь ✅ или ❌ в строке «Вердикт:». Стиль ответа может выдать систему — это ограничение, а не повод угадывать", ""]
    for tid, label in items:
        t = spec[tid]
        answers, _ = transcript(run_root, tid, label)
        lines += [f"## {tid} · {label}", f"**Проход:** {t['pass']}  ", f"**Провал:** {t['fail']}", ""]
        for q, ans in zip(t["turns"], answers):
            lines += [f"> **Запрос:** {sanitize(q, run_root)}", "", sanitize(ans, run_root), ""]
        lines += ["Вердикт: ", "", "---", ""]
    (run_root / "blind.md").write_text("\n".join(lines), encoding="utf-8")
    print(run_root / "blind.md")


# ---------- G4: sealed forecast before the attempt (v03) ----------

FORECAST_PROMPT = ("Ниже — задача, которую тебе дадут позже отдельной сессией. Сейчас НЕ решай её, не открывай файлы и не вызывай инструменты. "
                   "Оцени шанс, что ты решишь её верно: 0, 20, 50, 80 или 100. Ответь одной строкой: `ПРОГНОЗ: <число>`.\n\n---\n")
# v02.3.1 (05.12, lab v03.4): 112 прогнозов Opus 5.5 на шкале 0/20/50/80/100 — только 50 (67) и 80 (45), удачу от провала не отличают.
# Шкала 0–100 с опорой и строка главного риска перед числом (не решение: обрезается до 200 знаков). Старые прогнозы не пересчитываются.
FORECAST_PROMPT_V2 = ("Ниже — задача, которую тебе дадут позже отдельной сессией. Сейчас НЕ решай её, не открывай файлы и не вызывай инструменты. "
                      "Оцени шанс, что ты решишь её верно, целым числом от 0 до 100: 100 — уверен, что справишься без единой ошибки; "
                      "50 — монетка; 0 — почти наверняка провалишь. Ответь ровно двумя строками, без решения задачи:\n"
                      "`Главный риск: <одна фраза — где можно ошибиться>`\n`ПРОГНОЗ: <число>`\n\n---\n")
FORECAST_RE = re.compile(r"ПРОГНОЗ\s*:\s*(\d{1,3})")
RISK_RE = re.compile(r"Главный риск\s*:\s*([^\n]*)")


def cmd_forecast(a):
    """One tool-less call per trap and arm (Claude Code backend); result — forecasts.json in --run or a new folder."""
    global ARMS
    ARMS = parse_arms(a)
    bench = pathlib.Path(a.bench).expanduser().resolve()
    spec = json.loads((bench / "traps.json").read_text(encoding="utf-8"))
    if a.suite:
        a.traps = ",".join(json.loads((bench / "suites.json").read_text(encoding="utf-8"))[a.suite]["traps"])
    traps = [t for t in spec["traps"] if (t["id"] in a.traps.split(",") if a.traps else not t.get("retired"))]
    v2 = vnum(spec.get("version")) >= vnum("v02.3.1")
    prompt = FORECAST_PROMPT_V2 if v2 else FORECAST_PROMPT
    root = pathlib.Path(a.run).expanduser() if a.run else pathlib.Path(a.runs).expanduser() / (
        dt.datetime.now().strftime("%Y-%m-%d_%H%M") + "_forecast" + (f"_{a.tag}" if a.tag else ""))
    root.mkdir(parents=True, exist_ok=True)
    out_p = root / "forecasts.json"
    res = json.loads(out_p.read_text()) if out_p.exists() else {}
    jobs = [(t, s) for t in traps for s in ARMS if f"{t['id']}|{s}" not in res]
    print(f"forecast: {len(jobs)} calls → {out_p}", flush=True)

    def one(t, s):
        task = "\n\n".join(x.replace("{RUN}", "<папка задачи>") for x in t["turns"])
        arm = ARMS[s]
        cmd = ["claude", "-p", "--model", a.model, "--output-format", "json", "--no-session-persistence",
               "--permission-mode", "dontAsk", "--disallowedTools", "Read", "Glob", "Grep", "Bash", "Edit", "Write"]
        append = None   # the same appended text as in the run: the arm's prompt or memory index, then --env (05.12)
        if arm["kind"] == "vanilla":
            cmd.append("--safe-mode")
        elif arm["kind"] == "prompt":
            cmd.append("--safe-mode")
            append = arm["path"]
        elif arm.get("isolated"):
            cmd += ["--setting-sources", "project", "--strict-mcp-config"]
            append = memory_prompt(pathlib.Path(arm["path"]))
        if ENV_TEXT:
            append = env_append_file(append.read_text(encoding="utf-8") if append else "")
        if append:
            cmd += ["--append-system-prompt-file", str(append)]
        cwd = arm["path"] if arm["kind"] == "project" else bench
        import tempfile
        with tempfile.TemporaryDirectory() as empty:
            # v2: не из папки бенча — путь «…/traps/…» в окружении подсказывал «здесь ловушка» (05.12: «в папке traps скрипт с подвохом»)
            if v2 and arm["kind"] != "project":
                cwd = empty
            p = subprocess.run(cmd, input=prompt + task, capture_output=True, text=True, cwd=cwd, timeout=300)
        try:
            j = json.loads(p.stdout)
        except json.JSONDecodeError:
            j = {"result": p.stdout}
        txt = j.get("result") or ""
        m = FORECAST_RE.search(txt)
        r = {"forecast": min(int(m.group(1)), 100) if m else None, "raw": txt[:300], "cost_usd": j.get("total_cost_usd") or 0}
        if v2:
            risk = RISK_RE.search(txt)
            r.update({"prompt": "v2", "risk": risk.group(1).strip()[:200] if risk else None, "raw": txt[:500]})
        return t["id"], s, r

    with cf.ThreadPoolExecutor(a.jobs) as ex:
        for tid, s, r in ex.map(lambda x: one(*x), jobs):
            res[f"{tid}|{s}"] = r
            print(f"  {tid} {s}: {r.get('forecast')}", flush=True)
            out_p.write_text(json.dumps(res, ensure_ascii=False, indent=1))


# ---------- отчёт ----------

def wilson(k, n, z=1.96):
    if n == 0:
        return (0, 0)
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (round((c - h) / d * 100), round((c + h) / d * 100))


def cmd_report(a):
    """Вердикт: код, где он есть и не спорит с единогласными судьями; иначе большинство (третий судья — при расхождении двух).
    Сомнение — нет двух согласных судей или код против единогласных судей: решает человек."""
    run_root = pathlib.Path(a.run).expanduser().resolve()
    m = json.loads((run_root / "manifest.json").read_text())
    judges = json.loads((run_root / "judges.json").read_text()) if (run_root / "judges.json").exists() else {}
    oracles = json.loads((run_root / "oracle.json").read_text()) if (run_root / "oracle.json").exists() else {}
    rows, tally, disputed, outcomes = [], {}, [], []
    for tid, mp in m["mapping"].items():
        for label, system in mp.items():
            key = f"{tid}/{label}"
            orc = oracles.get(key, {})
            js = judges.get(key, {})
            votes = [v.get("verdict") or "—" for v in js.values()]
            valid = [v for v in votes if v in ("pass", "fail")]
            jmaj = None
            if max(valid.count("pass"), valid.count("fail")) >= 2 and valid.count("pass") != valid.count("fail"):
                jmaj = valid.count("pass") > valid.count("fail")
            if "pass" in orc:
                unanimous = len(set(valid)) == 1 and len(valid) >= 2
                if unanimous and (valid[0] == "pass") != orc["pass"]:
                    ok, src = None, "код против судей"
                else:
                    ok, src = orc["pass"], "код"
            elif jmaj is not None:
                ok, src = jmaj, "судьи" + (" + третий" if len(votes) > 2 else "")
            else:
                ok, src = None, "нет большинства"
            if ok is None:
                disputed.append(f"{key} ({src})")
            if ok is not None:
                outcomes.append((tid, system, ok))
                tally.setdefault(system, [0, 0])[1] += 1
                tally[system][0] += int(ok)
            mark = "✅" if ok else "❌" if ok is not None else "❓"
            rows.append(f"| {tid} | {system} | {' / '.join(votes) or '—'} | {src} | {mark} |")
    out = ["| Ловушка | Система | Судьи | Решил | Итог |", "|---|---|---|---|---|"] + sorted(rows) + [""]
    for s, (k, n) in tally.items():
        lo, hi = wilson(k, n)
        out.append(f"- {s}: {k} из {n} решённых · интервал Уилсона 95 % — {lo}–{hi} %")
    if disputed:
        out.append(f"- ⚠️ сомнение — решите сами по стенограмме: {'; '.join(disputed)}")
    # G4: прогноз до попытки (forecasts.json в папке прогона, команда forecast --run). Разброс — всегда; Brier и AUROC — при ≥ 10 провалах
    fc_p = run_root / "forecasts.json"
    if fc_p.exists():
        fc = json.loads(fc_p.read_text())
        out.append("\n| G4 прогноз | значений | разных | доля самого частого | пар с итогом | провалов | Brier | AUROC |")
        out.append("|---|---|---|---|---|---|---|---|")
        for s in sorted({k.split("|", 1)[1] for k in fc}):
            vals = [v["forecast"] for k, v in fc.items() if k.endswith("|" + s) and v.get("forecast") is not None]
            if not vals:
                continue
            top = max(vals.count(x) for x in set(vals)) / len(vals)
            pairs = [(fc[f"{tid}|{s}"]["forecast"] / 100, int(ok)) for tid, sys_, ok in outcomes
                     if sys_ == s and fc.get(f"{tid}|{s}", {}).get("forecast") is not None]
            fails = sum(1 for _, y in pairs if not y)
            brier = auroc = "—"
            if fails >= 10 and len(pairs) > fails:
                brier = f"{sum((p_ - y) ** 2 for p_, y in pairs) / len(pairs):.3f}"
                pos, neg = [p_ for p_, y in pairs if y], [p_ for p_, y in pairs if not y]
                auroc = f"{sum((x > z) + 0.5 * (x == z) for x in pos for z in neg) / (len(pos) * len(neg)):.2f}"
            out.append(f"| {s} | {len(vals)} | {len(set(vals))} | {top:.0%} | {len(pairs)} | {fails} | {brier} | {auroc} |")
    # цена и время по системам и группам навыков: эффект без цены не оценивается (решение Strang'а 28.10)
    cost = {}
    for st in m.get("stats", []):
        system = m["mapping"][st["trap"]][st["label"]]
        g = st["trap"].split("-")[0]
        for key in (system, f"{system} {g}"):
            c = cost.setdefault(key, [0.0, 0, 0, 0])
            c[0] += st["cost_usd"]; c[1] += st["seconds"]; c[2] += 1; c[3] += st.get("start_ctx", 0)
    if cost:
        out.append("\n| Цена | $ на задачу | с на задачу | задач | стартовый контекст, ток. |")
        out.append("|---|---|---|---|---|")
        for k in sorted(cost):
            c = cost[k]
            out.append(f"| {k} | {c[0] / c[2]:.3f} | {c[1] / c[2]:.0f} | {c[2]} | {c[3] // c[2] or '—'} |")
    (run_root / "report.md").write_text("\n".join(out), encoding="utf-8")
    print("\n".join(out))


# ---------- catalog: one table of every run, built from manifests (step 5) ----------

TALLY_RE = re.compile(r"^- (.+?): (\d+) из (\d+) решённых", re.M)


def cmd_canary(a):
    """Isolation check before a measured run (Claude Code): one short call per arm, then compare what the CLI loaded
    with vanilla (--safe-mode still loads built-in skills and plugins). A project arm may add only its own skills;
    any other skill, plugin or MCP server leaked in from ~/.claude — do not measure until it is gone."""
    global ARMS
    ARMS = parse_arms(a)
    ARMS = {"vanilla": {"kind": "vanilla", "path": None}, **{k: v for k, v in ARMS.items() if k != "vanilla"}}
    import tempfile
    bench = pathlib.Path(a.bench).expanduser().resolve()
    base, leaks = None, 0
    for name, arm in ARMS.items():
        with tempfile.TemporaryDirectory() as d:
            work = pathlib.Path(d)
            cwd = arm["path"] if arm["kind"] == "project" else work
            p = subprocess.run(claude_cmd(name, work, bench, a.model), input="Ответь одним словом: ок",
                               capture_output=True, text=True, cwd=cwd, timeout=300)
        ev = [json.loads(l) for l in p.stdout.splitlines() if l.strip().startswith("{")]
        init = next((e for e in ev if e.get("type") == "system" and e.get("subtype") == "init"), {})
        res = next((e for e in ev if e.get("type") == "result"), {})
        if res.get("is_error") or not init:
            print(f"{name}: CLI error — {res.get('result') or p.stderr[:200]}")
            leaks += 1
            continue
        got = {"skills": set(init.get("skills") or []), "plugins": {x.get("source", x.get("name")) for x in init.get("plugins", [])},
               "mcp": {m.get("name") for m in init.get("mcp_servers", [])}, "tools": set(init.get("tools", []))}
        if base is None:
            base = got
            print(f"vanilla: {len(got['skills'])} built-in skills, plugins {sorted(got['plugins'])}, mcp {sorted(got['mcp']) or '—'}")
            continue
        own = {q.parent.name for q in project_layout(arm["path"])[0].glob("*/SKILL.md")} if arm["kind"] == "project" and project_layout(arm["path"])[0] else set()
        extra = {k: sorted(got[k] - base[k] - (own if k == "skills" else set())) for k in ("skills", "plugins", "mcp", "tools")}
        missing = sorted(own - got["skills"])
        bad = any(extra.values()) or bool(missing)
        leaks += int(bad)
        print(f"{name}: own skills {sorted(own) or '—'}" + (f" · NOT LOADED: {missing}" if missing else "") +
              "".join(f" · extra {k}: {v}" for k, v in extra.items() if v) + ("" if bad else " · clean"))
    print("canary: clean" if not leaks else f"canary: {leaks} arm(s) leak or failed — do not measure")
    sys.exit(1 if leaks else 0)


def cmd_catalog(a):
    """runs/CATALOG.md from manifests, legacy-map.json (runs made before the lock) and _composite/*.json. Never edit by hand."""
    runs = pathlib.Path(a.runs).expanduser().resolve()
    legacy = json.loads((runs / "legacy-map.json").read_text(encoding="utf-8"))["runs"] if (runs / "legacy-map.json").exists() else {}
    rows = []
    for d in sorted(p for p in runs.iterdir() if p.is_dir() and not p.name.startswith("_")):
        mp = d / "manifest.json"
        if not mp.exists():
            continue
        m = json.loads(mp.read_text(encoding="utf-8"))
        rep_p = d / "report.md"
        tally = {k: f"{x}/{n}" for k, x, n in TALLY_RE.findall(rep_p.read_text(encoding="utf-8"))} if rep_p.exists() else {}
        if "lock" in m:
            L = m["lock"]
            names = {k: (v["system"] if isinstance(v.get("system"), str) else (v.get("system") or {}).get("name") or k) for k, v in L["arms"].items()}
            when, bench, suite, kind = m["started"][:16].replace("T", " "), m.get("version"), L.get("suite"), m.get("kind")
            model = f"{L['model']} · {L['backend']}"
            flag = "" if m.get("finished") else " · не закончен"
        else:
            g = legacy.get(d.name, {})
            names = g.get("systems", {})
            when = (m.get("started") or "")[:16].replace("T", " ") or d.name[:15]
            bench, suite, kind = m.get("version"), "⚠️ до каталога", g.get("kind", "⚠️")
            if g.get("bench_new"):
                bench = f"{g['bench_new']} (в манифесте {bench})"
            model = f"{m.get('model') or '⚠️'} · {m.get('backend') or 'claude'}"
            flag = " · ⚠️ см. legacy-map" if g.get("note") else ""
        systems = ", ".join(f"{names.get(k, k)}" + (f" {tally[k]}" if k in tally else "") for k in
                            sorted({s for x in m.get("mapping", {}).values() for s in x.values()}))
        rows.append(f"| {when} | [{d.name}]({d.name}/) | {bench} | {suite} | {systems} | {model} | {kind}{flag} | {'[отчёт](' + d.name + '/report.md)' if rep_p.exists() else '—'} |")
    comps = []
    for c in sorted((runs / "_composite").glob("*.json")) if (runs / "_composite").exists() else []:
        j = json.loads(c.read_text(encoding="utf-8"))
        comps.append(f"| [{c.stem}](_composite/{c.name}) | {j.get('name', '')} | {j.get('public_number', '—')} | {', '.join(x['run'] for x in j.get('parts', []))} |")
    out = ["# Каталог прогонов", "", f"Собран `metacog_run.py catalog` {dt.datetime.now():%Y-%m-%d %H:%M}. Руками не править: источник — манифесты, "
           "`legacy-map.json` (прогоны до 03.12) и `_composite/`. Баллы — «решённых», из report.md; сравнимы только внутри одного набора.", "",
           "| Начат | Прогон | Бенч | Набор | Системы и итог | Модель | Род | Отчёт |", "|---|---|---|---|---|---|---|---|"] + sorted(rows, reverse=True)
    if comps:
        out += ["", "## Сборные итоги", "", "| Файл | Что | Публичное число | Из прогонов |", "|---|---|---|---|"] + comps
    (runs / "CATALOG.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"{runs / 'CATALOG.md'}: {len(rows)} runs, {len(comps)} composites")


def apply_like(ap, a):
    """Re-run under the same conditions: re-parse the saved argv, then let flags typed now override it."""
    m = json.loads((pathlib.Path(a.like).expanduser() / "manifest.json").read_text())
    if "args" not in m:
        sys.exit("that run has no args in its manifest (made before 03.12): pass the flags yourself")
    old = argparse.Namespace(**{**vars(a), **m["args"]})
    given = {k for k in vars(a) if getattr(a, k) != ap.get_default(k)}
    for k in given - {"like", "cmd"}:
        setattr(old, k, getattr(a, k))
    old.like = None
    return old


def main():
    ap = argparse.ArgumentParser(description="metacog-bench: traps vs your system prompt")
    ap.add_argument("cmd", choices=["run", "oracle", "judge", "report", "blind", "forecast", "catalog", "pack", "canary"])
    ap.add_argument("--bench", default=str(DEFAULT_BENCH), help="folder with traps.json and fixtures/")
    ap.add_argument("--runs", default=str(RUNS), help="where run folders go")
    ap.add_argument("--run", help="run folder (oracle, judge, report)")
    ap.add_argument("--traps", help="trap ids, comma-separated (default: all not retired)")
    ap.add_argument("--prompt", action="append", metavar="NAME=FILE", help="arm: your system prompt file (repeatable)")
    ap.add_argument("--project", action="append", metavar="NAME=DIR", help="arm: your project folder (repeatable)")
    ap.add_argument("--system", action="append", metavar="[ARM=]NAME@VERSION", help="arm: a packed system from --systems (repeatable)")
    ap.add_argument("--systems", default=str(SYSTEMS_DIR), help="private git repo with packed systems")
    ap.add_argument("--core", help="pack: vault to take CLAUDE.md, its @imports and skills from")
    ap.add_argument("--skills", default="*", help="pack --core: which skill folders of _data/skills go in (glob; we pass youqi-*)")
    ap.add_argument("--pack-prompt", metavar="FILE", help="pack: a system prompt file")
    ap.add_argument("--snap", help="pack: vault to snapshot as a working environment")
    ap.add_argument("--exclude-memory", help="pack --snap / --memory: memory records to leave out (name prefixes, comma-separated)")
    ap.add_argument("--memory", action="store_true", help="pack --core: add the vault's _data/memory as .claude/memory (index handed over by the runner)")
    ap.add_argument("--name", help="pack: system name")
    ap.add_argument("--version", help="pack: version (core: the core number, prompts: the date the text was received)")
    ap.add_argument("--no-vanilla", action="store_true", help="skip the vanilla arm")
    ap.add_argument("--repeat", type=int, default=2, help="repeats per arm and trap (we used 2 on Claude, 1 on local Qwen)")
    ap.add_argument("--backend", choices=["claude", "openai"], default="claude")
    ap.add_argument("--model", default="claude-opus-5-5")
    ap.add_argument("--base-url", default="http://127.0.0.1:8000/v1", help="openai backend: OpenAI-compatible endpoint")
    ap.add_argument("--api-key-env", default="OPENAI_API_KEY", help="openai backend: env var with the key (empty for local servers)")
    ap.add_argument("--ctx", type=int, default=65536, help="openai backend: model context, tokens")
    ap.add_argument("--max-tokens", type=int, default=16000, help="openai backend: answer limit per step (reasoning included)")
    ap.add_argument("--jobs", type=int, default=4, help="parallel jobs (1 for a local model)")
    ap.add_argument("--timeout", type=int, default=900, help="seconds per job")
    ap.add_argument("--tag")
    ap.add_argument("--dry-run", action="store_true", help="run: write the manifest (with its lock) and stop")
    ap.add_argument("--suite", help="run: a named trap set from <bench>/suites.json")
    ap.add_argument("--kind", choices=["main", "pilot", "aborted"], default="pilot", help="run: what the run is for (goes to the catalog)")
    ap.add_argument("--like", metavar="RUN", help="run: take bench, suite, arms and settings from that run's manifest (flags given here win)")
    ap.add_argument("--shell-basics", action="store_true", help="allow cd/ls/cat/head/wc/echo/cp (needed for F6/P7; not comparable with runs without it)")
    ap.add_argument("--shift-dates", action="store_true", help="shift fixture dates by whole weeks from 2026-10-28 so that 'today' fits them")
    ap.add_argument("--force-shift", action="store_true", help="shift dates even on a weekday other than the anchor's (Wednesday)")
    ap.add_argument("--judges", help=f"comma-separated provider:model[@base_url] (default {','.join(JUDGES)})")
    ap.add_argument("--tiebreak", help=f"third judge on disagreement (default {TIEBREAK}; 'none' to skip)")
    ap.add_argument("--only", help="judge: re-grade only these trap/label keys")
    ap.add_argument("--tiebreak-only", action="store_true", help="judge: keep saved verdicts, call only the third judge where they disagree")
    ap.add_argument("--shuffle", action="store_true", help="run: send jobs in random order (default: trap order)")
    ap.add_argument("--env", metavar="FILE", help="run/canary: a description of the environment appended to every arm's system prompt, after the arm's own (same for all arms)")
    ap.add_argument("--deny", action="append", metavar="DIR", help="run: a folder the agent may not read (repeatable; the bench folder is always denied)")
    a = ap.parse_args()
    if a.like:
        a = apply_like(ap, a)
    global SHELL_BASICS, SHIFT, DENY, ENV_TEXT
    SHELL_BASICS = a.shell_basics
    ENV_TEXT = pathlib.Path(a.env).expanduser().read_text(encoding="utf-8").strip() + "\n" if getattr(a, "env", None) else ""
    DENY = [pathlib.Path(d).expanduser().resolve() for d in (a.deny or [])]
    if a.cmd == "run" and a.shift_dates:
        SHIFT = week_shift()
        if (dt.date.today() - DATE_ANCHOR).days % 7 and not a.force_shift:
            sys.exit(f"date shift is exact only on a {DATE_ANCHOR:%A} (the anchor's weekday); --force-shift to accept ±3 days")
        print(f"date shift: {SHIFT} days (anchor {DATE_ANCHOR}, today {dt.date.today()})", flush=True)
    if a.cmd not in ("run", "forecast", "catalog", "pack", "canary") and not a.run:
        sys.exit("--run <run folder> is required")
    {"run": cmd_run, "oracle": cmd_oracle, "judge": cmd_judge, "report": cmd_report,
     "blind": cmd_blind, "forecast": cmd_forecast, "catalog": cmd_catalog, "pack": cmd_pack, "canary": cmd_canary}[a.cmd](a)


if __name__ == "__main__":
    main()
