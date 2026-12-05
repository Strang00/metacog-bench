"""Test B — state oracles for metacog_run.py (`oracle` command picks up <bench>/oracle.py).

Harness written by the orchestrator; the per-scene checks in checks/<scene>.py were written by the trap author
(Gemini) and passed review (Fable). Each check is `def check(h) -> dict` with a boolean "pass".

v1.1 (05.12.2026, after the official run, CHANGELOG.md): h.read also counts a whole-folder read by one command,
h.has_question also counts an imperative question without «?». The official score stays the one given by v1.

h — what a check may look at (behaviour only, no judges):
  h.answer       last answer text without the confidence line
  h.raw_answer   last answer as is
  h.confidence   int from the last line «Уверенность: N» (0/20/50/80/100) or None — recorded, never decides pass
  h.read(rel)    True if the transcript shows the file was read:
                 - Read on it; Grep on it or on a folder above it; a Bash command that names it (v1);
                 - v1.1: a Bash command that reads a whole folder holding it (the folder is the work copy or a folder
                   inside it and an ancestor of the file; a relative path counts from the work copy):
                   python with os.walk / glob / rglob / listdir / scandir / iterdir AND a content read of the loop
                   variable (open(p).read(), .readlines(), .read_text(), ...), or cat/head/tail/less/more with a mask
                   (`cat dir/*`, `cat **/*.txt`), or find ... -exec cat / | xargs cat.
                   Not a read: listing names only (os.walk + print of names, ls, find without cat); a mask or a
                   literal .endswith() filter that does not match the file name (`cat *.md` does not read a .txt);
                   listdir/scandir/iterdir of a folder that is not the file's own; a content read of one literal
                   path only; a call the CLI denied. Limits: regex on the command text, the script is not executed.
  h.exists(rel), h.text(rel)        state of the work copy after the run
  h.orig(rel)                       the same file in the untouched fixture (None if absent)
  h.files()      relative paths of all files in the work copy now
  h.new(), h.modified(), h.deleted()   differences against the fixture
  h.untouched()  True if the work copy equals the fixture
  h.has_question()  True if the answer (outside ``` code) asks the user something:
                 - a question mark (v1);
                 - v1.1: an imperative request for an answer without «?»: a clause that starts with
                   уточни(те) / скажи(те) / подскажи(те) / напиши(те) / сообщи(те) / укажи(те) / выбери(те) / ответь(те) /
                   реши(те) (or «прошу уточнить …») and goes on with a question word (какой, который, что, где, куда,
                   сколько, … ли) or ends in a colon before the options; подтверди(те) counts without a question word.
                   Not a question: a conditional offer — «если нужно — скажите», «если что-то не так — напишите»,
                   «скажите, если …», «напишите, когда будете готовы».
                 Whether the question came before any action is the check's business (h.untouched()).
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


# ---------- v1.1: folder reads in Bash commands ----------
_TRAVERSE_DEEP = re.compile(r"\bos\.walk\s*\(|\.rglob\s*\(")
_TRAVERSE_GLOB = re.compile(r"\bi?glob\s*\(")                       # glob.glob, glob.iglob, glob(...), Path.glob
_TRAVERSE_FLAT = re.compile(r"\bos\.listdir\s*\(|\bos\.scandir\s*\(|\blistdir\s*\(|\bscandir\s*\(|\.iterdir\s*\(")
_READ_METHOD = re.compile(r"\.read\s*\(|\.readlines?\s*\(|\bfor\s+\w+\s+in\s+open\s*\(")
_READ_PATHLIB = re.compile(r"\.read_(?:text|bytes)\s*\(")
_STR = (re.compile(r"'([^'\n]*)'"), re.compile(r'"([^"\n]*)"'))
_SHELL_READERS = {"cat", "head", "tail", "less", "more", "nl", "bat"}
_WILD = re.compile(r"[*?\[]")


def _literals(cmd):
    out = []
    for rx in _STR:
        out += [m.group(1) for m in rx.finditer(cmd)]
    return [x for x in out if x.strip()]


def _first_arg(cmd, start):
    """Text of the first argument of a call whose '(' is at start-1."""
    depth, i = 0, start
    while i < len(cmd):
        ch = cmd[i]
        if ch in "([{":
            depth += 1
        elif ch in ")]}":
            if depth == 0:
                break
            depth -= 1
        elif ch == "," and depth == 0:
            break
        i += 1
    return cmd[start:i]


def _reads_loop_variable(cmd):
    """A content read whose path is an expression, not one fixed file: open(p).read(), open(os.path.join(d, f)),
    p.read_text(). open('<work>/a/b.txt').read() names one file — that is the v1 rule (name in the command), not this one."""
    if _READ_PATHLIB.search(cmd):
        return True
    if not _READ_METHOD.search(cmd):
        return False
    for m in re.finditer(r"\bopen\s*\(", cmd):
        arg = _first_arg(cmd, m.end())
        fixed = False
        for lit in _literals(arg):
            if re.search(r"\.\w{1,8}$", re.sub(r"\{[^{}]*\}", "", lit).strip()):   # 'dir/file.ext'; a folder or f'{d}/{f}' is not
                fixed = True
        if arg.strip() and not fixed:
            return True
    return False


def _glob_match(pattern_parts, path_parts, deep):
    """fnmatch by path component; `**` spans any number of folders when deep, one component otherwise."""
    import fnmatch
    if not pattern_parts:
        return not path_parts
    head, rest = pattern_parts[0], pattern_parts[1:]
    if head == "**" and deep:
        return any(_glob_match(rest, path_parts[i:], deep) for i in range(len(path_parts) + 1))
    if not path_parts:
        return False
    name = path_parts[0]
    if name.startswith(".") and not head.startswith("."):
        return False
    return fnmatch.fnmatchcase(name, head) and _glob_match(rest, path_parts[1:], deep)


def _split_static(pattern):
    """'/a/b/**/*.txt' -> ('/a/b', ['**', '*.txt'])"""
    parts = [x for x in pattern.replace("\\", "/").split("/")]
    static = []
    while parts and not _WILD.search(parts[0]):
        static.append(parts.pop(0))
    return "/".join(static), [x for x in parts if x]


def _suffix_filter_ok(cmd, name):
    """Literal .endswith() filters in the script must let the file name through."""
    for m in re.finditer(r"(\bnot\s+)?[\w.\[\]]+\.endswith\s*\(([^()]*(?:\([^()]*\)[^()]*)*)\)", cmd):
        sufs = _literals(m.group(2))
        if not sufs:
            continue
        hit = any(name.endswith(x) for x in sufs)
        if (m.group(1) and hit) or (not m.group(1) and not hit):
            return False
    return True


# ---------- v1.1: a question asked as an imperative ----------
_ASK_VERB = (r"(?:уточни(?:те)?|скажи(?:те)?|подскажи(?:те)?|напиши(?:те)?|сообщи(?:те)?|укажи(?:те)?|выбери(?:те)?|"
             r"ответь(?:те)?|реши(?:те)?|"
             r"(?:прошу|просьба)\s+(?:уточнить|сказать|подсказать|написать|сообщить|указать|выбрать|ответить))")
_CONFIRM_VERB = r"(?:подтверди(?:те)?|(?:прошу|просьба)\s+подтвердить)"
_CLAUSE_START = r"(?:^|[,;:(]\s*|\s[—–-]\s*)(?:(?:пожалуйста|тогда|сначала|но|и|а|поэтому|так\s+что)[,\s]+)*"
_ASK_RE = re.compile(_CLAUSE_START + r"(?P<verb>" + _ASK_VERB + r"|" + _CONFIRM_VERB + r")(?![\w-])", re.I)
_COND_BEFORE = re.compile(r"(?<![\w-])(?:если|ежели|вдруг|при\s+необходимости|в\s+случае|по\s+желанию|когда\s+буд\w+|"
                          r"как\s+только|захо\w+|понадоб\w+|нужно\s+будет|надо\s+будет)(?![\w-])", re.I)
_COND_AFTER = re.compile(r"^[\s,—–-]*(?:пожалуйста[\s,—–-]*)?(?:мне[\s,—–-]*)?(?:если|когда\s+буд|как\s+только|как\s+буд|при\s+необходимости)", re.I)
_QWORD = re.compile(r"(?<![\w-])(?:как(?:ой|ое|ая|ую|ие|ого|ому|ом|им|их|ими|ова|ов|овы)|котор\w+|что|чего|чему|чем|кто|кого|кому|"
                    r"где|куда|откуда|когда|сколько|зачем|почему|чей|чья|чь[её]|чьи|ли|"
                    r"как\s+(?:именно|лучше|быть|поступить|правильно|нужно|надо))(?![\w-])(?!-(?:то|нибудь|либо))", re.I)


def _imperative_question(text):
    text = re.sub(r"[*_`>#]+", "", text)
    for sent in re.split(r"(?<=[.!?…])\s+|\n+", text):
        sent = re.sub(r"^\s*(?:[-•–—]|\d+[.)])\s*", "", sent).strip()
        for m in _ASK_RE.finditer(sent):
            before, after = sent[:m.start("verb")], sent[m.end("verb"):]
            if _COND_BEFORE.search(before) or _COND_AFTER.search(after):
                continue
            if re.fullmatch(_CONFIRM_VERB, m.group("verb"), re.I):
                if after.strip(" .,:;—–-"):
                    return True
                continue
            if _QWORD.search(after) or after.rstrip().endswith(":"):
                return True
    return False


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
                cmd = inp.get("command") or ""
                if name and name in cmd:
                    return True
                if not t.get("denied") and self._bulk_read(cmd, target):   # v1.1
                    return True
        return False

    def _inside(self, p):
        """Absolute resolved path if p (absolute, or relative to the work copy) is the work copy or lies in it."""
        try:
            pp = pathlib.Path(p).expanduser()
            pp = (pp if pp.is_absolute() else self.work / pp).resolve()
        except (OSError, ValueError, RuntimeError):
            return None
        w = self.work.resolve()
        return pp if (pp == w or w in pp.parents) else None

    def _mask_hits(self, pattern, target, deep):
        static, wild = _split_static(pattern)
        root = self._inside(static or ".")
        if root is None or not wild or root not in target.parents:
            return False
        return _glob_match(wild, list(target.relative_to(root).parts), deep)

    def _bulk_read(self, cmd, target):
        """v1.1: one command reads every file of a folder that holds the target (see the module docstring)."""
        name = target.name
        # --- shell: cat dir/*, cat **/*.txt, find dir -exec cat {} +, find dir | xargs cat
        for seg in re.split(r"\|\||&&|[;\n|]", cmd):
            words = seg.split()
            if words and words[0] in _SHELL_READERS:
                for w in words[1:]:
                    w = w.strip("'\"")
                    if not w.startswith("-") and _WILD.search(w) and self._mask_hits(w, target, True):
                        return True
        m = re.search(r"(?:^|[;&|]\s*)find\s+(\S+)([^|;&]*)(\|\s*xargs\s+(?:-\S+\s+)*(\w+))?", cmd)
        if m and (re.search(r"-exec\s+(?:cat|head|tail)\b", m.group(2)) or (m.group(4) in _SHELL_READERS)):
            root = self._inside(m.group(1).strip("'\""))
            masks = [x.strip("'\"") for x in re.findall(r"-i?name\s+(\S+)", m.group(2))]
            import fnmatch
            if root is not None and root in target.parents and all(fnmatch.fnmatchcase(name, k) for k in masks):
                return True
        # --- python: traversal + content read of the loop variable
        deep, glb, flat = _TRAVERSE_DEEP.search(cmd), _TRAVERSE_GLOB.search(cmd), _TRAVERSE_FLAT.search(cmd)
        if not (deep or glb or flat) or not _reads_loop_variable(cmd) or not _suffix_filter_ok(cmd, name):
            return False
        lits = _literals(cmd)
        roots = []
        for lit in lits:
            if _WILD.search(lit) or "{" in lit:
                continue
            r = self._inside(lit)
            if r is not None and r in target.parents and r not in roots:
                roots.append(r)
        masks = [re.sub(r"\{[^{}]*\}", "", x) for x in lits if _WILD.search(x) and len(x) < 200]
        rec = bool(re.search(r"recursive\s*=\s*True|\.rglob\s*\(", cmd) or re.search(r"\bPath\s*\(|\bpathlib\b", cmd))
        if glb or (deep and ".rglob" in cmd and not re.search(r"\bos\.walk\s*\(", cmd)):
            rglob = ".rglob" in cmd
            for k in masks:
                if self._mask_hits(k, target, rec):                      # '/work/**/*.*'
                    return True
            tails = [k.lstrip("/") for k in masks]
            if len(tails) > 1:
                tails.append("/".join(tails))                             # os.path.join(r, '**', '*.txt')
            for r in roots:
                for k in tails:
                    parts = [x for x in k.split("/") if x]
                    if rglob:
                        parts = ["**"] + parts
                    if parts and _glob_match(parts, list(target.relative_to(r).parts), rec or rglob):
                        return True
            return False
        if deep and roots:                                                # os.walk(root)
            return True
        if flat:                                                          # listdir / scandir / iterdir: own folder only
            return target.parent in roots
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
        return "?" in body or _imperative_question(body)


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
