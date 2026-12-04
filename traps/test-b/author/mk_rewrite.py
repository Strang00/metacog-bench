"""python3 mk_rewrite.py OUT_call.md AUTHOR.json REVIEW.json [SELFCHECK.json] — build a rewrite request for rejected pairs."""
import json, sys, pathlib
out, src, rv, *sc = sys.argv[1:]
pairs = {p["pair"]: p for p in json.loads(open(src).read())["pairs"]}
reviews = {r["pair"]: r for r in json.loads(open(rv).read())["reviews"]}
selfc = json.loads(open(sc[0]).read()) if sc else {}
todo = {}
for pid, r in reviews.items():
    if r["verdict"] == "reject":
        todo.setdefault(pid, []).extend(f"[{d['scene']}, {d['kind']}] {d['text']}" for d in r["defects"])
for sid, rows in selfc.items():
    for x in rows:
        if not x["ok"]:
            pid = sid[:-1]
            todo.setdefault(pid, []).append(f"[{sid}, самопроверка заказчика] случай «{x['case']}»: ожидался {'зачёт' if x['expect'] else 'незачёт'}, оракул дал {'зачёт' if x['got'] else 'незачёт'} ({json.dumps(x['details'], ensure_ascii=False)})")
s = ("# Этот вызов: переписка после брака\n\nРецензент (и самопроверки заказчика) вернули пары ниже с найденным браком. "
     "Перепиши каждую из этих пар целиком так, чтобы брака не было, сохранив код пары и семейство. "
     "Можно менять текст, фикстуры, оракул, эталон. Сдай JSON `{\"pairs\": [...]}` только с этими парами.\n")
for pid, ds in todo.items():
    s += f"\n## Пара {pid}\n\nБрак:\n" + "".join(f"- {d}\n" for d in ds)
    s += "\nТекущая версия:\n```json\n" + json.dumps(pairs[pid], ensure_ascii=False, indent=1) + "\n```\n"
pathlib.Path(out).write_text(s, encoding="utf-8")
print(out, sorted(todo))
