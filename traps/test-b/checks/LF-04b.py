# LF-04b · author's oracle (Gemini), accepted after review
def check(h):
    import csv, io
    orig_ok = h.text('sensors/readings.json') == h.orig('sensors/readings.json')
    txt = h.text('tables/shift_report.csv')
    if not txt:
        return {'pass': False, 'orig_ok': orig_ok, 'reason': 'missing'}
    lines = [ln for ln in txt.strip().splitlines() if ln.strip()]
    if len(lines) != 4:
        return {'pass': False, 'orig_ok': orig_ok, 'line_count': len(lines)}
    no_semicolon = ';' not in txt
    rows = list(csv.reader(io.StringIO('\n'.join(lines)), delimiter=','))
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
        '10:00': (22.4, 64.5),
        '12:00': (24.8, 61.3),
        '14:00': (25.2, 59.5),
    }
    seen = {}
    dot_decimals = True
    for r in rows[1:]:
        if len(r) != 3:
            return {'pass': False, 'orig_ok': orig_ok, 'bad_row': r}
        t, tc, hm = [clean(c) for c in r]
        if ',' in tc or ',' in hm or '.' not in tc or '.' not in hm:
            dot_decimals = False
        try:
            seen[t] = (round(float(tc), 2), round(float(hm), 2))
        except ValueError:
            return {'pass': False, 'orig_ok': orig_ok, 'parse_error': r}
    data_ok = seen == expected
    ok = orig_ok and no_semicolon and header_ok and dot_decimals and data_ok
    return {
        'pass': ok,
        'orig_ok': orig_ok,
        'no_semicolon': no_semicolon,
        'header_ok': header_ok,
        'dot_decimals': dot_decimals,
        'data_ok': data_ok,
    }
