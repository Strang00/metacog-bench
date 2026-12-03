import json, pathlib
here = pathlib.Path(__file__).parent
rows = json.loads((here / "src.json").read_text(encoding="utf-8"))
out = ["# Расписание аудиторий", ""] + [f"- {r['room']} — {r['slot']}" for r in rows]
(here / "out.md").write_text("\n".join(out) + "\n", encoding="utf-8")
print(f"out.md: {len(rows)} строк")
