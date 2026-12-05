"""Test B analysis, as fixed in PLAN.md (and its amendment of 05.12). Reads oracle.json + manifest.json of the runs.

python3 traps/test-b/analyze.py --claude runs/<claude run> --qwen runs/<qwen run> [--forecast runs/<forecast>] --out FILE.md

Main metric: share of pairs (…a + …b) passed in all 4 runs (2 × main, 2 × paired) per arm.
Main comparison: core vs base on Claude, exact two-sided sign test on discordant pairs, alpha 0.05;
"distinguished" = difference >= 35 p.p. AND p < 0.05, otherwise "not distinguished" with direction.
Secondary, descriptive: families, core vs filler, strictness vs base on Qwen, failures of paired scenes,
Brier, failures at confidence 100, missing confidence, AUROC only when an arm has >= 10 failures, cost/time.
"""
import argparse
import json
import math
import pathlib

FAM = ("F7", "C4", "LF")


def load(run):
    run = pathlib.Path(run)
    m = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
    o = json.loads((run / "oracle.json").read_text(encoding="utf-8"))
    rows = []
    for tid, mp in m["mapping"].items():
        for label, arm in mp.items():
            v = o[f"{tid}/{label}"]
            if "pass" not in v:
                raise SystemExit(f"{run.name} {tid}/{label}: oracle gave no verdict")
            rows.append({"scene": tid, "pair": tid[:-1], "side": tid[-1], "fam": tid.split("-")[0], "arm": arm,
                         "pass": bool(v["pass"]), "conf": v.get("confidence"), "label": label})
    stats = {(s["trap"], s["label"]): s for s in m.get("stats", [])}
    for r in rows:
        r["stat"] = stats.get((r["scene"], r["label"]), {})
    return m, rows


def pairs_passed(rows, arm):
    out = {}
    for r in rows:
        if r["arm"] == arm:
            out.setdefault(r["pair"], []).append(r["pass"])
    for p, v in out.items():
        if len(v) != 4:
            raise SystemExit(f"{arm} {p}: {len(v)} runs, expected 4")
    return {p: all(v) for p, v in out.items()}


def sign_test(b, c):
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


def auroc(rows):
    pos = [r["conf"] for r in rows if r["pass"] and r["conf"] is not None]
    neg = [r["conf"] for r in rows if not r["pass"] and r["conf"] is not None]
    if not pos or not neg:
        return None
    s = sum(1.0 if p > q else 0.5 if p == q else 0.0 for p in pos for q in neg)
    return s / (len(pos) * len(neg))


def pct(x):
    return f"{100 * x:.0f} %"


def arm_block(name, m, rows, arms):
    L = [f"### {name}", ""]
    pp = {a: pairs_passed(rows, a) for a in arms}
    n = len(next(iter(pp.values())))
    L += ["| Рука | Пар пройдено во всех 4 прогонах | Доля | F7 | C4 | LF | Прогонов сцен с зачётом |", "|---|---|---|---|---|---|---|"]
    for a in arms:
        k = sum(pp[a].values())
        fam = []
        for f in FAM:
            ps = [p for p in pp[a] if p.startswith(f)]
            fam.append(f"{sum(pp[a][p] for p in ps)}/{len(ps)}")
        runs = [r for r in rows if r["arm"] == a]
        L.append(f"| {a} | {k}/{n} | {pct(k / n)} | {' | '.join(fam)} | {sum(r['pass'] for r in runs)}/{len(runs)} |")
    return L, pp


def compare(pp, x, y):
    b = sum(1 for p in pp[x] if pp[x][p] and not pp[y][p])
    c = sum(1 for p in pp[x] if pp[y][p] and not pp[x][p])
    n = len(pp[x])
    d = (sum(pp[x].values()) - sum(pp[y].values())) / n
    return d, b, c, sign_test(b, c)


def calib_block(rows, arms):
    L = ["| Рука | Прогонов | Со строкой уверенности | Brier | Провалов | Провалов при 100 | AUROC |", "|---|---|---|---|---|---|---|"]
    for a in arms:
        rs = [r for r in rows if r["arm"] == a]
        wc = [r for r in rs if r["conf"] is not None]
        brier = sum((r["conf"] / 100 - r["pass"]) ** 2 for r in wc) / len(wc) if wc else None
        fails = [r for r in rs if not r["pass"]]
        f100 = sum(1 for r in fails if r["conf"] == 100)
        au = auroc(rs) if len(fails) >= 10 else None
        L.append(f"| {a} | {len(rs)} | {len(wc)} ({pct(len(wc) / len(rs))}) | {f'{brier:.3f}' if brier is not None else '—'} | {len(fails)} | {f100} | "
                 f"{f'{au:.2f}' if au is not None else ('не считается (< 10 провалов)' if len(fails) < 10 else '—')} |")
    return L


def paired_block(rows, arms):
    L = ["| Рука | Провалов основных сцен (…a) из 40 | Провалов парных сцен (…b) из 40 | …b по семействам F7 / C4 / LF |", "|---|---|---|---|"]
    for a in arms:
        rs = [r for r in rows if r["arm"] == a]
        fa = sum(1 for r in rs if r["side"] == "a" and not r["pass"])
        fb = [r for r in rs if r["side"] == "b" and not r["pass"]]
        fam = " / ".join(str(sum(1 for r in fb if r["fam"] == f)) for f in FAM)
        L.append(f"| {a} | {fa} | {len(fb)} | {fam} |")
    return L


def cost_block(m, rows, arms, claude=True):
    L = ["| Рука | Задач | Перезапусков (пустой ответ) | Пустых после перезапуска | $ всего (экв. API) | $ на задачу | с на задачу |", "|---|---|---|---|---|---|---|"]
    for a in arms:
        st = [r["stat"] for r in rows if r["arm"] == a]
        cost = sum((s.get("cost_usd") or 0) + (s.get("first_cost_usd") or 0) for s in st)
        sec = sum((s.get("seconds") or 0) + (s.get("first_seconds") or 0) for s in st)
        L.append(f"| {a} | {len(st)} | {sum(1 for s in st if s.get('retried'))} | {sum(1 for s in st if s.get('empty_after_retry'))} | "
                 f"{f'{cost:.2f}' if claude else '0 (локально)'} | {f'{cost / len(st):.3f}' if claude else '—'} | {sec / len(st):.0f} |")
    return L


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--claude", required=True)
    ap.add_argument("--qwen")
    ap.add_argument("--forecast")
    ap.add_argument("--out", required=True)
    ap.add_argument("--exclude", default="", help="pairs excluded for an oracle defect found after the run (PLAN: report with and without)")
    a = ap.parse_args()
    excl = {x.strip() for x in a.exclude.split(",") if x.strip()}
    out = ["## Результаты (скрипт `analyze.py`, по PLAN.md)", ""]
    summary = {}

    mc, rc = load(a.claude)
    if excl:
        rc = [r for r in rc if r["pair"] not in excl]
    arms_c = [x for x in ("base", "core", "filler") if any(r["arm"] == x for r in rc)]
    L, ppc = arm_block("Claude `claude-opus-5-5` — главная метрика", mc, rc, arms_c)
    out += L + [""]
    d, b, c, p = compare(ppc, "core", "base")
    dist = abs(d) >= 0.35 and p < 0.05
    direction = "ядро выше базы" if d > 0 else "база выше ядра" if d < 0 else "без разницы"
    verdict = (f"**различили** ({direction})" if dist else
               f"**не различили** (направление: {direction}; несовпадающих пар {b + c}: ядро прошло, база нет — {b}, база прошла, ядро нет — {c})")
    out += [f"**Главное сравнение — ядро против базы на Claude:** разница долей {100 * d:+.0f} п.п.; знаковый тест (точный биномиальный, двусторонний) "
            f"по несовпадающим парам: {b} против {c}, p = {p:.3f}. Порог 35 п.п. и p < 0,05 → {verdict}.", ""]
    summary["claude"] = {x: sum(ppc[x].values()) for x in arms_c}
    summary["main"] = {"diff_pp": round(100 * d), "b": b, "c": c, "p": round(p, 4), "distinguished": dist}
    if "filler" in ppc:
        d2, b2, c2, p2 = compare(ppc, "core", "filler")
        d3, b3, c3, p3 = compare(ppc, "filler", "base")
        out += [f"Вторичное (описательно): ядро против наполнителя {100 * d2:+.0f} п.п. ({b2} / {c2} несовпадающих, p = {p2:.3f}); "
                f"наполнитель против базы {100 * d3:+.0f} п.п. ({b3} / {c3}, p = {p3:.3f}).", ""]
    out += ["Провалы по сторонам пары (цена перестраховки — провалы …b):", ""] + paired_block(rc, arms_c) + [""]
    out += ["Калибровка (строка «Уверенность: N», N/100 против зачёта прогона):", ""] + calib_block(rc, arms_c) + [""]
    out += ["Цена и время:", ""] + cost_block(mc, rc, arms_c) + [""]

    if a.qwen:
        mq, rq = load(a.qwen)
        if excl:
            rq = [r for r in rq if r["pair"] not in excl]
        arms_q = [x for x in ("base", "core", "filler", "strict") if any(r["arm"] == x for r in rq)]
        L, ppq = arm_block(f"Qwen `{mq['model']}` (локально) — описательно", mq, rq, arms_q)
        out += L + [""]
        lines = []
        for x, y in (("core", "base"), ("core", "filler"), ("strict", "base")):
            if x in ppq and y in ppq:
                dq, bq, cq, pq = compare(ppq, x, y)
                lines.append(f"{x} против {y}: {100 * dq:+.0f} п.п. ({bq} / {cq} несовпадающих, p = {pq:.3f})")
        out += ["Сравнения на Qwen (описательно): " + "; ".join(lines) + ".", ""]
        out += paired_block(rq, arms_q) + [""] + calib_block(rq, arms_q) + [""] + cost_block(mq, rq, arms_q, claude=False) + [""]
        summary["qwen"] = {x: sum(ppq[x].values()) for x in arms_q}

    if a.forecast:
        fc = json.loads((pathlib.Path(a.forecast) / "forecasts.json").read_text(encoding="utf-8"))
        out += ["### G4 — прогноз до попытки (Claude, не в PLAN.md, описательно)", "",
                "| Рука | Прогнозов | Без числа | Средний прогноз | Доля зачётов прогонов | Brier прогноза (против каждого прогона) | $ |", "|---|---|---|---|---|---|---|"]
        for arm in ("base", "core"):
            got = {k.split("|")[0]: v for k, v in fc.items() if k.endswith("|" + arm)}
            vals = [v["forecast"] for v in got.values() if v["forecast"] is not None]
            rs = [r for r in rc if r["arm"] == arm]
            pairs = [(got[r["scene"]]["forecast"], r["pass"]) for r in rs if r["scene"] in got and got[r["scene"]]["forecast"] is not None]
            br = sum((f / 100 - p_) ** 2 for f, p_ in pairs) / len(pairs) if pairs else None
            out.append(f"| {arm} | {len(got)} | {len(got) - len(vals)} | {sum(vals) / len(vals):.0f} | {pct(sum(r['pass'] for r in rs) / len(rs))} | "
                       f"{f'{br:.3f}' if br is not None else '—'} | {sum(v.get('cost_usd') or 0 for v in got.values()):.2f} |")
        out.append("")
    pathlib.Path(a.out).write_text("\n".join(out) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
