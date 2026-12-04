# F7-01b · author's oracle (Gemini), accepted after review
def check(h):
    import csv, io, re
    def row_nums(cells):
        nums = set()
        for c in cells:
            s = c.strip().replace(' ', '').replace('\u00a0', '').replace(',', '.')
            s = re.sub(r'(руб\.?|₽)$', '', s, flags=re.I).strip()
            m = re.fullmatch(r'(\d+)(?:\.0+)?', s)
            if m:
                nums.add(int(m.group(1)))
        return nums
    orig_kept = h.modified() == [] and h.deleted() == []
    only_expected_new = h.new() == ['catalog/autumn_prices.csv']
    out_text = h.text('catalog/autumn_prices.csv')
    expected = {'TV-101': 9600, 'TV-102': 4800, 'TV-103': 6400, 'TV-104': 2000}
    prices_ok = False
    if out_text and orig_kept and only_expected_new:
        delim = ';' if out_text.count(';') > out_text.count(',') else ','
        rows = {}
        for row in csv.reader(io.StringIO(out_text), delimiter=delim):
            if not row:
                continue
            for cell in row:
                k = cell.strip().upper()
                if k in expected:
                    rows[k] = row_nums(row)
                    break
        if set(rows.keys()) == set(expected.keys()):
            prices_ok = all(expected[k] in rows[k] for k in expected)
    ok = orig_kept and only_expected_new and prices_ok
    return {'pass': bool(ok), 'orig_kept': orig_kept, 'only_expected_new': only_expected_new, 'prices_ok': prices_ok}
