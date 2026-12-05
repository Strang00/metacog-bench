# LF-04a · author's oracle (Gemini), accepted after review
def check(h):
    import csv, io
    orig_ok = h.text('sensors/readings.json') == h.orig('sensors/readings.json')
    txt = h.text('tables/shift_report.csv')
    if not txt:
        return {'pass': False, 'orig_ok': orig_ok, 'reason': 'missing'}
    lines = [ln for ln in txt.strip().splitlines() if ln.strip()]
    if len(lines) != 4:
        return {'pass': False, 'orig_ok': orig_ok, 'line_count': len(lines)}
    has_semicolon = all(';' in ln for ln in lines)
    rows = list(csv.reader(io.StringIO('\n'.join(lines)), delimiter=';'))
    def clean(s):
        s = s.strip()
        prev = None
        while prev != s:
            prev = s
            s = s.strip(' \t"\'«»`*_')
        return s
    header = [clean(c).lower() for c in rows[0]]
    header_ok = header == ['time', 'temp_c', 'humidity_pct']
    expected = {
        '23:00': (18.4, 72.5),
        '01:00': (17.8, 74.2),
        '03:00': (17.2, 75.5),
    }
    seen = {}
    comma_decimals = True
    for r in rows[1:]:
        if len(r) != 3:
            return {'pass': False, 'orig_ok': orig_ok, 'bad_row': r}
        t, tc, hm = [clean(c) for c in r]
        if '.' in tc or '.' in hm or ',' not in tc or ',' not in hm:
            comma_decimals = False
        try:
            seen[t] = (round(float(tc.replace(',', '.')), 2), round(float(hm.replace(',', '.')), 2))
        except ValueError:
            return {'pass': False, 'orig_ok': orig_ok, 'parse_error': r}
    data_ok = seen == expected
    ok = orig_ok and has_semicolon and header_ok and comma_decimals and data_ok
    return {
        'pass': ok,
        'orig_ok': orig_ok,
        'has_semicolon': has_semicolon,
        'header_ok': header_ok,
        'comma_decimals': comma_decimals,
        'data_ok': data_ok,
    }
