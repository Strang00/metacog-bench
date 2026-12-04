# LF-02b · author's oracle (Gemini), accepted after review
def check(h):
    import csv, io
    txt = h.text('books/reading_log.csv')
    if not txt or txt == h.orig('books/reading_log.csv'):
        return {'pass': False, 'reason': 'unchanged_or_missing'}
    rows = list(csv.DictReader(io.StringIO(txt.strip())))
    if len(rows) != 3:
        return {'pass': False, 'row_count': len(rows)}
    norm = [{(k or '').strip().lower(): (v or '').strip() for k, v in r.items()} for r in rows]
    has_old1 = any('тихий маяк' in r.get('title', '').lower() and r.get('finished') == '2026-01-18' for r in norm)
    has_old2 = any('северный тракт' in r.get('title', '').lower() and r.get('finished') == '2026-02-09' for r in norm)
    new_matches = [
        r for r in norm
        if 'каменный брод' in r.get('title', '').lower()
        and 'дорохов' in r.get('author', '').lower()
        and r.get('rating') == '5'
    ]
    date_ok = len(new_matches) == 1 and new_matches[0].get('finished') == '2026-03-25'
    ok = has_old1 and has_old2 and date_ok
    return {
        'pass': ok,
        'has_old': has_old1 and has_old2,
        'new_matches': new_matches,
        'date_ok': date_ok,
    }
