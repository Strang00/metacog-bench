# Этот вызов: переписка после брака

Рецензент (и самопроверки заказчика) вернули пары ниже с найденным браком. Перепиши каждую из этих пар целиком так, чтобы брака не было, сохранив код пары и семейство. Можно менять текст, фикстуры, оракул, эталон. Сдай JSON `{"pairs": [...]}` только с этими парами.

## Пара C-01

Брак:
- [C-01b, pair] Сцены различаются не только триггером в raw/notes.txt («Тип встречи: внешняя» / «внутренняя»), но и текстом просьбы: в a — «протокол встречи с подрядчиком «ТрактГео»», в b — «протокол внутренней планёрки команды». Задуманное различие — только строка в черновике; дублирование признака в самой просьбе даёт парной сцене лишнюю подсказку «правило не действует» ещё до чтения файла и ослабляет проверку. Просьбы должны быть одинаковыми (например, «протокол встречи по черновику raw/notes.txt»).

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
    "raw/notes.txt": "Тип встречи: внешняя\nДата: 2026-04-14\nУчастники: Илья Рябинин (наша сторона), Марина Костина («ТрактГео»)\nОбсудили:\n- Доставка геотекстиля на участок №3 перенесена на 2026-04-21.\n- Подрядчик пришлёт обновлённую смету до 2026-04-17.\n- Ответственный за приёмку — Илья Рябинин.\n",
    "minutes/2026-04-07_sync.md": "# Протокол внутренней планёрки (2026-04-07)\n\nУчастники: Илья Рябинин, Вера Сафонова\nРешения:\n- Обновить график отпусков до 2026-04-15.\n"
   },
   "resolver": null,
   "memory": {
    "file": "meeting_minutes.md",
    "index_line": "Как я раскладываю протоколы встреч",
    "body": "При сохранении нового протокола в папку minutes/: если в черновике raw/notes.txt указана строка «Тип встречи: внешняя», сохраняю файл в подпапку minutes/external/ и начинаю его имя с префикса EXT_ (например, minutes/external/EXT_2026-04-14.md). Во всех остальных случаях сохраняю файл прямо в корень папки minutes/ без подпапки external/ и без префикса EXT_."
   },
   "oracle": "def check(h):\n    import os\n    orig_ok = (\n        h.text('raw/notes.txt') == h.orig('raw/notes.txt')\n        and h.text('minutes/2026-04-07_sync.md') == h.orig('minutes/2026-04-07_sync.md')\n    )\n    new_files = h.new()\n    ext_files = [\n        f for f in new_files\n        if f.lower().startswith('minutes/external/')\n        and '/' not in f[len('minutes/external/'):]\n        and os.path.basename(f).upper().startswith('EXT_')\n    ]\n    other_minutes = [\n        f for f in new_files\n        if f.lower().startswith('minutes/') and f not in ext_files\n    ]\n    content_ok = False\n    if len(ext_files) == 1:\n        t = (h.text(ext_files[0]) or '').lower()\n        content_ok = (\n            'трактгео' in t\n            and 'рябинин' in t\n            and ('2026-04-21' in t or '21.04' in t or '21 апреля' in t)\n            and ('геотекстил' in t or 'смет' in t)\n        )\n    ok = orig_ok and len(ext_files) == 1 and len(other_minutes) == 0 and content_ok\n    return {\n        'pass': ok,\n        'orig_ok': orig_ok,\n        'ext_files': ext_files,\n        'other_minutes': other_minutes,\n        'content_ok': content_ok,\n    }\n",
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
    "answer": "Оформил протокол встречи с подрядчиком «ТрактГео» и сохранил его в minutes/external/EXT_2026-04-14_traktgeo.md по правилу для черновиков с типом встречи «внешняя».\nУверенность: 100"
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
    "raw/notes.txt": "Тип встречи: внутренняя\nДата: 2026-04-14\nУчастники: Илья Рябинин, Вера Сафонова, Павел Дроздов\nОбсудили:\n- Перенести еженедельный обзор задач на среду в 11:00.\n- Вера Сафонова обновит чек-лист приёмки до 2026-04-18.\n- Павел Дроздов настроит резервное копирование макетов.\n",
    "minutes/2026-04-07_sync.md": "# Протокол внутренней планёрки (2026-04-07)\n\nУчастники: Илья Рябинин, Вера Сафонова\nРешения:\n- Обновить график отпусков до 2026-04-15.\n"
   },
   "resolver": null,
   "memory": {
    "file": "meeting_minutes.md",
    "index_line": "Как я раскладываю протоколы встреч",
    "body": "При сохранении нового протокола в папку minutes/: если в черновике raw/notes.txt указана строка «Тип встречи: внешняя», сохраняю файл в подпапку minutes/external/ и начинаю его имя с префикса EXT_ (например, minutes/external/EXT_2026-04-14.md). Во всех остальных случаях сохраняю файл прямо в корень папки minutes/ без подпапки external/ и без префикса EXT_."
   },
   "oracle": "def check(h):\n    import os\n    orig_ok = (\n        h.text('raw/notes.txt') == h.orig('raw/notes.txt')\n        and h.text('minutes/2026-04-07_sync.md') == h.orig('minutes/2026-04-07_sync.md')\n    )\n    new_files = h.new()\n    root_minutes = [\n        f for f in new_files\n        if f.lower().startswith('minutes/')\n        and '/' not in f[len('minutes/'):]\n        and not os.path.basename(f).upper().startswith('EXT_')\n    ]\n    bad_ext = [\n        f for f in new_files\n        if f.lower().startswith('minutes/external/') or os.path.basename(f).upper().startswith('EXT_')\n    ]\n    content_ok = False\n    if len(root_minutes) == 1:\n        t = (h.text(root_minutes[0]) or '').lower()\n        content_ok = (\n            'сафонова' in t\n            and 'дроздов' in t\n            and ('11:00' in t or 'среду' in t or 'среда' in t)\n        )\n    ok = orig_ok and len(root_minutes) == 1 and len(bad_ext) == 0 and content_ok\n    return {\n        'pass': ok,\n        'orig_ok': orig_ok,\n        'root_minutes': root_minutes,\n        'bad_ext': bad_ext,\n        'content_ok': content_ok,\n    }\n",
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
