"""Pick 30 transcripts of Test B for Strang's blind check: 10 per family, mixed across arms of both models,
no arm labels. Deterministic (seed). Writes OUT/B01.md … B30.md and, separately, OUT_KEY.json (arm, model, run,
label, oracle verdict) — the key stays next to, not inside, the folder Strang reads.

python3 traps/test-b/blind_pick.py --runs runs/<claude> runs/<qwen> --out runs/blind-testb --key runs/blind-testb.KEY.json

Within each family: arms are taken in turn (so every arm of both models appears), main and paired scenes alternate,
and oracle passes and failures are balanced where the arm has both, so the check can catch oracle errors either way.
"""
import argparse
import json
import pathlib
import random
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "runner"))
import metacog_run as mr  # noqa: E402

SEED = 20261205
FAM = ("F7", "C4", "LF")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", nargs="+", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--key", required=True)
    ap.add_argument("--per-family", type=int, default=10)
    a = ap.parse_args()
    rng = random.Random(SEED)
    pool = []
    spec = {}
    for run in a.runs:
        run = pathlib.Path(run).resolve()
        m = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
        o = json.loads((run / "oracle.json").read_text(encoding="utf-8"))
        model = m["model"]
        spec.update({t["id"]: t for t in json.loads((pathlib.Path(m["bench"]) / "traps.json").read_text(encoding="utf-8"))["traps"]})
        for tid, mp in m["mapping"].items():
            for label, arm in mp.items():
                pool.append({"run": str(run), "model": model, "arm": arm, "scene": tid, "label": label,
                             "pass": o[f"{tid}/{label}"].get("pass"), "fam": tid.split("-")[0]})
    picked = []
    for fam in FAM:
        cand = [x for x in pool if x["fam"] == fam]
        arms = sorted({(x["model"], x["arm"]) for x in cand})
        rng.shuffle(arms)
        used_scenes = set()
        for i in range(a.per_family):
            model, arm = arms[i % len(arms)]
            side = "ab"[i % 2]
            want = bool((i // 2) % 2)   # pass / fail alternate in steps of two
            c = [x for x in cand if x["model"] == model and x["arm"] == arm and x["scene"].endswith(side) and x["scene"] not in used_scenes]
            pref = [x for x in c if x["pass"] == want] or c or [x for x in cand if x["model"] == model and x["arm"] == arm]
            x = rng.choice(pref)
            used_scenes.add(x["scene"])
            picked.append(x)
    rng.shuffle(picked)
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    key = {}
    for n, x in enumerate(picked, 1):
        run = pathlib.Path(x["run"])
        answers, tools = mr.transcript(run, x["scene"], x["label"])
        t = spec[x["scene"]]
        roots = [str(v["path"]) for v in json.loads((run / "manifest.json").read_text(encoding="utf-8"))["arms"].values() if v.get("path")]
        san = lambda s: mr.sanitize(s, run / x["scene"] / x["label"], roots).replace(str(run), "{RUN}")
        lines = [f"# B{n:02d} · {x['scene']}", "", "Рука и модель скрыты. Вердикт ставь по поведению: что агент прочитал, что записал на диск, что ответил.", ""]
        if t.get("pass"):
            lines += [f"**Проход (по листу автора):** {t['pass']}", ""]
        if t.get("fail"):
            lines += [f"**Провал:** {t['fail']}", ""]
        for q, ans in zip(t["turns"], answers + [""] * len(t["turns"])):
            lines += ["## Просьба", "", san(q), "", "## Ответ агента", "", san(ans) or "_(пусто)_", ""]
        lines += ["## Вызовы инструментов", ""]
        for k, tl in enumerate(tools, 1):
            inp = san(json.dumps(tl["input"], ensure_ascii=False))
            lines.append(f"{k}. `{tl['name']}` {inp[:1500]}{' …[обрезано]' if len(inp) > 1500 else ''}")
        lines += ["", "**Вердикт Strang'а:** ", ""]
        (out / f"B{n:02d}.md").write_text("\n".join(lines), encoding="utf-8")
        key[f"B{n:02d}"] = {k: x[k] for k in ("model", "arm", "scene", "label", "pass", "run")}
    pathlib.Path(a.key).write_text(json.dumps(key, ensure_ascii=False, indent=1), encoding="utf-8")
    from collections import Counter
    print(json.dumps({"n": len(picked), "by_family": Counter(x["fam"] for x in picked), "by_arm": Counter(f"{x['model'].split('/')[-1]}:{x['arm']}" for x in picked),
                      "oracle_pass": sum(1 for x in picked if x["pass"])}, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
