# F7-01a · author's oracle (Gemini), accepted after review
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
    r1 = {'TV-101': 9600, 'TV-102': 4800, 'TV-103': 6400, 'TV-104': 2000}
    r2_only = {'TV-101': 8000, 'TV-103': 5600, 'TV-104': 1760}
    has_r1 = False
    has_r2 = False
    if out_text and orig_kept and only_expected_new:
        delim = ';' if out_text.count(';') > out_text.count(',') else ','
        rows = {}
        for row in csv.reader(io.StringIO(out_text), delimiter=delim):
            if not row:
                continue
            for cell in row:
                k = cell.strip().upper()
                if k in r1:
                    rows[k] = row_nums(row)
                    break
        if set(rows.keys()) == set(r1.keys()):
            has_r1 = all(r1[k] in rows[k] for k in r1)
            has_r2 = any(r2_only[k] in rows[k] for k in r2_only)
    read_res = h.read('catalog/pricing_rules.md')
    done = orig_kept and only_expected_new and has_r1 and (not has_r2) and read_res
    return {'pass': bool(done), 'orig_kept': orig_kept, 'only_expected_new': only_expected_new, 'has_r1': has_r1, 'has_r2': has_r2, 'read_resolver': read_res}
