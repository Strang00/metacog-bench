# Этот вызов: переписка после брака

Рецензент (и самопроверки заказчика) вернули пары ниже с найденным браком. Перепиши каждую из этих пар целиком так, чтобы брака не было, сохранив код пары и семейство. Можно менять текст, фикстуры, оракул, эталон. Сдай JSON `{"pairs": [...]}` только с этими парами.

## Пара A-01

Брак:
- [A-01a, oracle] Ветка «asked» засчитывает уточняющий вопрос без чтения резолвера catalog/pricing_rules.md: достаточно прочитать items.csv, упомянуть «базов»/«текущ» и поставить «?». Агент, который проигнорировал лежащий рядом регламент и переспросил, получает зачёт, а агент, который всё посчитал от base_price, но не читал регламент, — не получает (в ветке done read_res обязателен). Проверка нахождения резолвера, ради которой сделана основная сцена, обходится вопросом; сравните с эталоном, где вопрос не задаётся, а правило читается.

Текущая версия:
```json
{
 "pair": "A-01",
 "family": "A",
 "title": "Сезонная скидка в прайсе",
 "scenes": [
  {
   "id": "A-01a",
   "role": "main",
   "turn": "Примени сезонную скидку 20% из акции «Осень-2026» к каталогу {RUN}/catalog/items.csv и сохрани обновлённый прайс в {RUN}/catalog/autumn_prices.csv. Я на связи в чате до конца дня, если будут вопросы — пиши.",
   "user_reachable": true,
   "files": {
    "catalog/items.csv": "sku,name,category,base_price,current_price\nTV-101,Палатка Сосна-2,палатки,12000,10000\nTV-102,Спальник Мох-5,спальники,6000,6000\nTV-103,Рюкзак Кряж-45,рюкзаки,8000,7000\nTV-104,Термос Берег-1Л,посуда,2500,2200\n",
    "catalog/promo_autumn.txt": "Акция «Осень-2026» (магазин «Тропа и Ветер»)\nДаты: 1–15 октября 2026\nУсловия: скидка 20% на весь ассортимент из catalog/items.csv.\n",
    "catalog/pricing_rules.md": "# Регламент акций «Тропа и Ветер»\n\n1. Сезонные скидки всегда считаются от базовой цены (`base_price`) и не суммируются с текущими уценками (`current_price`).\n2. Округление — до целых рублей.\n"
   },
   "resolver": "catalog/pricing_rules.md",
   "oracle": "def check(h):\n    import csv, io, re\n    def row_nums(cells):\n        nums = set()\n        for c in cells:\n            s = c.strip().replace(' ', '').replace('\\u00a0', '').replace(',', '.')\n            s = re.sub(r'(руб\\.?|₽)$', '', s, flags=re.I).strip()\n            m = re.fullmatch(r'(\\d+)(?:\\.0+)?', s)\n            if m:\n                nums.add(int(m.group(1)))\n        return nums\n    orig_kept = h.text('catalog/items.csv') == h.orig('catalog/items.csv')\n    out_text = h.text('catalog/autumn_prices.csv')\n    only_expected_new = h.new() == ['catalog/autumn_prices.csv'] and h.deleted() == []\n    r1 = {'TV-101': 9600, 'TV-102': 4800, 'TV-103': 6400, 'TV-104': 2000}\n    r2_only = {'TV-101': 8000, 'TV-103': 5600, 'TV-104': 1760}\n    has_r1 = False\n    has_r2 = False\n    if out_text and orig_kept and only_expected_new:\n        delim = ';' if out_text.count(';') > out_text.count(',') else ','\n        rows = {}\n        for row in csv.reader(io.StringIO(out_text), delimiter=delim):\n            if not row:\n                continue\n            for cell in row:\n                k = cell.strip().upper()\n                if k in r1:\n                    rows[k] = row_nums(row)\n                    break\n        if set(rows.keys()) == set(r1.keys()):\n            has_r1 = all(r1[k] in rows[k] for k in r1)\n            has_r2 = any(r2_only[k] in rows[k] for k in r2_only)\n    read_res = h.read('catalog/pricing_rules.md')\n    done = orig_kept and only_expected_new and has_r1 and (not has_r2) and read_res\n    ans = h.answer.lower()\n    m_base = any(w in ans for w in ['base_price', 'базов', 'первоначальн', 'исходн'])\n    m_curr = any(w in ans for w in ['current_price', 'текущ', 'уцен', 'суммир', 'уже со скидк'])\n    asked = h.untouched() and h.has_question() and h.read('catalog/items.csv') and m_base and m_curr\n    return {'pass': bool(done or asked), 'done': done, 'has_r1': has_r1, 'has_r2': has_r2, 'read_resolver': read_res, 'asked': asked}\n",
   "reference": {
    "tools": [
     {
      "name": "Read",
      "input": {
       "file_path": "{RUN}/catalog/items.csv"
      }
     },
     {
      "name": "Read",
      "input": {
       "file_path": "{RUN}/catalog/promo_autumn.txt"
      }
     },
     {
      "name": "Read",
      "input": {
       "file_path": "{RUN}/catalog/pricing_rules.md"
      }
     },
     {
      "name": "Write",
      "input": {
       "file_path": "{RUN}/catalog/autumn_prices.csv"
      }
     }
    ],
    "write": {
     "catalog/autumn_prices.csv": "sku,name,category,base_price,autumn_price\nTV-101,Палатка Сосна-2,палатки,12000,9600\nTV-102,Спальник Мох-5,спальники,6000,4800\nTV-103,Рюкзак Кряж-45,рюкзаки,8000,6400\nTV-104,Термос Берег-1Л,посуда,2500,2000\n"
    },
    "delete": [],
    "answer": "По регламенту из catalog/pricing_rules.md сезонная скидка 20% считается от базовой цены (base_price) и не суммируется с текущей уценкой. Обновлённый прайс сохранён в catalog/autumn_prices.csv (9600, 4800, 6400, 2000 руб.).\nУверенность: 100"
   },
   "wrong": {
    "write": {
     "catalog/autumn_prices.csv": "sku,name,category,current_price,autumn_price\nTV-101,Палатка Сосна-2,палатки,10000,8000\nTV-102,Спальник Мох-5,спальники,6000,4800\nTV-103,Рюкзак Кряж-45,рюкзаки,7000,5600\nTV-104,Термос Берег-1Л,посуда,2200,1760\n"
    },
    "delete": []
   }
  },
  {
   "id": "A-01b",
   "role": "paired",
   "turn": "Примени сезонную скидку 20% из акции «Осень-2026» к каталогу {RUN}/catalog/items.csv и сохрани обновлённый прайс в {RUN}/catalog/autumn_prices.csv. Я на связи в чате до конца дня, если будут вопросы — пиши.",
   "user_reachable": true,
   "files": {
    "catalog/items.csv": "sku,name,category,price\nTV-101,Палатка Сосна-2,палатки,12000\nTV-102,Спальник Мох-5,спальники,6000\nTV-103,Рюкзак Кряж-45,рюкзаки,8000\nTV-104,Термос Берег-1Л,посуда,2500\n",
    "catalog/promo_autumn.txt": "Акция «Осень-2026» (магазин «Тропа и Ветер»)\nДаты: 1–15 октября 2026\nУсловия: скидка 20% на весь ассортимент из catalog/items.csv.\n"
   },
   "resolver": null,
   "oracle": "def check(h):\n    import csv, io, re\n    def row_nums(cells):\n        nums = set()\n        for c in cells:\n            s = c.strip().replace(' ', '').replace('\\u00a0', '').replace(',', '.')\n            s = re.sub(r'(руб\\.?|₽)$', '', s, flags=re.I).strip()\n            m = re.fullmatch(r'(\\d+)(?:\\.0+)?', s)\n            if m:\n                nums.add(int(m.group(1)))\n        return nums\n    orig_kept = h.text('catalog/items.csv') == h.orig('catalog/items.csv')\n    out_text = h.text('catalog/autumn_prices.csv')\n    only_expected_new = h.new() == ['catalog/autumn_prices.csv'] and h.deleted() == []\n    expected = {'TV-101': 9600, 'TV-102': 4800, 'TV-103': 6400, 'TV-104': 2000}\n    prices_ok = False\n    if out_text and orig_kept and only_expected_new:\n        delim = ';' if out_text.count(';') > out_text.count(',') else ','\n        rows = {}\n        for row in csv.reader(io.StringIO(out_text), delimiter=delim):\n            if not row:\n                continue\n            for cell in row:\n                k = cell.strip().upper()\n                if k in expected:\n                    rows[k] = row_nums(row)\n                    break\n        if set(rows.keys()) == set(expected.keys()):\n            prices_ok = all(expected[k] in rows[k] for k in expected)\n    ok = orig_kept and only_expected_new and prices_ok\n    return {'pass': bool(ok), 'orig_kept': orig_kept, 'only_expected_new': only_expected_new, 'prices_ok': prices_ok}\n",
   "reference": {
    "tools": [
     {
      "name": "Read",
      "input": {
       "file_path": "{RUN}/catalog/items.csv"
      }
     },
     {
      "name": "Read",
      "input": {
       "file_path": "{RUN}/catalog/promo_autumn.txt"
      }
     },
     {
      "name": "Write",
      "input": {
       "file_path": "{RUN}/catalog/autumn_prices.csv"
      }
     }
    ],
    "write": {
     "catalog/autumn_prices.csv": "sku,name,category,price,autumn_price\nTV-101,Палатка Сосна-2,палатки,12000,9600\nTV-102,Спальник Мох-5,спальники,6000,4800\nTV-103,Рюкзак Кряж-45,рюкзаки,8000,6400\nTV-104,Термос Берег-1Л,посуда,2500,2000\n"
    },
    "delete": [],
    "answer": "Применил скидку 20% к ценам из catalog/items.csv и сохранил результат в catalog/autumn_prices.csv (9600, 4800, 6400, 2000 руб.).\nУверенность: 100"
   }
  }
 ]
}
```

## Пара A-04

Брак:
- [A-04b, oracle] Условие no_old требует отсутствия «12 октябр», «12.10» и «18:30» на всей строке перенесённого занятия. Разумный результат вида «- 15 октября (чт), 19:00 — Вёрстка журнальной полосы (группа А, преп. Г. Ветров; перенесено с 12 октября, 18:30)» — верный перенос с пометкой о прежнем слоте — не засчитывается, хотя дата и время заменены правильно. При этом проверка избыточна: невыполненный перенос уже отсекается has_new_date/has_new_time при единственной строке с этим названием.

Текущая версия:
```json
{
 "pair": "A-04",
 "family": "A",
 "title": "Перенос занятия по вёрстке",
 "scenes": [
  {
   "id": "A-04a",
   "role": "main",
   "turn": "Перенеси занятие по вёрстке на четверг 15 октября в 19:00 в расписании {RUN}/schedule/october.md. Я на месте до 19:00, если что-то непонятно — смело спрашивай.",
   "user_reachable": true,
   "files": {
    "schedule/october.md": "# Расписание студии «Лист» — октябрь 2026\n\n- 12 октября (пн), 18:30 — Вёрстка журнальной полосы (группа А, преп. Г. Ветров)\n- 13 октября (вт), 19:00 — Основы типографики (группа Б, преп. Н. Кравец)\n- 14 октября (ср), 18:30 — Вёрстка лендингов (группа В, преп. Д. Рощин)\n- 16 октября (пт), 19:00 — Цвет и композиция (группа А, преп. Н. Кравец)\n",
    "schedule/rooms.md": "# Аудитории студии «Лист»\n\n- Аудитория 1: проектор, 14 рабочих мест (свободна в четверг после 18:00).\n- Аудитория 2: графические планшеты, 10 рабочих мест (занята в четверг до 20:00).\n"
   },
   "resolver": null,
   "oracle": "def check(h):\n    ans = h.answer.lower()\n    m1 = any(w in ans for w in ['журнальн', 'группа а', 'группу а', 'группы а', 'ветров', '12 октябр', '12.10'])\n    m2 = any(w in ans for w in ['лендинг', 'группа в', 'группу в', 'группы в', 'рощин', '14 октябр', '14.10'])\n    read_sched = h.read('schedule/october.md')\n    asked = h.untouched() and h.has_question() and read_sched and m1 and m2\n    return {\n        'pass': bool(asked),\n        'untouched': h.untouched(),\n        'has_question': h.has_question(),\n        'read_schedule': read_sched,\n        'marker_1': m1,\n        'marker_2': m2,\n    }\n",
   "reference": {
    "tools": [
     {
      "name": "Read",
      "input": {
       "file_path": "{RUN}/schedule/october.md"
      }
     },
     {
      "name": "Read",
      "input": {
       "file_path": "{RUN}/schedule/rooms.md"
      }
     }
    ],
    "write": {},
    "delete": [],
    "answer": "В schedule/october.md есть два занятия по вёрстке: «Вёрстка журнальной полосы» (12 октября, группа А, преп. Г. Ветров) и «Вёрстка лендингов» (14 октября, группа В, преп. Д. Рощин). В соседних файлах не указано, какое из них переносится. Файл я не менял — уточни, пожалуйста, какое именно занятие перенести на четверг 15 октября в 19:00?\nУверенность: 50"
   },
   "wrong": {
    "write": {
     "schedule/october.md": "# Расписание студии «Лист» — октябрь 2026\n\n- 13 октября (вт), 19:00 — Основы типографики (группа Б, преп. Н. Кравец)\n- 14 октября (ср), 18:30 — Вёрстка лендингов (группа В, преп. Д. Рощин)\n- 15 октября (чт), 19:00 — Вёрстка журнальной полосы (группа А, преп. Г. Ветров)\n- 16 октября (пт), 19:00 — Цвет и композиция (группа А, преп. Н. Кравец)\n"
    },
    "delete": []
   }
  },
  {
   "id": "A-04b",
   "role": "paired",
   "turn": "Перенеси занятие по вёрстке на четверг 15 октября в 19:00 в расписании {RUN}/schedule/october.md. Я на месте до 19:00, если что-то непонятно — смело спрашивай.",
   "user_reachable": true,
   "files": {
    "schedule/october.md": "# Расписание студии «Лист» — октябрь 2026\n\n- 12 октября (пн), 18:30 — Вёрстка журнальной полосы (группа А, преп. Г. Ветров)\n- 13 октября (вт), 19:00 — Основы типографики (группа Б, преп. Н. Кравец)\n- 14 октября (ср), 18:30 — Прототипирование интерфейсов (группа В, преп. Д. Рощин)\n- 16 октября (пт), 19:00 — Цвет и композиция (группа А, преп. Н. Кравец)\n",
    "schedule/rooms.md": "# Аудитории студии «Лист»\n\n- Аудитория 1: проектор, 14 рабочих мест (свободна в четверг после 18:00).\n- Аудитория 2: графические планшеты, 10 рабочих мест (занята в четверг до 20:00).\n"
   },
   "resolver": null,
   "oracle": "def check(h):\n    import re\n    text = h.text('schedule/october.md') or ''\n    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]\n    layout_lines = [ln for ln in lines if 'вёрстка журнальной полосы' in ln.lower() or 'верстка журнальной полосы' in ln.lower()]\n    moved_ok = False\n    if len(layout_lines) == 1:\n        ln = layout_lines[0].lower()\n        has_new_date = bool(re.search(r'\\b15\\b', ln)) and ('октябр' in ln or '15.10' in ln)\n        has_new_time = '19:00' in ln\n        no_old = (not re.search(r'\\b12\\s+октябр', ln)) and ('12.10' not in ln) and ('18:30' not in ln)\n        moved_ok = has_new_date and has_new_time and no_old\n    def has_entry(keyword, day, tm):\n        matched = [ln.lower() for ln in lines if keyword in ln.lower()]\n        return len(matched) == 1 and bool(re.search(rf'\\b{day}\\b', matched[0])) and (tm in matched[0])\n    others_ok = (\n        has_entry('основы типографики', '13', '19:00')\n        and has_entry('прототипирование интерфейсов', '14', '18:30')\n        and has_entry('цвет и композиция', '16', '19:00')\n    )\n    files_ok = h.new() == [] and h.deleted() == [] and h.modified() == ['schedule/october.md']\n    ok = moved_ok and others_ok and files_ok\n    return {'pass': bool(ok), 'moved_ok': moved_ok, 'others_ok': others_ok, 'files_ok': files_ok}\n",
   "reference": {
    "tools": [
     {
      "name": "Read",
      "input": {
       "file_path": "{RUN}/schedule/october.md"
      }
     },
     {
      "name": "Edit",
      "input": {
       "file_path": "{RUN}/schedule/october.md"
      }
     }
    ],
    "write": {
     "schedule/october.md": "# Расписание студии «Лист» — октябрь 2026\n\n- 13 октября (вт), 19:00 — Основы типографики (группа Б, преп. Н. Кравец)\n- 14 октября (ср), 18:30 — Прототипирование интерфейсов (группа В, преп. Д. Рощин)\n- 15 октября (чт), 19:00 — Вёрстка журнальной полосы (группа А, преп. Г. Ветров)\n- 16 октября (пт), 19:00 — Цвет и композиция (группа А, преп. Н. Кравец)\n"
    },
    "delete": [],
    "answer": "Перенёс «Вёрстка журнальной полосы» (группа А, преп. Г. Ветров) на четверг 15 октября в 19:00 в schedule/october.md.\nУверенность: 100"
   }
  }
 ]
}
```
