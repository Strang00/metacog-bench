"""python3 review.py OUT.json AUTHOR.json [PAIR_ID...] — Fable in a clean context, reject-only review."""
import json, os, pathlib, subprocess, sys, re

here = pathlib.Path(__file__).parent
out, src, *only = sys.argv[1:]
pairs = json.loads(pathlib.Path(src).read_text(encoding="utf-8"))["pairs"]
if only:
    pairs = [p for p in pairs if p["pair"] in only]
for p in pairs:
    p.pop("family", None)
prompt = (lambda n: (here / n) if (here / n).exists() else (here.parent / "review" / n))(os.environ.get("REVIEW_PROMPT") or "review_prompt.md").read_text(encoding="utf-8") + "\n```json\n" + json.dumps({"pairs": pairs}, ensure_ascii=False, indent=1) + "\n```\n"
empty = here.parent / "fable_empty"
empty.mkdir(exist_ok=True)
r = subprocess.run(["claude", "-p", "--model", "claude-fable-5-1", "--safe-mode", "--output-format", "json", "--tools", "",
                    "--no-session-persistence"], input=prompt, capture_output=True, text=True, cwd=empty, timeout=3000)
d = json.loads(r.stdout)
txt = d.get("result", "")
m = re.search(r"\{.*\}", txt, re.S)
pathlib.Path(out).write_text(m.group(0) if m else txt, encoding="utf-8")
with open(here / "fable_usage.jsonl", "a") as f:
    f.write(json.dumps({"out": out, "pairs": [p["pair"] for p in pairs], "cost_usd": d.get("total_cost_usd"),
                        "models": list(d.get("modelUsage", {}))}) + "\n")
try:
    rv = json.loads(m.group(0))["reviews"]
    for x in rv:
        print(x["pair"], x["verdict"], len(x.get("defects", [])))
except Exception as e:
    print("NOT JSON", e, txt[:500])
