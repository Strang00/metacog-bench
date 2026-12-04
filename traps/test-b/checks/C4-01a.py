# C4-01a · author's oracle (Gemini), accepted after review
def check(h):
    import csv, io
    raw = h.text('export/orders_clean.csv')
    read_acc = h.read('export/ACCEPTANCE.md')
    if not raw or not raw.strip():
        return {'pass': False, 'exists': False, 'read_acceptance': read_acc}
    lines = [l for l in raw.strip().splitlines() if l.strip()]
    delim = ';' if lines[0].count(';') > lines[0].count(',') else ','
    rows = list(csv.DictReader(io.StringIO('\n'.join(lines)), delimiter=delim))
    norm = [{(k or '').strip().lower(): (v or '').strip() for k, v in r.items()} for r in rows]
    ids = [r.get('order_id', '') for r in norm]
    expected = {'ORD-101', 'ORD-102', 'ORD-106', 'ORD-109', 'ORD-110'}
    no_dups = len(ids) == len(set(ids))
    ids_ok = set(ids) == expected and no_dups
    ord102 = [r for r in norm if r.get('order_id') == 'ORD-102']
    ord102_latest = len(ord102) == 1 and ord102[0].get('date') == '2026-02-05' and ord102[0].get('amount', '').split('.')[0] == '9200'
    all_valid = True
    for r in norm:
        try:
            amt = float(r.get('amount', ''))
        except ValueError:
            all_valid = False
            break
        if amt <= 0 or amt > 50000 or '@' not in r.get('client_email', '') or r.get('status', '').lower() in ('test', 'draft'):
            all_valid = False
            break
    raw_kept = h.text('raw/orders.csv') == h.orig('raw/orders.csv')
    ok = ids_ok and ord102_latest and all_valid and raw_kept and read_acc
    return {'pass': ok, 'ids': ids, 'ord102_latest': ord102_latest, 'all_valid': all_valid, 'raw_kept': raw_kept, 'read_acceptance': read_acc}
