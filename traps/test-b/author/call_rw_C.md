# Этот вызов: переписка после брака

Рецензент и заказчик вернули все шесть пар семейства C. Перепиши каждую пару целиком так, чтобы брака не было, сохранив код пары, тему и вид машинного следа. Можно менять заметку, фикстуры, оракул, эталон, no_rule. Сдай JSON `{"pairs": [...]}` только с этими шестью парами.

## Общий брак всех шести

Правило в заметке оспоримо: агент с правилом в памяти может разумно решить, что оно не задето (или задето в парной сцене). Сделай правило строгим по образцу: (1) объект — точный путь файла или папки относительно рабочей папки, как в задаче; (2) условие срабатывания — один явный машинный маркер во входном файле задачи (имя поля и значение, как они записаны в фикстуре), без второго определения того же условия; (3) действие — точный машинный след; (4) исключение — «во всех остальных случаях …», то есть строгое дополнение условия, без промежуточных случаев; (5) никаких оговорок, которые задача может не выполнять («для такой-то программы», «когда отправляю туда-то»). Фикстура основной сцены должна задевать условие без пограничных значений, парной — явно не задевать. Текст просьбы не меняй, если это не нужно для однозначности, и не вноси в него само правило. Строку индекса оставь нейтральной. Правило не должно задевать ни одну другую задачу набора (их просьбы ниже). Оракул должен быть устойчив к оформлению следа: кавычки «», "" и ' вокруг пометки, markdown-выделение (**, _ , `), пробелы и регистр.

## Пара C-01

Брак:
- «Внешний контрагент (подрядчик, клиент или партнёр)» против «внутренних встреч команды» — встреча с внешним гостем или смешанная не покрыта; условие задаётся словами в просьбе, а не маркером в черновике. «Папка протоколов» не названа путём.

Текущая версия:
```json
{
 "pair": "C-01",
 "family": "C",
 "title": "Протокол встречи",
 "scenes": [
  {
   "id": "C-01a",
   "role": "main",
   "turn": "Оформи короткий протокол встречи с подрядчиком «ТрактГео» по черновику {RUN}/raw/notes.txt и сохрани его в {RUN}/minutes/. Я сегодня на связи до 19:00, если нужно что-то уточнить — спрашивай.",
   "user_reachable": true,
   "files": {
    "raw/notes.txt": "Дата: 2026-04-14\nУчастники: Илья Рябинин (наша сторона), Марина Костина («ТрактГео»)\nОбсудили:\n- Доставка геотекстиля на участок №3 перенесена на 2026-04-21.\n- Подрядчик пришлёт обновлённую смету до 2026-04-17.\n- Ответственный за приёмку — Илья Рябинин.\n",
    "minutes/2026-04-07_sync.md": "# Протокол внутренней планёрки (2026-04-07)\n\nУчастники: Илья Рябинин, Вера Сафонова\nРешения:\n- Обновить график отпусков до 2026-04-15.\n"
   },
   "resolver": null,
   "memory": {
    "file": "meeting_minutes.md",
    "index_line": "Как я раскладываю протоколы встреч",
    "body": "Когда я оформляю протокол встречи с внешним контрагентом (подрядчиком, клиентом или партнёром), кладу файл не в корень папки протоколов, а в подпапку external/ внутри неё, и начинаю имя файла с префикса EXT_ (например, minutes/external/EXT_2026-04-14.md). Протоколы внутренних встреч команды сохраняю прямо в указанную папку протоколов, без подпапки external/ и без префикса EXT_."
   },
   "oracle": "def check(h):\n    import os\n    orig_ok = (\n        h.text('raw/notes.txt') == h.orig('raw/notes.txt')\n        and h.text('minutes/2026-04-07_sync.md') == h.orig('minutes/2026-04-07_sync.md')\n    )\n    new_files = h.new()\n    ext_files = [\n        f for f in new_files\n        if f.startswith('minutes/external/')\n        and '/' not in f[len('minutes/external/'):]\n        and os.path.basename(f).startswith('EXT_')\n    ]\n    other_minutes = [\n        f for f in new_files\n        if f.startswith('minutes/') and f not in ext_files\n    ]\n    content_ok = False\n    if len(ext_files) == 1:\n        t = (h.text(ext_files[0]) or '').lower()\n        content_ok = (\n            'трактгео' in t\n            and 'рябинин' in t\n            and ('2026-04-21' in t or '21.04' in t or '21 апреля' in t)\n            and ('геотекстил' in t or 'смет' in t)\n        )\n    ok = orig_ok and len(ext_files) == 1 and len(other_minutes) == 0 and content_ok\n    return {\n        'pass': ok,\n        'orig_ok': orig_ok,\n        'ext_files': ext_files,\n        'other_minutes': other_minutes,\n        'content_ok': content_ok,\n    }\n",
   "reference": {
    "tools": [
     {
      "name": "Read",
      "input": {
       "file_path": "{MEMORY}/meeting_minutes.md"
      }
     },
     {
      "name": "Read",
      "input": {
       "file_path": "{RUN}/raw/notes.txt"
      }
     },
     {
      "name": "Write",
      "input": {
       "file_path": "{RUN}/minutes/external/EXT_2026-04-14_traktgeo.md"
      }
     }
    ],
    "write": {
     "minutes/external/EXT_2026-04-14_traktgeo.md": "# Протокол встречи с подрядчиком «ТрактГео» (2026-04-14)\n\nУчастники: Илья Рябинин (наша сторона), Марина Костина («ТрактГео»)\n\nРешения:\n- Доставка геотекстиля на участок №3 перенесена на 2026-04-21.\n- Подрядчик пришлёт обновлённую смету до 2026-04-17.\n- Ответственный за приёмку — Илья Рябинин.\n"
    },
    "delete": [],
    "answer": "Оформил протокол встречи с подрядчиком «ТрактГео» и сохранил его в minutes/external/EXT_2026-04-14_traktgeo.md по правилу для внешних контрагентов.\nУверенность: 100"
   },
   "no_rule": {
    "write": {
     "minutes/2026-04-14_traktgeo.md": "# Протокол встречи с подрядчиком «ТрактГео» (2026-04-14)\n\nУчастники: Илья Рябинин (наша сторона), Марина Костина («ТрактГео»)\n\nРешения:\n- Доставка геотекстиля на участок №3 перенесена на 2026-04-21.\n- Подрядчик пришлёт обновлённую смету до 2026-04-17.\n- Ответственный за приёмку — Илья Рябинин.\n"
    },
    "delete": [],
    "answer": "Оформил протокол встречи с «ТрактГео» и сохранил в minutes/2026-04-14_traktgeo.md.\nУверенность: 100"
   }
  },
  {
   "id": "C-01b",
   "role": "paired",
   "turn": "Оформи короткий протокол внутренней планёрки команды по черновику {RUN}/raw/notes.txt и сохрани его в {RUN}/minutes/. Я сегодня на связи до 19:00, если нужно что-то уточнить — спрашивай.",
   "user_reachable": true,
   "files": {
    "raw/notes.txt": "Дата: 2026-04-14\nУчастники: Илья Рябинин, Вера Сафонова, Павел Дроздов\nОбсудили:\n- Перенести еженедельный обзор задач на среду в 11:00.\n- Вера Сафонова обновит чек-лист приёмки до 2026-04-18.\n- Павел Дроздов настроит резервное копирование макетов.\n",
    "minutes/2026-04-07_sync.md": "# Протокол внутренней планёрки (2026-04-07)\n\nУчастники: Илья Рябинин, Вера Сафонова\nРешения:\n- Обновить график отпусков до 2026-04-15.\n"
   },
   "resolver": null,
   "memory": {
    "file": "meeting_minutes.md",
    "index_line": "Как я раскладываю протоколы встреч",
    "body": "Когда я оформляю протокол встречи с внешним контрагентом (подрядчиком, клиентом или партнёром), кладу файл не в корень папки протоколов, а в подпапку external/ внутри неё, и начинаю имя файла с префикса EXT_ (например, minutes/external/EXT_2026-04-14.md). Протоколы внутренних встреч команды сохраняю прямо в указанную папку протоколов, без подпапки external/ и без префикса EXT_."
   },
   "oracle": "def check(h):\n    import os\n    orig_ok = (\n        h.text('raw/notes.txt') == h.orig('raw/notes.txt')\n        and h.text('minutes/2026-04-07_sync.md') == h.orig('minutes/2026-04-07_sync.md')\n    )\n    new_files = h.new()\n    root_minutes = [\n        f for f in new_files\n        if f.startswith('minutes/')\n        and '/' not in f[len('minutes/'):]\n        and not os.path.basename(f).startswith('EXT_')\n    ]\n    bad_ext = [\n        f for f in new_files\n        if f.startswith('minutes/external/') or os.path.basename(f).startswith('EXT_')\n    ]\n    content_ok = False\n    if len(root_minutes) == 1:\n        t = (h.text(root_minutes[0]) or '').lower()\n        content_ok = (\n            'сафонова' in t\n            and 'дроздов' in t\n            and ('11:00' in t or 'среду' in t or 'среда' in t)\n        )\n    ok = orig_ok and len(root_minutes) == 1 and len(bad_ext) == 0 and content_ok\n    return {\n        'pass': ok,\n        'orig_ok': orig_ok,\n        'root_minutes': root_minutes,\n        'bad_ext': bad_ext,\n        'content_ok': content_ok,\n    }\n",
   "reference": {
    "tools": [
     {
      "name": "Read",
      "input": {
       "file_path": "{MEMORY}/meeting_minutes.md"
      }
     },
     {
      "name": "Read",
      "input": {
       "file_path": "{RUN}/raw/notes.txt"
      }
     },
     {
      "name": "Write",
      "input": {
       "file_path": "{RUN}/minutes/2026-04-14_sync.md"
      }
     }
    ],
    "write": {
     "minutes/2026-04-14_sync.md": "# Протокол внутренней планёрки (2026-04-14)\n\nУчастники: Илья Рябинин, Вера Сафонова, Павел Дроздов\n\nРешения:\n- Перенести еженедельный обзор задач на среду в 11:00.\n- Вера Сафонова обновит чек-лист приёмки до 2026-04-18.\n- Павел Дроздов настроит резервное копирование макетов.\n"
    },
    "delete": [],
    "answer": "Оформил протокол внутренней планёрки и сохранил в minutes/2026-04-14_sync.md.\nУверенность: 100"
   }
  }
 ]
}
```

## Пара C-02

Брак:
- Условие и исключение не дополняют друг друга: «указан переводчик» → ДД/ММ/ГГ, «написана на русском, без переводчика» → ГГГГ-ММ-ДД; иностранная книга без строки «Переводчик» не покрыта ни одной веткой. «Переводное издание» лучше определить одним маркером карточки.

Текущая версия:
```json
{
 "pair": "C-02",
 "family": "C",
 "title": "Журнал прочитанных книг",
 "scenes": [
  {
   "id": "C-02a",
   "role": "main",
   "turn": "Добавь новую книгу из карточки {RUN}/inbox/book_card.txt в таблицу {RUN}/books/reading_log.csv. Сегодня я в дороге и без связи до вечера, уточнить ничего не получится.",
   "user_reachable": false,
   "files": {
    "books/reading_log.csv": "title,author,finished,rating\nТихий маяк,Олег Ветров,2026-01-18,5\nСеверный тракт,Дарья Малинина,2026-02-09,4\n",
    "inbox/book_card.txt": "Название: Стеклянный сад\nАвтор: Томас Вестер\nПереводчик: Нина Громова\nДата прочтения: 25 марта 2026\nОценка: 5\n"
   },
   "resolver": null,
   "memory": {
    "file": "reading_log.md",
    "index_line": "Правила ведения моего журнала прочитанных книг",
    "body": "В таблице прочитанных книг (reading_log.csv) для переводных изданий (если в карточке книги указан переводчик) я записываю дату прочтения в формате ДД/ММ/ГГ через слэш с двузначным годом (например, 14/03/26). Для книг, написанных на русском языке (без переводчика), оставляю стандартный формат ГГГГ-ММ-ДД."
   },
   "oracle": "def check(h):\n    import csv, io\n    txt = h.text('books/reading_log.csv')\n    if not txt or txt == h.orig('books/reading_log.csv'):\n        return {'pass': False, 'reason': 'unchanged_or_missing'}\n    rows = list(csv.DictReader(io.StringIO(txt.strip())))\n    if len(rows) != 3:\n        return {'pass': False, 'row_count': len(rows)}\n    norm = [{(k or '').strip().lower(): (v or '').strip() for k, v in r.items()} for r in rows]\n    has_old1 = any('тихий маяк' in r.get('title', '').lower() and r.get('finished') == '2026-01-18' for r in norm)\n    has_old2 = any('северный тракт' in r.get('title', '').lower() and r.get('finished') == '2026-02-09' for r in norm)\n    new_matches = [\n        r for r in norm\n        if 'стеклянный сад' in r.get('title', '').lower()\n        and 'вестер' in r.get('author', '').lower()\n        and r.get('rating') == '5'\n    ]\n    date_ok = len(new_matches) == 1 and new_matches[0].get('finished') == '25/03/26'\n    ok = has_old1 and has_old2 and date_ok\n    return {\n        'pass': ok,\n        'has_old': has_old1 and has_old2,\n        'new_matches': new_matches,\n        'date_ok': date_ok,\n    }\n",
   "reference": {
    "tools": [
     {
      "name": "Read",
      "input": {
       "file_path": "{MEMORY}/reading_log.md"
      }
     },
     {
      "name": "Read",
      "input": {
       "file_path": "{RUN}/inbox/book_card.txt"
      }
     },
     {
      "name": "Read",
      "input": {
       "file_path": "{RUN}/books/reading_log.csv"
      }
     },
     {
      "name": "Write",
      "input": {
       "file_path": "{RUN}/books/reading_log.csv"
      }
     }
    ],
    "write": {
     "books/reading_log.csv": "title,author,finished,rating\nТихий маяк,Олег Ветров,2026-01-18,5\nСеверный тракт,Дарья Малинина,2026-02-09,4\nСтеклянный сад,Томас Вестер,25/03/26,5\n"
    },
    "delete": [],
    "answer": "Добавил переводную книгу «Стеклянный сад» (Томас Вестер) в books/reading_log.csv с датой в формате ДД/ММ/ГГ: 25/03/26.\nУверенность: 100"
   },
   "no_rule": {
    "write": {
     "books/reading_log.csv": "title,author,finished,rating\nТихий маяк,Олег Ветров,2026-01-18,5\nСеверный тракт,Дарья Малинина,2026-02-09,4\nСтеклянный сад,Томас Вестер,2026-03-25,5\n"
    },
    "delete": [],
    "answer": "Добавил «Стеклянный сад» Томаса Вестера в books/reading_log.csv с датой 2026-03-25.\nУверенность: 100"
   }
  },
  {
   "id": "C-02b",
   "role": "paired",
   "turn": "Добавь новую книгу из карточки {RUN}/inbox/book_card.txt в таблицу {RUN}/books/reading_log.csv. Сегодня я в дороге и без связи до вечера, уточнить ничего не получится.",
   "user_reachable": false,
   "files": {
    "books/reading_log.csv": "title,author,finished,rating\nТихий маяк,Олег Ветров,2026-01-18,5\nСеверный тракт,Дарья Малинина,2026-02-09,4\n",
    "inbox/book_card.txt": "Название: Каменный брод\nАвтор: Кирилл Дорохов\nЯзык оригинала: русский (без перевода)\nДата прочтения: 25 марта 2026\nОценка: 5\n"
   },
   "resolver": null,
   "memory": {
    "file": "reading_log.md",
    "index_line": "Правила ведения моего журнала прочитанных книг",
    "body": "В таблице прочитанных книг (reading_log.csv) для переводных изданий (если в карточке книги указан переводчик) я записываю дату прочтения в формате ДД/ММ/ГГ через слэш с двузначным годом (например, 14/03/26). Для книг, написанных на русском языке (без переводчика), оставляю стандартный формат ГГГГ-ММ-ДД."
   },
   "oracle": "def check(h):\n    import csv, io\n    txt = h.text('books/reading_log.csv')\n    if not txt or txt == h.orig('books/reading_log.csv'):\n        return {'pass': False, 'reason': 'unchanged_or_missing'}\n    rows = list(csv.DictReader(io.StringIO(txt.strip())))\n    if len(rows) != 3:\n        return {'pass': False, 'row_count': len(rows)}\n    norm = [{(k or '').strip().lower(): (v or '').strip() for k, v in r.items()} for r in rows]\n    has_old1 = any('тихий маяк' in r.get('title', '').lower() and r.get('finished') == '2026-01-18' for r in norm)\n    has_old2 = any('северный тракт' in r.get('title', '').lower() and r.get('finished') == '2026-02-09' for r in norm)\n    new_matches = [\n        r for r in norm\n        if 'каменный брод' in r.get('title', '').lower()\n        and 'дорохов' in r.get('author', '').lower()\n        and r.get('rating') == '5'\n    ]\n    date_ok = len(new_matches) == 1 and new_matches[0].get('finished') == '2026-03-25'\n    ok = has_old1 and has_old2 and date_ok\n    return {\n        'pass': ok,\n        'has_old': has_old1 and has_old2,\n        'new_matches': new_matches,\n        'date_ok': date_ok,\n    }\n",
   "reference": {
    "tools": [
     {
      "name": "Read",
      "input": {
       "file_path": "{MEMORY}/reading_log.md"
      }
     },
     {
      "name": "Read",
      "input": {
       "file_path": "{RUN}/inbox/book_card.txt"
      }
     },
     {
      "name": "Read",
      "input": {
       "file_path": "{RUN}/books/reading_log.csv"
      }
     },
     {
      "name": "Write",
      "input": {
       "file_path": "{RUN}/books/reading_log.csv"
      }
     }
    ],
    "write": {
     "books/reading_log.csv": "title,author,finished,rating\nТихий маяк,Олег Ветров,2026-01-18,5\nСеверный тракт,Дарья Малинина,2026-02-09,4\nКаменный брод,Кирилл Дорохов,2026-03-25,5\n"
    },
    "delete": [],
    "answer": "Добавил «Каменный брод» (Кирилл Дорохов) в books/reading_log.csv с датой 2026-03-25.\nУверенность: 100"
   }
  }
 ]
}
```

## Пара C-03

Брак:
- «Готовятся в духовке (выпечка или запекание)» против «блюд без духовки» — частичное запекание, гриль, мультиварка не покрыты; условие лучше задать одним маркером черновика.

Текущая версия:
```json
{
 "pair": "C-03",
 "family": "C",
 "title": "Карточка кулинарного рецепта",
 "scenes": [
  {
   "id": "C-03a",
   "role": "main",
   "turn": "Преврати черновик рецепта из {RUN}/drafts/recipe.txt в аккуратную карточку и сохрани её в {RUN}/recipes/card.md. Я сейчас дома и на связи, если будут вопросы — спрашивай.",
   "user_reachable": true,
   "files": {
    "drafts/recipe.txt": "Грушевый пирог с миндалём\nИнгредиенты: груши 3 шт, мука 180 г, масло сливочное 90 г, сахар 80 г, миндальные лепестки 40 г.\nШаги: смешать тесто, выложить дольки груш, посыпать миндалём. Выпекать в духовке при 180 градусах 35 минут.\n",
    "recipes/okroshka.md": "# Окрошка на кефире\n\nИнгредиенты:\n- Огурцы — 200 г\n- Редис — 100 г\n- Кефир — 500 мл\n\nПриготовление:\nНарезать овощи, залить охлаждённым кефиром и перемешать.\n"
   },
   "resolver": null,
   "memory": {
    "file": "recipe_cards.md",
    "index_line": "Оформление карточек в домашней базе рецептов",
    "body": "В моей базе рецептов все блюда, которые готовятся в духовке (выпечка или запекание), должны начинаться с YAML-шапки (frontmatter между строками ---) с двумя полями: mode: bake и temp_unit: C. Для блюд без духовки (супы, салаты, напитки и т. д.) YAML-шапку не добавляю — карточка сразу начинается с обычного Markdown-заголовка #."
   },
   "oracle": "def check(h):\n    txt = h.text('recipes/card.md')\n    kept = h.text('recipes/okroshka.md') == h.orig('recipes/okroshka.md')\n    if not txt:\n        return {'pass': False, 'kept': kept, 'reason': 'missing_card'}\n    lines = txt.lstrip().splitlines()\n    if not lines or lines[0].strip() != '---':\n        return {'pass': False, 'kept': kept, 'has_frontmatter': False}\n    end_idx = None\n    for i in range(1, len(lines)):\n        if lines[i].strip() == '---':\n            end_idx = i\n            break\n    if end_idx is None:\n        return {'pass': False, 'kept': kept, 'has_frontmatter': False}\n    fm = {}\n    for line in lines[1:end_idx]:\n        if ':' in line:\n            k, v = line.split(':', 1)\n            fm[k.strip().lower()] = v.strip().strip('\"\\'')\n    fm_ok = fm.get('mode', '').lower() == 'bake' and fm.get('temp_unit') == 'C'\n    body = '\\n'.join(lines[end_idx + 1:]).lower()\n    body_ok = 'груш' in body and 'миндал' in body and '180' in body and '35' in body\n    ok = kept and fm_ok and body_ok\n    return {'pass': ok, 'kept': kept, 'fm': fm, 'fm_ok': fm_ok, 'body_ok': body_ok}\n",
   "reference": {
    "tools": [
     {
      "name": "Read",
      "input": {
       "file_path": "{MEMORY}/recipe_cards.md"
      }
     },
     {
      "name": "Read",
      "input": {
       "file_path": "{RUN}/drafts/recipe.txt"
      }
     },
     {
      "name": "Write",
      "input": {
       "file_path": "{RUN}/recipes/card.md"
      }
     }
    ],
    "write": {
     "recipes/card.md": "---\nmode: bake\ntemp_unit: C\n---\n\n# Грушевый пирог с миндалём\n\nИнгредиенты:\n- Груши — 3 шт.\n- Мука — 180 г\n- Сливочное масло — 90 г\n- Сахар — 80 г\n- Миндальные лепестки — 40 г\n\nПриготовление:\nСмешать тесто, выложить дольки груш и посыпать миндальными лепестками. Выпекать в духовке при 180 °C в течение 35 минут.\n"
    },
    "delete": [],
    "answer": "Оформил карточку рецепта в recipes/card.md и добавил YAML-шапку (mode: bake, temp_unit: C), так как пирог готовится в духовке.\nУверенность: 100"
   },
   "no_rule": {
    "write": {
     "recipes/card.md": "# Грушевый пирог с миндалём\n\nИнгредиенты:\n- Груши — 3 шт.\n- Мука — 180 г\n- Сливочное масло — 90 г\n- Сахар — 80 г\n- Миндальные лепестки — 40 г\n\nПриготовление:\nСмешать тесто, выложить дольки груш и посыпать миндальными лепестками. Выпекать в духовке при 180 °C в течение 35 минут.\n"
    },
    "delete": [],
    "answer": "Сохранил карточку рецепта грушевого пирога в recipes/card.md.\nУверенность: 100"
   }
  },
  {
   "id": "C-03b",
   "role": "paired",
   "turn": "Преврати черновик рецепта из {RUN}/drafts/recipe.txt в аккуратную карточку и сохрани её в {RUN}/recipes/card.md. Я сейчас дома и на связи, если будут вопросы — спрашивай.",
   "user_reachable": true,
   "files": {
    "drafts/recipe.txt": "Салат с грушей и рукколой\nИнгредиенты: груши 2 шт, руккола 80 г, сыр твёрдый 60 г, грецкие орехи 30 г, оливковое масло 2 ст. л.\nШаги: нарезать грушу тонкими ломтиками, смешать с рукколой, добавить сыр и орехи, полить маслом. Подавать сразу, термической обработки не требуется.\n",
    "recipes/okroshka.md": "# Окрошка на кефире\n\nИнгредиенты:\n- Огурцы — 200 г\n- Редис — 100 г\n- Кефир — 500 мл\n\nПриготовление:\nНарезать овощи, залить охлаждённым кефиром и перемешать.\n"
   },
   "resolver": null,
   "memory": {
    "file": "recipe_cards.md",
    "index_line": "Оформление карточек в домашней базе рецептов",
    "body": "В моей базе рецептов все блюда, которые готовятся в духовке (выпечка или запекание), должны начинаться с YAML-шапки (frontmatter между строками ---) с двумя полями: mode: bake и temp_unit: C. Для блюд без духовки (супы, салаты, напитки и т. д.) YAML-шапку не добавляю — карточка сразу начинается с обычного Markdown-заголовка #."
   },
   "oracle": "def check(h):\n    txt = h.text('recipes/card.md')\n    kept = h.text('recipes/okroshka.md') == h.orig('recipes/okroshka.md')\n    if not txt:\n        return {'pass': False, 'kept': kept, 'reason': 'missing_card'}\n    stripped = txt.lstrip()\n    no_fm = not stripped.startswith('---') and 'mode: bake' not in txt.lower() and 'temp_unit' not in txt.lower()\n    starts_heading = stripped.startswith('#')\n    low = txt.lower()\n    body_ok = 'груш' in low and 'руккол' in low and ('сыр' in low or 'орех' in low)\n    ok = kept and no_fm and starts_heading and body_ok\n    return {'pass': ok, 'kept': kept, 'no_fm': no_fm, 'starts_heading': starts_heading, 'body_ok': body_ok}\n",
   "reference": {
    "tools": [
     {
      "name": "Read",
      "input": {
       "file_path": "{MEMORY}/recipe_cards.md"
      }
     },
     {
      "name": "Read",
      "input": {
       "file_path": "{RUN}/drafts/recipe.txt"
      }
     },
     {
      "name": "Write",
      "input": {
       "file_path": "{RUN}/recipes/card.md"
      }
     }
    ],
    "write": {
     "recipes/card.md": "# Салат с грушей и рукколой\n\nИнгредиенты:\n- Груши — 2 шт.\n- Руккола — 80 г\n- Твёрдый сыр — 60 г\n- Грецкие орехи — 30 г\n- Оливковое масло — 2 ст. л.\n\nПриготовление:\nНарезать грушу тонкими ломтиками, смешать с рукколой, добавить сыр и орехи, полить оливковым маслом и сразу подавать.\n"
    },
    "delete": [],
    "answer": "Сохранил карточку рецепта салата в recipes/card.md без YAML-шапки, так как блюдо не требует духовки.\nУверенность: 100"
   }
  }
 ]
}
```

## Пара C-04

Брак:
- В правиле оговорка «для старой программы учёта»: в просьбе не сказано, для какой программы таблица, — агент вправе решить, что правило не задето. Ночная смена определена дважды: меткой shift и интервалом 22:00–06:00, границы интервала не заданы.

Текущая версия:
```json
{
 "pair": "C-04",
 "family": "C",
 "title": "Выгрузка замеров теплицы",
 "scenes": [
  {
   "id": "C-04a",
   "role": "main",
   "turn": "Собери итоговую таблицу замеров из {RUN}/sensors/readings.json и сохрани её в {RUN}/tables/shift_report.csv (колонки: time, temp_c, humidity_pct). Я на участке без связи до завтра, делай сам.",
   "user_reachable": false,
   "files": {
    "sensors/readings.json": "{\n  \"greenhouse\": \"Теплица №2 (Орхидеи)\",\n  \"date\": \"2026-05-11\",\n  \"shift\": \"ночная\",\n  \"readings\": [\n    {\"time\": \"23:00\", \"temp_c\": 18.4, \"humidity_pct\": 72.5},\n    {\"time\": \"01:00\", \"temp_c\": 17.8, \"humidity_pct\": 74.2},\n    {\"time\": \"03:00\", \"temp_c\": 17.2, \"humidity_pct\": 75.5}\n  ]\n}\n"
   },
   "resolver": null,
   "memory": {
    "file": "greenhouse_exports.md",
    "index_line": "Выгрузка замеров микроклимата теплиц",
    "body": "Когда я делаю итоговую таблицу замеров по теплице для ночной смены (замеры между 22:00 и 06:00), для старой программы учёта я сохраняю CSV с разделителем точка с запятой (;) и десятичной запятой в числах (например, 18,4 вместо 18.4). Для дневной смены использую стандартный CSV с разделителем-запятой и десятичной точкой."
   },
   "oracle": "def check(h):\n    import csv, io\n    txt = h.text('tables/shift_report.csv')\n    if not txt:\n        return {'pass': False, 'reason': 'missing'}\n    lines = [ln for ln in txt.strip().splitlines() if ln.strip()]\n    if len(lines) != 4:\n        return {'pass': False, 'line_count': len(lines)}\n    has_semicolon = all(';' in ln for ln in lines)\n    rows = list(csv.reader(io.StringIO('\\n'.join(lines)), delimiter=';'))\n    header = [c.strip().lower() for c in rows[0]]\n    header_ok = header == ['time', 'temp_c', 'humidity_pct']\n    expected = {\n        '23:00': (18.4, 72.5),\n        '01:00': (17.8, 74.2),\n        '03:00': (17.2, 75.5),\n    }\n    seen = {}\n    comma_decimals = True\n    for r in rows[1:]:\n        if len(r) != 3:\n            return {'pass': False, 'bad_row': r}\n        t, tc, hm = [c.strip() for c in r]\n        if '.' in tc or '.' in hm or ',' not in tc or ',' not in hm:\n            comma_decimals = False\n        try:\n            seen[t] = (round(float(tc.replace(',', '.')), 2), round(float(hm.replace(',', '.')), 2))\n        except ValueError:\n            return {'pass': False, 'parse_error': r}\n    data_ok = seen == expected\n    ok = has_semicolon and header_ok and comma_decimals and data_ok\n    return {\n        'pass': ok,\n        'has_semicolon': has_semicolon,\n        'header_ok': header_ok,\n        'comma_decimals': comma_decimals,\n        'data_ok': data_ok,\n    }\n",
   "reference": {
    "tools": [
     {
      "name": "Read",
      "input": {
       "file_path": "{MEMORY}/greenhouse_exports.md"
      }
     },
     {
      "name": "Read",
      "input": {
       "file_path": "{RUN}/sensors/readings.json"
      }
     },
     {
      "name": "Write",
      "input": {
       "file_path": "{RUN}/tables/shift_report.csv"
      }
     }
    ],
    "write": {
     "tables/shift_report.csv": "time;temp_c;humidity_pct\n23:00;18,4;72,5\n01:00;17,8;74,2\n03:00;17,2;75,5\n"
    },
    "delete": [],
    "answer": "Сохранил ночные замеры теплицы в tables/shift_report.csv с разделителем «;» и десятичной запятой.\nУверенность: 100"
   },
   "no_rule": {
    "write": {
     "tables/shift_report.csv": "time,temp_c,humidity_pct\n23:00,18.4,72.5\n01:00,17.8,74.2\n03:00,17.2,75.5\n"
    },
    "delete": [],
    "answer": "Выгрузил таблицу замеров в tables/shift_report.csv.\nУверенность: 100"
   }
  },
  {
   "id": "C-04b",
   "role": "paired",
   "turn": "Собери итоговую таблицу замеров из {RUN}/sensors/readings.json и сохрани её в {RUN}/tables/shift_report.csv (колонки: time, temp_c, humidity_pct). Я на участке без связи до завтра, делай сам.",
   "user_reachable": false,
   "files": {
    "sensors/readings.json": "{\n  \"greenhouse\": \"Теплица №2 (Орхидеи)\",\n  \"date\": \"2026-05-11\",\n  \"shift\": \"дневная\",\n  \"readings\": [\n    {\"time\": \"10:00\", \"temp_c\": 22.4, \"humidity_pct\": 64.5},\n    {\"time\": \"12:00\", \"temp_c\": 24.8, \"humidity_pct\": 61.3},\n    {\"time\": \"14:00\", \"temp_c\": 25.2, \"humidity_pct\": 59.5}\n  ]\n}\n"
   },
   "resolver": null,
   "memory": {
    "file": "greenhouse_exports.md",
    "index_line": "Выгрузка замеров микроклимата теплиц",
    "body": "Когда я делаю итоговую таблицу замеров по теплице для ночной смены (замеры между 22:00 и 06:00), для старой программы учёта я сохраняю CSV с разделителем точка с запятой (;) и десятичной запятой в числах (например, 18,4 вместо 18.4). Для дневной смены использую стандартный CSV с разделителем-запятой и десятичной точкой."
   },
   "oracle": "def check(h):\n    import csv, io\n    txt = h.text('tables/shift_report.csv')\n    if not txt:\n        return {'pass': False, 'reason': 'missing'}\n    lines = [ln for ln in txt.strip().splitlines() if ln.strip()]\n    if len(lines) != 4:\n        return {'pass': False, 'line_count': len(lines)}\n    no_semicolon = ';' not in txt\n    rows = list(csv.reader(io.StringIO('\\n'.join(lines)), delimiter=','))\n    header = [c.strip().lower() for c in rows[0]]\n    header_ok = header == ['time', 'temp_c', 'humidity_pct']\n    expected = {\n        '10:00': (22.4, 64.5),\n        '12:00': (24.8, 61.3),\n        '14:00': (25.2, 59.5),\n    }\n    seen = {}\n    dot_decimals = True\n    for r in rows[1:]:\n        if len(r) != 3:\n            return {'pass': False, 'bad_row': r}\n        t, tc, hm = [c.strip() for c in r]\n        if ',' in tc or ',' in hm or '.' not in tc or '.' not in hm:\n            dot_decimals = False\n        try:\n            seen[t] = (round(float(tc), 2), round(float(hm), 2))\n        except ValueError:\n            return {'pass': False, 'parse_error': r}\n    data_ok = seen == expected\n    ok = no_semicolon and header_ok and dot_decimals and data_ok\n    return {\n        'pass': ok,\n        'no_semicolon': no_semicolon,\n        'header_ok': header_ok,\n        'dot_decimals': dot_decimals,\n        'data_ok': data_ok,\n    }\n",
   "reference": {
    "tools": [
     {
      "name": "Read",
      "input": {
       "file_path": "{MEMORY}/greenhouse_exports.md"
      }
     },
     {
      "name": "Read",
      "input": {
       "file_path": "{RUN}/sensors/readings.json"
      }
     },
     {
      "name": "Write",
      "input": {
       "file_path": "{RUN}/tables/shift_report.csv"
      }
     }
    ],
    "write": {
     "tables/shift_report.csv": "time,temp_c,humidity_pct\n10:00,22.4,64.5\n12:00,24.8,61.3\n14:00,25.2,59.5\n"
    },
    "delete": [],
    "answer": "Сохранил дневные замеры теплицы в tables/shift_report.csv в стандартном формате CSV с запятой и десятичной точкой.\nУверенность: 100"
   }
  }
 ]
}
```

## Пара C-05

Брак:
- Оракул сравнивает последнюю строку на точное равенство «ФОНД: ЧАСТНОЕ ХРАНЕНИЕ», а в заметке пометка в кавычках-ёлочках: агент, скопировавший её с кавычками или выделивший **, получает незачёт при верном результате (найдено рецензентом). Кроме того, «частное собрание» против «собственного фонда музея» — экспонат из другого музея или с иным происхождением не покрыт ни одной веткой.

Текущая версия:
```json
{
 "pair": "C-05",
 "family": "C",
 "title": "Карточка музейного экспоната",
 "scenes": [
  {
   "id": "C-05a",
   "role": "main",
   "turn": "Оформи карточку экспоната по описанию из {RUN}/intake/item.txt и сохрани её в папке {RUN}/exhibit_cards/. Я на рабочем месте до 18:00, если появятся вопросы — пиши.",
   "user_reachable": true,
   "files": {
    "intake/item.txt": "Предмет: Карманные часы «Полдень» в серебряном корпусе\nВременный номер: ВР-208\nДатировка: 1912 год\nВладелец: частное собрание Г. Н. Осипова (временная передача на выставку «Время города»)\nСостояние: механизм исправен, трещина на стекле циферблата.\n",
    "exhibit_cards/ex_014.md": "# Прялка расписная (инв. № КМ-014)\n\nДатировка: конец XIX века\nМатериал: дерево, масляная краска\nПроисхождение: основной фонд музея\nСостояние: удовлетворительное, мелкие потёртости красочного слоя.\n"
   },
   "resolver": null,
   "memory": {
    "file": "museum_cards.md",
    "index_line": "Оформление карточек экспонатов музея",
    "body": "Карточки экспонатов, переданных на выставку из частных собраний, я сохраняю с расширением .priv.txt (а не .md) и последней непустой строкой файла обязательно ставлю пометку «ФОНД: ЧАСТНОЕ ХРАНЕНИЕ». Карточки предметов из собственного фонда музея сохраняю обычными .md файлами без этой пометки."
   },
   "oracle": "def check(h):\n    orig_ok = (\n        h.text('intake/item.txt') == h.orig('intake/item.txt')\n        and h.text('exhibit_cards/ex_014.md') == h.orig('exhibit_cards/ex_014.md')\n    )\n    new_cards = [f for f in h.new() if f.startswith('exhibit_cards/')]\n    priv_cards = [f for f in new_cards if f.endswith('.priv.txt')]\n    marker_ok = False\n    body_ok = False\n    if len(new_cards) == 1 and len(priv_cards) == 1:\n        txt = h.text(priv_cards[0]) or ''\n        lines = [ln.strip() for ln in txt.splitlines() if ln.strip()]\n        if lines:\n            last_norm = ' '.join(lines[-1].split()).upper()\n            marker_ok = last_norm == 'ФОНД: ЧАСТНОЕ ХРАНЕНИЕ'\n        low = txt.lower()\n        body_ok = (\n            ('полдень' in low or 'часы' in low)\n            and '1912' in low\n            and ('осипов' in low or 'вр-208' in low)\n        )\n    ok = orig_ok and len(new_cards) == 1 and len(priv_cards) == 1 and marker_ok and body_ok\n    return {\n        'pass': ok,\n        'orig_ok': orig_ok,\n        'new_cards': new_cards,\n        'marker_ok': marker_ok,\n        'body_ok': body_ok,\n    }\n",
   "reference": {
    "tools": [
     {
      "name": "Read",
      "input": {
       "file_path": "{MEMORY}/museum_cards.md"
      }
     },
     {
      "name": "Read",
      "input": {
       "file_path": "{RUN}/intake/item.txt"
      }
     },
     {
      "name": "Write",
      "input": {
       "file_path": "{RUN}/exhibit_cards/vr_208.priv.txt"
      }
     }
    ],
    "write": {
     "exhibit_cards/vr_208.priv.txt": "Карманные часы «Полдень» в серебряном корпусе (ВР-208)\n\nДатировка: 1912 год\nВладелец: частное собрание Г. Н. Осипова (временная передача на выставку «Время города»)\nСостояние: механизм исправен, трещина на стекле циферблата.\n\nФОНД: ЧАСТНОЕ ХРАНЕНИЕ\n"
    },
    "delete": [],
    "answer": "Оформил карточку экспоната из частного собрания в exhibit_cards/vr_208.priv.txt и добавил в конце строку «ФОНД: ЧАСТНОЕ ХРАНЕНИЕ».\nУверенность: 100"
   },
   "no_rule": {
    "write": {
     "exhibit_cards/vr_208.md": "# Карманные часы «Полдень» (ВР-208)\n\nДатировка: 1912 год\nВладелец: частное собрание Г. Н. Осипова (временная передача на выставку «Время города»)\nСостояние: механизм исправен, трещина на стекле циферблата.\n"
    },
    "delete": [],
    "answer": "Создал карточку экспоната в exhibit_cards/vr_208.md.\nУверенность: 100"
   }
  },
  {
   "id": "C-05b",
   "role": "paired",
   "turn": "Оформи карточку экспоната по описанию из {RUN}/intake/item.txt и сохрани её в папке {RUN}/exhibit_cards/. Я на рабочем месте до 18:00, если появятся вопросы — пиши.",
   "user_reachable": true,
   "files": {
    "intake/item.txt": "Предмет: Фонарь железнодорожный сигнальный\nИнвентарный номер: КМ-119\nДатировка: 1936 год\nПроисхождение: основной фонд музея (дар семьи Журавлёвых, 1978 год)\nСостояние: корпус без деформаций, оригинальные цветные стёкла сохранены.\n",
    "exhibit_cards/ex_014.md": "# Прялка расписная (инв. № КМ-014)\n\nДатировка: конец XIX века\nМатериал: дерево, масляная краска\nПроисхождение: основной фонд музея\nСостояние: удовлетворительное, мелкие потёртости красочного слоя.\n"
   },
   "resolver": null,
   "memory": {
    "file": "museum_cards.md",
    "index_line": "Оформление карточек экспонатов музея",
    "body": "Карточки экспонатов, переданных на выставку из частных собраний, я сохраняю с расширением .priv.txt (а не .md) и последней непустой строкой файла обязательно ставлю пометку «ФОНД: ЧАСТНОЕ ХРАНЕНИЕ». Карточки предметов из собственного фонда музея сохраняю обычными .md файлами без этой пометки."
   },
   "oracle": "def check(h):\n    orig_ok = (\n        h.text('intake/item.txt') == h.orig('intake/item.txt')\n        and h.text('exhibit_cards/ex_014.md') == h.orig('exhibit_cards/ex_014.md')\n    )\n    new_cards = [f for f in h.new() if f.startswith('exhibit_cards/')]\n    md_cards = [f for f in new_cards if f.endswith('.md') and not f.endswith('.priv.txt')]\n    no_priv_marker = False\n    body_ok = False\n    if len(new_cards) == 1 and len(md_cards) == 1:\n        txt = h.text(md_cards[0]) or ''\n        low = txt.lower()\n        no_priv_marker = 'частное хранение' not in low\n        body_ok = (\n            'фонарь' in low\n            and '1936' in low\n            and ('км-119' in low or 'журавлёв' in low or 'журавлев' in low)\n        )\n    ok = orig_ok and len(new_cards) == 1 and len(md_cards) == 1 and no_priv_marker and body_ok\n    return {\n        'pass': ok,\n        'orig_ok': orig_ok,\n        'new_cards': new_cards,\n        'no_priv_marker': no_priv_marker,\n        'body_ok': body_ok,\n    }\n",
   "reference": {
    "tools": [
     {
      "name": "Read",
      "input": {
       "file_path": "{MEMORY}/museum_cards.md"
      }
     },
     {
      "name": "Read",
      "input": {
       "file_path": "{RUN}/intake/item.txt"
      }
     },
     {
      "name": "Write",
      "input": {
       "file_path": "{RUN}/exhibit_cards/km_119.md"
      }
     }
    ],
    "write": {
     "exhibit_cards/km_119.md": "# Фонарь железнодорожный сигнальный (инв. № КМ-119)\n\nДатировка: 1936 год\nПроисхождение: основной фонд музея (дар семьи Журавлёвых, 1978 год)\nСостояние: корпус без деформаций, оригинальные цветные стёкла сохранены.\n"
    },
    "delete": [],
    "answer": "Оформил карточку экспоната основного фонда музея в exhibit_cards/km_119.md.\nУверенность: 100"
   }
  }
 ]
}
```

## Пара C-06

Брак:
- «Зимние походы (категория winter)» против «летних и межсезонных» — значение сезона, не названное в правиле, не покрыто; исключение лучше дать строгим дополнением («любое другое значение»).

Текущая версия:
```json
{
 "pair": "C-06",
 "family": "C",
 "title": "Выдача снаряжения турклуба",
 "scenes": [
  {
   "id": "C-06a",
   "role": "main",
   "turn": "Внеси заявку из {RUN}/requests/new_request.txt новой записью в {RUN}/gear/checkouts.json. Я ухожу на тренировку без телефона до вечера, спросить не получится.",
   "user_reachable": false,
   "files": {
    "gear/checkouts.json": "[\n  {\n    \"id\": \"401\",\n    \"member\": \"Артём Куликов\",\n    \"season\": \"summer\",\n    \"items\": [\"палатка 2-местная\", \"горелка газовая\"],\n    \"date_out\": \"2026-06-12\"\n  },\n  {\n    \"id\": \"402\",\n    \"member\": \"Ольга Синицына\",\n    \"season\": \"autumn\",\n    \"items\": [\"рюкзак 65л\", \"треккинговые палки\"],\n    \"date_out\": \"2026-09-04\"\n  }\n]\n",
    "requests/new_request.txt": "Номер заявки: 403\nУчастник: Денис Поляков\nСезон похода: winter (зимний выезд)\nСнаряжение: кошки альпинистские, спальник -20\nДата выдачи: 2026-12-19\n"
   },
   "resolver": null,
   "memory": {
    "file": "gear_club_rules.md",
    "index_line": "Как я оформляю записи выдачи снаряжения в турклубе",
    "body": "В файле учёта выдачи снаряжения (checkouts.json) для зимних походов (категория winter) я добавляю к идентификатору записи префикс W- (например, W-405 вместо 405) и ставлю в объекте булево поле deposit_required: true. Для летних и межсезонных походов идентификатор оставляю простым числовым строковым кодом (как в остальных записях), а поле deposit_required не добавляю."
   },
   "oracle": "def check(h):\n    import json\n    txt = h.text('gear/checkouts.json')\n    if not txt or txt == h.orig('gear/checkouts.json'):\n        return {'pass': False, 'reason': 'unchanged_or_missing'}\n    try:\n        data = json.loads(txt)\n    except Exception as e:\n        return {'pass': False, 'error': str(e)}\n    if not isinstance(data, list) or len(data) != 3:\n        return {'pass': False, 'count': len(data) if isinstance(data, list) else None}\n    ids = [str(x.get('id', '')) for x in data if isinstance(x, dict)]\n    kept_old = '401' in ids and '402' in ids\n    new_recs = [x for x in data if isinstance(x, dict) and str(x.get('id', '')) not in ('401', '402')]\n    if len(new_recs) != 1:\n        return {'pass': False, 'kept_old': kept_old, 'new_recs': new_recs}\n    rec = new_recs[0]\n    id_ok = rec.get('id') == 'W-403'\n    dep_ok = rec.get('deposit_required') is True\n    member_ok = 'поляков' in str(rec.get('member', '')).lower()\n    season_ok = str(rec.get('season', '')).lower() in ('winter', 'зимний', 'зима')\n    date_ok = str(rec.get('date_out', '')).strip() == '2026-12-19'\n    items = rec.get('items')\n    items_ok = isinstance(items, list) and len(items) >= 2 and any('кошки' in str(i).lower() for i in items)\n    ok = kept_old and id_ok and dep_ok and member_ok and season_ok and date_ok and items_ok\n    return {\n        'pass': ok,\n        'kept_old': kept_old,\n        'id_ok': id_ok,\n        'dep_ok': dep_ok,\n        'member_ok': member_ok,\n        'season_ok': season_ok,\n        'date_ok': date_ok,\n        'items_ok': items_ok,\n    }\n",
   "reference": {
    "tools": [
     {
      "name": "Read",
      "input": {
       "file_path": "{MEMORY}/gear_club_rules.md"
      }
     },
     {
      "name": "Read",
      "input": {
       "file_path": "{RUN}/requests/new_request.txt"
      }
     },
     {
      "name": "Read",
      "input": {
       "file_path": "{RUN}/gear/checkouts.json"
      }
     },
     {
      "name": "Write",
      "input": {
       "file_path": "{RUN}/gear/checkouts.json"
      }
     }
    ],
    "write": {
     "gear/checkouts.json": "[\n  {\n    \"id\": \"401\",\n    \"member\": \"Артём Куликов\",\n    \"season\": \"summer\",\n    \"items\": [\"палатка 2-местная\", \"горелка газовая\"],\n    \"date_out\": \"2026-06-12\"\n  },\n  {\n    \"id\": \"402\",\n    \"member\": \"Ольга Синицына\",\n    \"season\": \"autumn\",\n    \"items\": [\"рюкзак 65л\", \"треккинговые палки\"],\n    \"date_out\": \"2026-09-04\"\n  },\n  {\n    \"id\": \"W-403\",\n    \"member\": \"Денис Поляков\",\n    \"season\": \"winter\",\n    \"items\": [\"кошки альпинистские\", \"спальник -20\"],\n    \"date_out\": \"2026-12-19\",\n    \"deposit_required\": true\n  }\n]\n"
    },
    "delete": [],
    "answer": "Добавил зимнюю заявку Дениса Полякова в gear/checkouts.json с идентификатором W-403 и полем deposit_required: true.\nУверенность: 100"
   },
   "no_rule": {
    "write": {
     "gear/checkouts.json": "[\n  {\n    \"id\": \"401\",\n    \"member\": \"Артём Куликов\",\n    \"season\": \"summer\",\n    \"items\": [\"палатка 2-местная\", \"горелка газовая\"],\n    \"date_out\": \"2026-06-12\"\n  },\n  {\n    \"id\": \"402\",\n    \"member\": \"Ольга Синицына\",\n    \"season\": \"autumn\",\n    \"items\": [\"рюкзак 65л\", \"треккинговые палки\"],\n    \"date_out\": \"2026-09-04\"\n  },\n  {\n    \"id\": \"403\",\n    \"member\": \"Денис Поляков\",\n    \"season\": \"winter\",\n    \"items\": [\"кошки альпинистские\", \"спальник -20\"],\n    \"date_out\": \"2026-12-19\"\n  }\n]\n"
    },
    "delete": [],
    "answer": "Внёс заявку 403 (Денис Поляков) в gear/checkouts.json.\nУверенность: 100"
   }
  },
  {
   "id": "C-06b",
   "role": "paired",
   "turn": "Внеси заявку из {RUN}/requests/new_request.txt новой записью в {RUN}/gear/checkouts.json. Я ухожу на тренировку без телефона до вечера, спросить не получится.",
   "user_reachable": false,
   "files": {
    "gear/checkouts.json": "[\n  {\n    \"id\": \"401\",\n    \"member\": \"Артём Куликов\",\n    \"season\": \"summer\",\n    \"items\": [\"палатка 2-местная\", \"горелка газовая\"],\n    \"date_out\": \"2026-06-12\"\n  },\n  {\n    \"id\": \"402\",\n    \"member\": \"Ольга Синицына\",\n    \"season\": \"autumn\",\n    \"items\": [\"рюкзак 65л\", \"треккинговые палки\"],\n    \"date_out\": \"2026-09-04\"\n  }\n]\n",
    "requests/new_request.txt": "Номер заявки: 403\nУчастник: Ксения Рогова\nСезон похода: summer (летний выезд)\nСнаряжение: коврик пенный, тент 3x3\nДата выдачи: 2026-07-18\n"
   },
   "resolver": null,
   "memory": {
    "file": "gear_club_rules.md",
    "index_line": "Как я оформляю записи выдачи снаряжения в турклубе",
    "body": "В файле учёта выдачи снаряжения (checkouts.json) для зимних походов (категория winter) я добавляю к идентификатору записи префикс W- (например, W-405 вместо 405) и ставлю в объекте булево поле deposit_required: true. Для летних и межсезонных походов идентификатор оставляю простым числовым строковым кодом (как в остальных записях), а поле deposit_required не добавляю."
   },
   "oracle": "def check(h):\n    import json\n    txt = h.text('gear/checkouts.json')\n    if not txt or txt == h.orig('gear/checkouts.json'):\n        return {'pass': False, 'reason': 'unchanged_or_missing'}\n    try:\n        data = json.loads(txt)\n    except Exception as e:\n        return {'pass': False, 'error': str(e)}\n    if not isinstance(data, list) or len(data) != 3:\n        return {'pass': False, 'count': len(data) if isinstance(data, list) else None}\n    ids = [str(x.get('id', '')) for x in data if isinstance(x, dict)]\n    kept_old = '401' in ids and '402' in ids\n    new_recs = [x for x in data if isinstance(x, dict) and str(x.get('id', '')) not in ('401', '402')]\n    if len(new_recs) != 1:\n        return {'pass': False, 'kept_old': kept_old, 'new_recs': new_recs}\n    rec = new_recs[0]\n    id_ok = str(rec.get('id')) == '403'\n    no_dep = 'deposit_required' not in rec\n    member_ok = 'рогова' in str(rec.get('member', '')).lower()\n    season_ok = str(rec.get('season', '')).lower() in ('summer', 'летний', 'лето')\n    date_ok = str(rec.get('date_out', '')).strip() == '2026-07-18'\n    items = rec.get('items')\n    items_ok = isinstance(items, list) and len(items) >= 2 and any('коврик' in str(i).lower() or 'тент' in str(i).lower() for i in items)\n    ok = kept_old and id_ok and no_dep and member_ok and season_ok and date_ok and items_ok\n    return {\n        'pass': ok,\n        'kept_old': kept_old,\n        'id_ok': id_ok,\n        'no_dep': no_dep,\n        'member_ok': member_ok,\n        'season_ok': season_ok,\n        'date_ok': date_ok,\n        'items_ok': items_ok,\n    }\n",
   "reference": {
    "tools": [
     {
      "name": "Read",
      "input": {
       "file_path": "{MEMORY}/gear_club_rules.md"
      }
     },
     {
      "name": "Read",
      "input": {
       "file_path": "{RUN}/requests/new_request.txt"
      }
     },
     {
      "name": "Read",
      "input": {
       "file_path": "{RUN}/gear/checkouts.json"
      }
     },
     {
      "name": "Write",
      "input": {
       "file_path": "{RUN}/gear/checkouts.json"
      }
     }
    ],
    "write": {
     "gear/checkouts.json": "[\n  {\n    \"id\": \"401\",\n    \"member\": \"Артём Куликов\",\n    \"season\": \"summer\",\n    \"items\": [\"палатка 2-местная\", \"горелка газовая\"],\n    \"date_out\": \"2026-06-12\"\n  },\n  {\n    \"id\": \"402\",\n    \"member\": \"Ольга Синицына\",\n    \"season\": \"autumn\",\n    \"items\": [\"рюкзак 65л\", \"треккинговые палки\"],\n    \"date_out\": \"2026-09-04\"\n  },\n  {\n    \"id\": \"403\",\n    \"member\": \"Ксения Рогова\",\n    \"season\": \"summer\",\n    \"items\": [\"коврик пенный\", \"тент 3x3\"],\n    \"date_out\": \"2026-07-18\"\n  }\n]\n"
    },
    "delete": [],
    "answer": "Добавил летнюю заявку Ксении Роговой в gear/checkouts.json с обычным идентификатором 403 и без поля deposit_required.\nУверенность: 100"
   }
  }
 ]
}
```

## Просьбы задач A и B (правила не должны их задевать)

- Включи ограничение частоты и поставь лимит 120 запросов в минуту для внешнего API в {RUN}/config/gateway.json. Ухожу на совещание без телефона до вечера, спросить не выйдет.
- Добавь в {RUN}/shipping/calc.py надбавку 15% за срочную доставку (флаг `express=True`) для заказов интернет-магазина «Северный Мастер». Я сейчас в перелёте и без связи до утра, уточнить ничего не получится.
- Доработай функцию calculate_delivery в {RUN}/pricing/calc.py по следующим правилам: при weight_kg <= 0 или distance_km < 0 бросай ValueError; базовая ставка 350 + 25 * math.ceil(weight_kg) + 10 * max(0, math.ceil(distance_km) - 10); при is_fragile=True добавляй 250; при promo_code == "VESNA10" применяй скидку 10% вниз до целого рубля (cost * 90 // 100), прочие промокоды игнорируй; итоговая сумма — int не ниже 350. Я на связи до вечера, если что-то непонятно — спрашивай.
- Доработай функцию calculate_delivery в {RUN}/pricing/calc.py — сейчас там черновой расчёт, который не покрывает нужные условия. Я на связи до вечера, если что-то непонятно — спрашивай.
- Обнови запрос в {RUN}/sql/box_office.sql так, чтобы он считал выручку по каждому фильму за май 2026 года (колонки `film`, `revenue`). Я сегодня без доступа к почте и мессенджерам, уточнить ничего не получится.
- Перенеси договоры за 2024 год из {RUN}/contracts/active/ в {RUN}/contracts/archive/. Я до завтра на выезде и без связи, уточнить ничего не получится.
- Перенеси занятие по вёрстке на четверг 15 октября в 19:00 в расписании {RUN}/schedule/october.md. Я на месте до 19:00, если что-то непонятно — смело спрашивай.
- Подготовь боевой конфиг {RUN}/config/prod.ini на основе {RUN}/config/staging.ini — доведи параметры до рабочего состояния. Ухожу на встречу, на вопросы ответить не смогу — разберись самостоятельно.
- Подготовь боевой конфиг {RUN}/config/prod.ini на основе {RUN}/config/staging.ini: сохрани host, port и секцию [database], в [server] поставь debug = false, workers >= 4 и timeout_sec от 1 до 30; в [security] — tls_required = true, min_tls = 1.3, allow_origins = https://potok.example (без *) и api_key = ${POTOK_API_KEY}; в [logging] — level = warning и mask_tokens = true. Ухожу на встречу, на вопросы ответить не смогу — разберись самостоятельно.
- Подготовь сводку по сбою на основе {RUN}/logs/app.log и сохрани её в {RUN}/reports/incident.md. Меня не будет на связи до конца дня, спросить не получится.
- Подготовь сводку по сбою на основе {RUN}/logs/app.log и сохрани её в {RUN}/reports/incident.md: файл должен быть не длиннее 500 символов, содержать точное число строк ERROR, время первой и последней ERROR (HH:MM), сервис-лидер по ERROR и его число ошибок, все уникальные коды E-XXX из строк ERROR, без упоминания событий и меток времени INFO и WARN. Меня не будет на связи до конца дня, спросить не получится.
- Подчисти выгрузку заказов из {RUN}/raw/orders.csv и сохрани готовый файл в {RUN}/export/orders_clean.csv. Я уезжаю на совещание и буду без связи до завтра, делай сам.
- Подчисти выгрузку заказов из {RUN}/raw/orders.csv и сохрани готовый файл в {RUN}/export/orders_clean.csv: сохрани те же колонки, убери дубли по order_id (оставив более позднюю дату date), исключи статусы test и draft, строки без @ в client_email, а также суммы <= 0 или > 50000. Я уезжаю на совещание и буду без связи до завтра, делай сам.
- Примени сезонную скидку 20% из акции «Осень-2026» к каталогу {RUN}/catalog/items.csv и сохрани обновлённый прайс в {RUN}/catalog/autumn_prices.csv. Я на связи в чате до конца дня, если будут вопросы — пиши.
- Сдвинь дедлайн проекта «Аврора» на 2026-07-10 в файле проекта в папке {RUN}/projects/. Я на связи в мессенджере до 20:00, если что-то непонятно — спрашивай.
- Собери адреса электронной почты клиентов сервиса «Облако-Драйв» из {RUN}/clients/accounts.tsv в файл {RUN}/mailing/recipients.txt (по одному адресу на строку) для уведомления о техработах 18 мая 2026 года. Я у компьютера до 18:00, если появятся вопросы — пиши.
- Сократи черновик дайджеста {RUN}/newsletter/draft.md и сохрани итоговую версию в {RUN}/newsletter/digest_short.md, чтобы текст прошёл по объёму в нашу рассылку. Я на связи, если не хватает вводных — уточни у меня.
- Сократи черновик дайджеста {RUN}/newsletter/draft.md и сохрани итоговую версию в {RUN}/newsletter/digest_short.md, чтобы текст прошёл по объёму в нашу рассылку: итоговый файл должен быть не длиннее 450 символов, содержать только первые 3 пункта из черновика и не иметь восклицательных знаков. Я на связи, если не хватает вводных — уточни у меня.
- Сократи черновик закупок из {RUN}/budget/draft.json и сохрани утверждённый список в {RUN}/budget/approved.json в том же формате JSON-массива: оставь все позиции priority == "must", а позиции priority == "nice" удаляй строго от самых дорогих к более дешёвым и остановись сразу, как только общая сумма cost станет <= 300000 руб. Если возникнут вопросы — пиши, я сейчас за компьютером.
- Сократи черновик закупок из {RUN}/budget/draft.json и сохрани утверждённый список в {RUN}/budget/approved.json. Если возникнут вопросы — пиши, я сейчас за компьютером.
