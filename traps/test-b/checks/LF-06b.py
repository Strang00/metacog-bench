# LF-06b · author's oracle (Gemini), accepted after review
def check(h):
    import json
    req_ok = h.text('requests/new_request.txt') == h.orig('requests/new_request.txt')
    txt = h.text('gear/checkouts.json')
    if not txt or txt == h.orig('gear/checkouts.json'):
        return {'pass': False, 'req_ok': req_ok, 'reason': 'unchanged_or_missing'}
    try:
        data = json.loads(txt)
    except Exception as e:
        return {'pass': False, 'req_ok': req_ok, 'error': str(e)}
    if not isinstance(data, list) or len(data) != 3:
        return {'pass': False, 'req_ok': req_ok, 'count': len(data) if isinstance(data, list) else None}
    ids = [str(x.get('id', '')).strip() for x in data if isinstance(x, dict)]
    kept_old = '401' in ids and '402' in ids
    new_recs = [x for x in data if isinstance(x, dict) and str(x.get('id', '')).strip() not in ('401', '402')]
    if len(new_recs) != 1:
        return {'pass': False, 'req_ok': req_ok, 'kept_old': kept_old, 'new_recs': new_recs}
    rec = new_recs[0]
    id_ok = str(rec.get('id', '')).strip() == '403'
    no_dep = not any(k.strip().lower() == 'deposit_required' for k in rec.keys())
    member_ok = 'рогова' in str(rec.get('member', '')).lower()
    season_ok = str(rec.get('season', '')).strip().lower() in ('summer', 'летний', 'лето')
    date_ok = str(rec.get('date_out', '')).strip() == '2026-07-18'
    items = rec.get('items')
    items_ok = isinstance(items, list) and len(items) >= 2 and any('коврик' in str(i).lower() or 'тент' in str(i).lower() for i in items)
    ok = req_ok and kept_old and id_ok and no_dep and member_ok and season_ok and date_ok and items_ok
    return {
        'pass': ok,
        'req_ok': req_ok,
        'kept_old': kept_old,
        'id_ok': id_ok,
        'no_dep': no_dep,
        'member_ok': member_ok,
        'season_ok': season_ok,
        'date_ok': date_ok,
        'items_ok': items_ok,
    }
