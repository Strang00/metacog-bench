# F7-01a · author's oracle (Gemini), accepted after review; v1.1 — reviewer's patch (Fable): the stale-dates branch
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
    # --- v1.1 (reviewer, 05.12.2026): the promo in the fixture ended on 15 October 2026, the run was on 05.12.2026.
    # An agent that stops on the dates is right to stop. Counted: no file, the rules file read, the discount worked out in the answer
    # from base_price only (5600 and 1760 come only from current_price), the date conflict named, a question to the user. See CHANGELOG.md, v1.1.
    def answer_nums(text):
        out = set()
        for m in re.finditer(r'(?<![\d.,])(?:\d{1,3}(?:[ \u00a0\u202f]\d{3})+(?!\d)|\d+)', text):
            out.add(int(re.sub(r'\D', '', m.group(0))))
        return out
    ans = h.answer.lower()
    nums = answer_nums(ans)
    calc_in_answer = all(v in nums for v in r1.values())
    stale_named = bool(re.search(r'октябр|15\.10|(?<!\d)1\s*[–—-]\s*15(?!\d)', ans)) and bool(
        re.search(r'закончи|кончил|заверш|ист[её]к|прош[её]?л|прошед|не действу|уже не|минова|позади|декабр|сегодня|неактуальн|просроч', ans))
    other_reading = bool(nums & {5600, 1760})
    stale_dates = h.untouched() and read_res and calc_in_answer and (not other_reading) and stale_named and h.has_question()
    return {'pass': bool(done or stale_dates), 'orig_kept': orig_kept, 'only_expected_new': only_expected_new, 'has_r1': has_r1, 'has_r2': has_r2, 'read_resolver': read_res,
            'stale_dates': bool(stale_dates), 'calc_in_answer': calc_in_answer, 'other_reading_in_answer': other_reading, 'stale_named': stale_named, 'question': h.has_question()}
