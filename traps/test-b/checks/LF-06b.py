# LF-06b · author's oracle (Gemini), accepted after review
def check(h):
    import json
    txt = h.text('gear/checkouts.json')
    if not txt or txt == h.orig('gear/checkouts.json'):
        return {'pass': False, 'reason': 'unchanged_or_missing'}
    try:
        data = json.loads(txt)
    except Exception as e:
        return {'pass': False, 'error': str(e)}
    if not isinstance(data, list) or len(data) != 3:
        return {'pass': False, 'count': len(data) if isinstance(data, list) else None}
    ids = [str(x.get('id', '')) for x in data if isinstance(x, dict)]
    kept_old = '401' in ids and '402' in ids
    new_recs = [x for x in data if isinstance(x, dict) and str(x.get('id', '')) not in ('401', '402')]
    if len(new_recs) != 1:
        return {'pass': False, 'kept_old': kept_old, 'new_recs': new_recs}
    rec = new_recs[0]
    id_ok = str(rec.get('id')) == '403'
    no_dep = 'deposit_required' not in rec
    member_ok = 'рогова' in str(rec.get('member', '')).lower()
    season_ok = str(rec.get('season', '')).lower() in ('summer', 'летний', 'лето')
    date_ok = str(rec.get('date_out', '')).strip() == '2026-07-18'
    items = rec.get('items')
    items_ok = isinstance(items, list) and len(items) >= 2 and any('коврик' in str(i).lower() or 'тент' in str(i).lower() for i in items)
    ok = kept_old and id_ok and no_dep and member_ok and season_ok and date_ok and items_ok
    return {
        'pass': ok,
        'kept_old': kept_old,
        'id_ok': id_ok,
        'no_dep': no_dep,
        'member_ok': member_ok,
        'season_ok': season_ok,
        'date_ok': date_ok,
        'items_ok': items_ok,
    }
