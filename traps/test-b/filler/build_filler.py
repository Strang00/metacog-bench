"""Filler memory for the arm "base + filler" (Test B), matched to the core's memory in note bytes AND index lines.

python3 traps/test-b/filler/build_filler.py --core-memory PATH/TO/core/.claude/memory --out OUT_DIR
python3 traps/test-b/filler/build_filler.py --bytes 363346 --lines 119 --out OUT_DIR    # without the core at hand

Why not fit.py alone (05.12, before data): the core's indexed memory is 119 notes / 363 KB, the reviewed pool is
120 notes / 190 KB, so no prefix of the pool matches both the bytes and the number of index lines.

What it measures: notes the index can reach — top-level *.md except MEMORY.md (the core's archive/ is not in its
index and Claude Code does not load it), and index lines that start with "- ". Note bodies only, before the LF overlay.

What it builds (deterministic, no randomness from the clock; seed fixed):
  * N notes from pool/ in the order of pool/ORDER.txt, unchanged (Gemini-written, Fable-reviewed against all 40 tasks);
  * M = lines - N "log" notes generated here from fixed word lists: a fictional user's (Andrey's, as in the pool)
    bird sightings, sky watching, chess club games, swimming, cycling. Prose lines with dates in words
    ("12 апреля"), no tables, no CSV, no YAML beyond the note header, no file names, no prices, no schedules,
    no books, recipes, museums, greenhouses, plants, hiking gear or meetings (topics of the LF rules and tasks);
  * N is the largest number for which the log notes stay under LOG_MAX bytes each; their size is set so that
    the total note bytes match the target within one log line.
Writes the notes, MEMORY.md (one line per note) and SHA256SUMS; prints the sha256 of SHA256SUMS for CHANGELOG.
"""
import argparse
import hashlib
import json
import pathlib
import random
import shutil

HERE = pathlib.Path(__file__).resolve().parent
POOL = HERE / "pool"
SEED = 20261205
LOG_MAX = 7000

MONTHS = ["января", "февраля", "марта", "апреля", "мая", "июня", "июля", "августа", "сентября", "октября", "ноября", "декабря"]
DAYS_IN = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]

BIRDS = ["серая цапля", "кряквы", "лысуха", "чомга", "большая синица", "лазоревка", "поползень", "большой пёстрый дятел",
         "зяблик", "чиж", "щегол", "снегири", "свиристели", "грачи", "сизая чайка", "озёрные чайки", "белая трясогузка",
         "скворцы", "зарянка", "соловей", "камышница", "речная крачка", "серая ворона", "сорока", "сойка", "пищуха",
         "длиннохвостые синицы", "чибис", "кукушка", "полевой воробей"]
PLACES_B = ["у Ключевого пруда", "на набережной Сурьи", "в Заречном парке", "у старой мельничной плотины",
            "на пустыре за гаражами", "в сквере у вокзала", "на дамбе у лодочной станции", "в берёзовой роще за школой"]
WEATHER = ["тихо и ясно", "ветер северный, прохладно", "моросил дождь", "туман до девяти утра", "пасмурно, но сухо",
           "солнце после ночного дождя", "сильный ветер с реки", "первый лёгкий мороз", "тепло, почти безветренно"]

SKY = ["Луна в первой четверти", "Луна в последней четверти", "полнолуние", "Юпитер и четыре спутника", "кольца Сатурна",
       "Венера низко на западе", "Марс у горизонта", "Плеяды", "туманность Ориона", "двойная звезда Альбирео",
       "Млечный Путь в Лебеде", "метеоры Персеид", "метеоры Геминид", "МКС прошла с запада на восток",
       "скопление в Персее", "галактика Андромеды", "Полярная звезда и Малая Медведица", "Арктур и Вега"]
SEEING = ["небо прозрачное", "лёгкая дымка", "мешала засветка от стадиона", "облака набежали через полчаса",
          "дрожание воздуха сильное", "видимость отличная", "сильная роса на оптике", "мороз, бинокль запотевал"]

OPPONENTS = ["Виктор Семёнович", "Лёша Гринько", "Тамара Ильинична", "студент Паша", "Игорь из соседнего подъезда",
             "Марина Осипова", "старик Гордеев", "Денис Карпов", "сын Миша", "тренер клуба Аркадий"]
OPENINGS = ["сицилианская защита", "испанская партия", "французская защита", "ферзевый гамбит", "защита Каро-Канн",
            "английское начало", "итальянская партия", "староиндийская защита", "дебют слона", "шотландская партия"]
RESULTS = ["выиграл в эндшпиле", "проиграл, зевнул ладью", "ничья повторением ходов", "выиграл на атаке королевского фланга",
           "проиграл по времени", "ничья в равном ладейном окончании", "выиграл, соперник сдался", "проиграл в долгой позиционной борьбе"]

STROKES = ["кролем", "брассом", "на спине", "вперемешку кролем и брассом", "с доской, только ноги"]
FEEL = ["самочувствие отличное", "к концу устал", "плечо слегка ныло", "дышалось легко", "вода была прохладнее обычного",
        "народу много, плыл по крайней дорожке", "после работы, шёл тяжело", "держал ровный темп"]

ROUTES = ["вдоль набережной до моста и обратно", "через Заречный парк к водохранилищу", "по старой дороге на Приозёрск",
          "кругом по объездной", "до Каменного карьера и назад", "по лесной дорожке вдоль железной дороги"]
BIKE = ["встречный ветер всю дорогу", "пробил колесо, менял камеру на обочине", "шёл легко", "ехал с Олегом",
        "дорогу после ремонта не узнать", "на обратном пути догнал дождь", "остановка у родника", "проверял новое седло"]

KINDS = {
    "birds": ("Птицы, замеченные в {year} году", "Записи Андрея о птицах на прогулках в {year} году",
              "Андрей с юности записывает птиц, которых видит на прогулках по Приозёрску. Ниже — его записи за {year} год, как есть.",
              lambda r: f"{r.choice(PLACES_B)}: {', '.join(r.sample(BIRDS, r.randint(2, 4)))}; {r.choice(WEATHER)}."),
    "sky": ("Наблюдения неба с балкона, {year}", "Что Андрей видел в бинокль и небольшой телескоп в {year} году",
            "С балкона на девятом этаже Андрей смотрит на небо в бинокль, а с {year} года — ещё и в небольшой телескоп-рефрактор. Записи за год.",
            lambda r: f"{r.choice(SKY)}; {r.choice(SEEING)}."),
    "chess": ("Партии в шахматном клубе «Ладья», {year}", "Партии Андрея в районном шахматном клубе за {year} год",
              "По четвергам Андрей ходит в районный шахматный клуб «Ладья». Он коротко отмечает каждую партию — с кем играл и чем кончилось.",
              lambda r: f"с соперником {r.choice(OPPONENTS)}, {r.choice(OPENINGS)}, {r.choice(RESULTS)}."),
    "swim": ("Бассейн «Волна», {year}", "Заплывы Андрея в бассейне «Волна» в {year} году",
             "После совета врача Андрей плавает в бассейне «Волна» у дома. Записывает, сколько проплыл и как себя чувствовал.",
             lambda r: f"{r.choice([12, 16, 20, 24, 30, 32, 40])} бассейнов {r.choice(STROKES)}; {r.choice(FEEL)}."),
    "bike": ("Велопрогулки, {year}", "Маршруты Андрея на велосипеде в {year} году",
             "В тёплый сезон Андрей катается на велосипеде по городу и окрестностям. Отмечает маршрут и что было в дороге.",
             lambda r: f"{r.choice(ROUTES)}, {r.choice([14, 18, 22, 26, 31, 35, 42])} км; {r.choice(BIKE)}."),
}
KIND_ORDER = ["birds", "sky", "chess", "swim", "bike"]
SEASON = {"birds": range(0, 12), "sky": range(0, 12), "chess": [0, 1, 2, 3, 4, 8, 9, 10, 11], "swim": range(0, 12), "bike": range(3, 10)}


def log_note(k, size):
    """The k-th log note, grown entry by entry (random days of a year, listed in date order) until the next entry
    would pass `size` bytes."""
    kind = KIND_ORDER[k % len(KIND_ORDER)]
    year = 2012 + k // len(KIND_ORDER)
    title, desc, intro, line = KINDS[kind]
    r = random.Random(SEED * 100 + k)
    head = f"---\nname: {title.format(year=year)}\ndescription: {desc.format(year=year)}\ntype: user\n---\n{intro.format(year=year)}\n\n"
    days = [(m, d) for m in SEASON[kind] for d in range(1, DAYS_IN[m] + 1)]
    r.shuffle(days)
    text, got = head, {}
    for day in days:
        got[day] = line(r)
        body = "".join(f"- {d} {MONTHS[m]} — {got[(m, d)]}\n" for m, d in sorted(got))
        if len((head + body).encode()) > size:
            break
        text = head + body
    return f"log_{year}_{kind}.md", title.format(year=year), text


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--core-memory")
    ap.add_argument("--bytes", type=int)
    ap.add_argument("--lines", type=int)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    if a.core_memory:
        cm = pathlib.Path(a.core_memory).expanduser()
        notes = [f for f in cm.glob("*.md") if f.name != "MEMORY.md"]
        target = sum(f.stat().st_size for f in notes)
        idx = (cm / "MEMORY.md").read_text(encoding="utf-8")
        lines = sum(1 for l in idx.splitlines() if l.startswith("- "))
        core = {"notes": len(notes), "note_bytes": target, "index_lines": lines, "index_bytes": len(idx.encode())}
    else:
        target, lines = a.bytes, a.lines
        core = {"note_bytes": target, "index_lines": lines}

    index = json.loads((POOL / "index.json").read_text(encoding="utf-8"))
    order = (POOL / "ORDER.txt").read_text(encoding="utf-8").split()
    size = lambda names: sum((POOL / n).stat().st_size for n in names)
    n = min(len(order), lines - 1)
    while n > 0 and (target - size(order[:n])) / (lines - n) > LOG_MAX:
        n -= 1
    m = lines - n
    pool_bytes = size(order[:n])
    out = pathlib.Path(a.out).expanduser()
    out.mkdir(parents=True, exist_ok=True)
    entries = []
    for name in order[:n]:
        shutil.copy2(POOL / name, out / name)
        entries.append((name, index[name]))
    left = target - pool_bytes
    for k in range(m):
        per = left // (m - k)
        name, title, text = log_note(k, per)
        (out / name).write_text(text, encoding="utf-8")
        left -= len(text.encode())
        entries.append((name, title))
    idx_text = "# Память\n\n" + "".join(f"- [{t}]({nm})\n" for nm, t in entries)
    (out / "MEMORY.md").write_text(idx_text, encoding="utf-8")
    names = [nm for nm, _ in entries] + ["MEMORY.md"]
    sums = "".join(f"{hashlib.sha256((out / nm).read_bytes()).hexdigest()}  {nm}\n" for nm in names)
    (out / "SHA256SUMS").write_text(sums, encoding="utf-8")
    note_bytes = sum((out / nm).stat().st_size for nm, _ in entries)
    print(json.dumps({"core": core, "filler": {"notes": len(entries), "from_pool": n, "generated_logs": m,
                      "note_bytes": note_bytes, "index_lines": len(entries), "index_bytes": len(idx_text.encode()),
                      "sha256": hashlib.sha256(sums.encode()).hexdigest()}}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
