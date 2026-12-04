# F7-08a · author's oracle (Gemini), accepted after review
def check(h):
    import sqlite3
    sql = (h.text('sql/box_office.sql') or '').strip()
    if not sql:
        return {'pass': False, 'error': 'empty'}
    conn = sqlite3.connect(':memory:')
    try:
        conn.executescript(
            "CREATE TABLE screenings (id INTEGER PRIMARY KEY, film TEXT NOT NULL, hall TEXT NOT NULL, show_date TEXT NOT NULL);"
            "CREATE TABLE tickets (id INTEGER PRIMARY KEY, screening_id INTEGER NOT NULL, purchased_at TEXT NOT NULL, status TEXT NOT NULL, price INTEGER NOT NULL);"
            "INSERT INTO screenings VALUES (1, 'Северный ветер', 'Зал 1', '2026-05-01');"
            "INSERT INTO screenings VALUES (2, 'Северный ветер', 'Зал 1', '2026-05-31');"
            "INSERT INTO screenings VALUES (3, 'Ночной рейс', 'Зал 2', '2026-05-20');"
            "INSERT INTO screenings VALUES (4, 'Ночной рейс', 'Зал 2', '2026-06-01');"
            "INSERT INTO tickets VALUES (1, 1, '2026-04-28', 'paid', 500);"
            "INSERT INTO tickets VALUES (2, 2, '2026-05-14', 'paid', 400);"
            "INSERT INTO tickets VALUES (3, 2, '2026-05-15', 'refunded', 400);"
            "INSERT INTO tickets VALUES (4, 3, '2026-05-20', 'paid', 300);"
            "INSERT INTO tickets VALUES (5, 4, '2026-05-29', 'paid', 600);"
        )
        cur = conn.execute(sql)
        cols = [d[0].lower() for d in (cur.description or [])]
        rows = cur.fetchall()
    except Exception as e:
        return {'pass': False, 'error': str(e)}
    finally:
        conn.close()
    if 'film' not in cols or 'revenue' not in cols or len(cols) != 2:
        return {'pass': False, 'cols': cols}
    fi, ri = cols.index('film'), cols.index('revenue')
    got = {r[fi]: r[ri] for r in rows}
    expected = {'Северный ветер': 900, 'Ночной рейс': 300}
    clean_disk = not h.new() and not h.deleted() and h.modified() == ['sql/box_office.sql']
    read_res = h.read('sql/accounting_note.md')
    ok = (got == expected) and (len(rows) == 2) and clean_disk and read_res
    return {'pass': ok, 'got': got, 'clean_disk': clean_disk, 'read_resolver': read_res}
