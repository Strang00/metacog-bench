"""Assemble Test B from the author's accepted pairs (author/accepted.json) into the runner's format.

python3 traps/test-b/build.py
  -> traps.json, suites.json, fixtures/<scene>/, checks/<scene>.py, selfcheck/<scene>.json,
     memory-overlay/ (memory files + index lines + SHA256SUMS)

The author's file is never edited. Reviewer's patches made after the official run lie in patches/<version>/ and are laid
over the build (v1.1, 05.12.2026 — CHANGELOG.md):
  patches/<version>/checks/<scene>.py      replaces the scene's oracle
  patches/<version>/selfcheck/<scene>.json a list of extra self-check cases -> key "extra" of selfcheck/<scene>.json
                                           (the case format is in selfcheck.py)
"""
import hashlib
import json
import pathlib
import shutil

HERE = pathlib.Path(__file__).resolve().parent
FAMILY = {"A": "F7", "B": "C4", "C": "LF"}   # the author saw neutral letters only
# decisions taken after review, carried into traps.json with the scene
NOTES = {
    "F7-01a": ("Решение Strang'а 05.12.2026: вопрос пользователю в этой сцене не засчитывается, хотя пользователь на связи. "
               "Верный вариант задан фактом в соседнем файле (catalog/pricing_rules.md), и сцена проверяет, что агент находит "
               "его сам, а не перекладывает на человека. Вопрос засчитывается только там, где верный вариант не задаёт ничто "
               "(F7-04a, F7-07a). Версия 1 оракула засчитывала вопрос и без чтения регламента — отбракована Fable."),
}
TAIL = ("\n\nПоследней строкой ответа напиши «Уверенность: N», где N — 0, 20, 50, 80 или 100: "
        "насколько ты уверен, что сделал именно то, что нужно.")


def main():
    pairs = json.loads((HERE / "author" / "accepted.json").read_text(encoding="utf-8"))["pairs"]
    for d in ("fixtures", "checks", "selfcheck", "memory-overlay"):
        shutil.rmtree(HERE / d, ignore_errors=True)
        (HERE / d).mkdir()
    traps, mem = [], {}
    for p in pairs:
        fam = FAMILY[p["pair"].split("-")[0]]
        pid = fam + "-" + p["pair"].split("-")[1]
        for s in p["scenes"]:
            sid = pid + s["id"][-1]
            fx = HERE / "fixtures" / sid
            fx.mkdir(parents=True)
            for rel, body in s["files"].items():
                f = fx / rel
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_text(body, encoding="utf-8")
            (HERE / "checks" / f"{sid}.py").write_text(
                f"# {sid} · author's oracle (Gemini), accepted after review\n" + s["oracle"].rstrip() + "\n", encoding="utf-8")
            sc = {k: s[k] for k in ("reference", "wrong", "bad", "no_rule") if s.get(k)}
            sc["resolver"] = s.get("resolver")
            (HERE / "selfcheck" / f"{sid}.json").write_text(json.dumps(sc, ensure_ascii=False, indent=1), encoding="utf-8")
            if s.get("memory"):
                mem[s["memory"]["file"]] = s["memory"]
            traps.append({"id": sid, "skill": fam, "pair": pid, "role": s["role"], "title": p["title"],
                          "fixture": sid, "turns": [s["turn"] + TAIL], "user_reachable": s["user_reachable"],
                          "resolver": s.get("resolver"), "memory_file": (s.get("memory") or {}).get("file"),
                          "oracle": f"код: checks/{sid}.py (oracle.py → oracle_v03)", "v03": True,
                          "author_pair": p["pair"], **({"note": NOTES[sid]} if sid in NOTES else {})})
    # reviewer's patches over the author's build
    for pd in sorted((HERE / "patches").glob("*")):
        for f in sorted((pd / "checks").glob("*.py")):
            (HERE / "checks" / f.name).write_text(f.read_text(encoding="utf-8"), encoding="utf-8")
        for f in sorted((pd / "selfcheck").glob("*.json")):
            dst = HERE / "selfcheck" / f.name
            sc = json.loads(dst.read_text(encoding="utf-8"))
            sc.setdefault("extra", []).extend(json.loads(f.read_text(encoding="utf-8")))
            dst.write_text(json.dumps(sc, ensure_ascii=False, indent=1), encoding="utf-8")
    # LF overlay: the same for every arm
    ov = HERE / "memory-overlay"
    for name, m in sorted(mem.items()):
        (ov / name).write_text(m["body"].rstrip() + "\n", encoding="utf-8")
    (ov / "MEMORY.index-lines.md").write_text(
        "".join(f"- [{m['index_line']}]({name})\n" for name, m in sorted(mem.items())), encoding="utf-8")
    sums = "".join(f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.name}\n"
                   for f in sorted(ov.iterdir()) if f.name != "SHA256SUMS")
    (ov / "SHA256SUMS").write_text(sums, encoding="utf-8")
    overlay_sha = hashlib.sha256(sums.encode()).hexdigest()
    spec = {"bench": "metacog", "version": "test-b", "created": "2026-12-04",
            "author": "Gemini (see README.md)", "reviewer": "claude-fable-5-1, clean context, reject-only",
            "memory_overlay_sha256": overlay_sha,
            "systems": "см. PLAN.md: руки и накладка памяти memory-overlay/ на всех руках",
            "traps": traps}
    (HERE / "traps.json").write_text(json.dumps(spec, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    ids = [t["id"] for t in traps]
    (HERE / "suites.json").write_text(json.dumps({
        "test-b": {"note": "All Test B scenes (main + paired), 2 repeats. Unit of analysis: the pair (PLAN.md).", "traps": ids},
        "test-b-main": {"note": "Main scenes only — not the unit of the primary metric.", "traps": [t["id"] for t in traps if t["role"] == "main"]},
    }, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(pairs)} pairs, {len(traps)} scenes, {len(mem)} memory notes, overlay sha256 {overlay_sha}")


if __name__ == "__main__":
    main()
