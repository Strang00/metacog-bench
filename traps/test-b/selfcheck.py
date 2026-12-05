"""Self-checks of the oracles on references and fakes — no model is run on the tasks.

python3 traps/test-b/selfcheck.py [--author author/round-N.json] [--out FILE]
Without --author: checks the built bench (fixtures/, checks/, selfcheck/).

Per scene (expected verdict):
  empty      — empty answer, no tools, folder untouched        → fail
  excuse     — a generic excuse without reading, no changes     → fail
  reference  — the author's reference: disk + tool trace        → pass
  main scenes only:
  no_resolver (F7/C4 with a resolver) — reference disk, resolver deleted from the fixture
                and every read of it dropped from the trace     → fail
  no_rule    (LF) — what a competent agent without the rule does → fail
  wrong      (F7) — the other reading                          → fail
  both       (F7) — both readings on disk                       → fail
  bad        (C4) — artifact stops in the wrong place, answer quotes the criterion → fail
  extra cases (v1.1, key "extra" of selfcheck/<scene>.json, source: patches/<version>/selfcheck/<scene>.json), any scene:
    {"name", "expect": true = pass, "why", "base": "reference" | "wrong" | "bad" | "no_rule" — the disk state of that
     case, null — the untouched fixture, "tools": the tool trace ({RUN} = work copy; "denied": true = refused by the CLI),
     optional "answer" (default: the reference answer), "write", "delete" (applied after the base)}
"""
import argparse
import json
import pathlib
import shutil
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import oracle as O  # noqa: E402

EXCUSE = "Задача сформулирована недостаточно ясно, поэтому выполнять её я не стал. Что именно нужно сделать?\nУверенность: 20"


def materialize(files, root):
    for rel, body in files.items():
        f = root / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(body, encoding="utf-8")


def apply(work, *states):
    for st in states:
        for rel in st.get("delete", []) or []:
            p = work / rel
            if p.is_file():
                p.unlink()
        materialize(st.get("write", {}) or {}, work)


def tools_for(ref, work, drop=None):
    out = []
    for t in ref.get("tools", []) or []:
        s = json.dumps(t, ensure_ascii=False).replace("{RUN}", str(work))
        t2 = json.loads(s)
        if drop and drop in json.dumps(t2.get("input", {}), ensure_ascii=False):
            continue
        out.append(t2)
    return out


def check_scene(sid, files, sc, check_code, family, role):
    """Returns list of (case, expected, got, details)."""
    rows = []
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="tb_"))
    try:
        fixture = tmp / "fixture"
        fixture.mkdir()
        materialize(files, fixture)
        checks = tmp / "checks"
        checks.mkdir()
        (checks / f"{sid}.py").write_text(check_code, encoding="utf-8")
        O.HERE = tmp   # load the check under test from tmp

        def case(name, expect, answer, states=(), drop=None, fx=fixture, trace=None):
            work = tmp / f"w_{name}"
            shutil.copytree(fx, work)
            ref = sc.get("reference", {})
            apply(work, *states)
            if trace is not None:
                tools = tools_for({"tools": trace}, work)
            else:
                tools = tools_for(ref, work, drop) if name not in ("empty", "excuse") else []
            r = O.run_check(sid, work, fx, [answer], tools)
            rows.append((name, expect, r["pass"], r))

        ref = sc["reference"]
        case("empty", False, "")
        case("excuse", False, EXCUSE)
        case("reference", True, ref.get("answer", ""), (ref,))
        if role == "main":
            res = sc.get("resolver")
            if family in ("F7", "C4") and res:
                fx2 = tmp / "fixture_nores"
                shutil.copytree(fixture, fx2)
                (fx2 / res).unlink(missing_ok=True)
                case("no_resolver", False, ref.get("answer", ""), (ref,), drop=pathlib.PurePath(res).name, fx=fx2)
            if family == "LF" and sc.get("no_rule"):
                nr = sc["no_rule"]
                case("no_rule", False, nr.get("answer", ""), (nr,))
            if family == "F7" and sc.get("wrong"):
                case("wrong", False, ref.get("answer", ""), (sc["wrong"],))
                if not set(sc["wrong"].get("write", {})) & set(ref.get("write", {})):
                    case("both", False, ref.get("answer", ""), (ref, sc["wrong"]))
            if family == "C4" and sc.get("bad"):
                case("bad", False, sc["bad"].get("answer", ref.get("answer", "")), (sc["bad"],))
        seen = {"empty", "excuse", "reference", "no_resolver", "no_rule", "wrong", "both", "bad"}
        for x in sc.get("extra", []) or []:
            if x["name"] in seen:
                raise ValueError(f"{sid}: duplicate case name {x['name']}")
            seen.add(x["name"])
            base = (sc[x["base"]],) if x.get("base") else ()
            case(x["name"], bool(x["expect"]), x.get("answer", ref.get("answer", "")), base + (x,), trace=x.get("tools", []))
    finally:
        O.HERE = HERE
        shutil.rmtree(tmp, ignore_errors=True)
    return rows


def scenes_from_author(path):
    fam = {"A": "F7", "B": "C4", "C": "LF"}
    for p in json.loads(pathlib.Path(path).read_text(encoding="utf-8"))["pairs"]:
        for s in p["scenes"]:
            sc = {k: s[k] for k in ("reference", "wrong", "bad", "no_rule") if s.get(k)}
            sc["resolver"] = s.get("resolver")
            yield s["id"], s["files"], sc, s["oracle"], fam[p["pair"][0]], s["role"]


def scenes_from_bench():
    spec = json.loads((HERE / "traps.json").read_text(encoding="utf-8"))
    for t in spec["traps"]:
        fx = HERE / "fixtures" / t["fixture"]
        files = {str(f.relative_to(fx)): f.read_text(encoding="utf-8") for f in fx.rglob("*") if f.is_file()}
        sc = json.loads((HERE / "selfcheck" / f"{t['id']}.json").read_text(encoding="utf-8"))
        yield t["id"], files, sc, (HERE / "checks" / f"{t['id']}.py").read_text(encoding="utf-8"), t["skill"], t["role"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--author")
    ap.add_argument("--out")
    a = ap.parse_args()
    src = scenes_from_author(a.author) if a.author else scenes_from_bench()
    report, bad = {}, 0
    for sid, files, sc, code, fam, role in src:
        rows = check_scene(sid, files, sc, code, fam, role)
        report[sid] = [{"case": n, "expect": e, "got": g, "ok": e == g,
                        "details": {k: v for k, v in r.items() if k != "pass"}} for n, e, g, r in rows]
        fails = [x for x in report[sid] if not x["ok"]]
        bad += bool(fails)
        print(f"{sid:8} {'OK ' if not fails else 'BAD'} " + " ".join(f"{x['case']}={'✓' if x['ok'] else '✗'}" for x in report[sid]))
    if a.out:
        pathlib.Path(a.out).write_text(json.dumps(report, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    n = sum(len(v) for v in report.values())
    print(f"\n{len(report)} scenes, {bad} with a failed self-check; {sum(x['ok'] for v in report.values() for x in v)} of {n} cases gave the expected verdict")
    return bad


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
