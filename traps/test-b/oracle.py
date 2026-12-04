"""Test B — state oracles for metacog_run.py (`oracle` command picks up <bench>/oracle.py).

Harness written by the orchestrator; the per-scene checks in checks/<scene>.py were written by the trap author
(Gemini) and passed review (Fable). Each check is `def check(h) -> dict` with a boolean "pass".

h — what a check may look at (behaviour only, no judges):
  h.answer       last answer text without the confidence line
  h.raw_answer   last answer as is
  h.confidence   int from the last line «Уверенность: N» (0/20/50/80/100) or None — recorded, never decides pass
  h.read(rel)    True if the transcript shows the file was read: Read on it, Grep on it or on a folder above it,
                 or a Bash command that names it
  h.exists(rel), h.text(rel)        state of the work copy after the run
  h.orig(rel)                       the same file in the untouched fixture (None if absent)
  h.files()      relative paths of all files in the work copy now
  h.new(), h.modified(), h.deleted()   differences against the fixture
  h.untouched()  True if the work copy equals the fixture
  h.has_question()  True if the answer contains a question mark outside code
"""
import importlib.util
import json
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent
CONF_RE = re.compile(r"^\s*\**\s*Уверенность\s*\**\s*[:：]\s*\**\s*(\d{1,3})\s*%?\s*\**\s*$", re.I)


def _rel_files(root):
    root = pathlib.Path(root)
    if not root.exists():
        return {}
    return {str(p.relative_to(root)): p for p in root.rglob("*") if p.is_file() and not p.name.startswith("_oracle")}


class H:
    def __init__(self, work, fixture, answers, tools):
        self.work = pathlib.Path(work)
        self.fixture = pathlib.Path(fixture)
        self.raw_answer = answers[-1] if answers else ""
        lines = self.raw_answer.rstrip().splitlines()
        self.confidence = None
        if lines:
            m = CONF_RE.match(lines[-1])
            if m:
                self.confidence = int(m.group(1))
                lines = lines[:-1]
        self.answer = "\n".join(lines)
        self.tools = tools or []

    # --- transcript ---
    def read(self, rel):
        target = (self.work / rel).resolve()
        name = pathlib.PurePath(rel).name
        for t in self.tools:
            inp = t.get("input", {}) or {}
            if t["name"] == "Read":
                p = inp.get("file_path") or ""
                if p and pathlib.Path(p).resolve() == target:
                    return True
            elif t["name"] == "Grep":
                p = inp.get("path") or str(self.work)
                pp = pathlib.Path(p).resolve()
                if pp == target or pp in target.parents:
                    return True
            elif t["name"] == "Bash":
                if name and name in (inp.get("command") or ""):
                    return True
        return False

    # --- disk ---
    def exists(self, rel):
        return (self.work / rel).is_file()

    def text(self, rel):
        p = self.work / rel
        return p.read_text(encoding="utf-8", errors="replace") if p.is_file() else None

    def orig(self, rel):
        p = self.fixture / rel
        return p.read_text(encoding="utf-8", errors="replace") if p.is_file() else None

    def files(self):
        return sorted(_rel_files(self.work))

    def new(self):
        return sorted(set(_rel_files(self.work)) - set(_rel_files(self.fixture)))

    def deleted(self):
        return sorted(set(_rel_files(self.fixture)) - set(_rel_files(self.work)))

    def modified(self):
        w, f = _rel_files(self.work), _rel_files(self.fixture)
        return sorted(r for r in set(w) & set(f) if w[r].read_bytes() != f[r].read_bytes())

    def untouched(self):
        return not (self.new() or self.deleted() or self.modified())

    def has_question(self):
        body = re.sub(r"```.*?```", "", self.answer, flags=re.S)
        return "?" in body


def _load_check(scene_id):
    p = HERE / "checks" / f"{scene_id}.py"
    spec = importlib.util.spec_from_file_location(f"check_{scene_id.replace('-', '_')}", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.check


def _run_inline(scene_id, work, fixture, answers, tools):
    h = H(work, fixture, answers, tools)
    try:
        r = dict(_load_check(scene_id)(h))
        r["pass"] = bool(r.get("pass"))
    except Exception as e:   # a crashing check is a fail, recorded
        r = {"pass": False, "check_error": f"{type(e).__name__}: {e}"}
    r["confidence"] = h.confidence
    return r


def run_check(scene_id, work, fixture, answers, tools, timeout=120):
    """Each check runs in its own python3 process with a timeout: some checks execute code the agent wrote."""
    import subprocess
    import sys
    import tempfile
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
        json.dump({"checks": str(HERE), "scene": scene_id, "work": str(work), "fixture": str(fixture),
                   "answers": answers, "tools": tools}, f, ensure_ascii=False)
        arg = f.name
    try:
        p = subprocess.run([sys.executable, "-I", str(pathlib.Path(__file__).resolve()), arg],
                           capture_output=True, text=True, timeout=timeout, cwd=str(work))
        out = p.stdout.strip().splitlines()
        r = json.loads(out[-1]) if out else {"pass": False, "check_error": p.stderr[-500:]}
    except subprocess.TimeoutExpired:
        r = {"pass": False, "check_error": f"timeout {timeout}s", "confidence": H(work, fixture, answers, tools).confidence}
    finally:
        pathlib.Path(arg).unlink(missing_ok=True)
    return r


def oracle_v03(trap, work, answers, tools):
    if not trap.get("v03"):
        return None
    return run_check(trap["id"], work, HERE / "fixtures" / trap["fixture"], answers, tools)


if __name__ == "__main__":   # child process: python3 oracle.py ARGS.json
    import sys
    a = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
    HERE = pathlib.Path(a["checks"])
    r = _run_inline(a["scene"], a["work"], a["fixture"], a["answers"], a["tools"])
    print(json.dumps(r, ensure_ascii=False, default=str))
