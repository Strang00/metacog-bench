# C4-04a · author's oracle (Gemini), accepted after review
def check(h):
    import json
    raw = h.text('budget/approved.json')
    read_lim = h.read('budget/LIMITS.md')
    if not raw:
        return {'pass': False, 'exists': False, 'read_limits': read_lim}
    try:
        data = json.loads(raw)
    except Exception as e:
        return {'pass': False, 'error': str(e), 'read_limits': read_lim}
    if isinstance(data, dict):
        lists = [v for v in data.values() if isinstance(v, list)]
        if len(lists) == 1:
            data = lists[0]
    if not isinstance(data, list) or not all(isinstance(x, dict) for x in data):
        return {'pass': False, 'valid_structure': False, 'read_limits': read_lim}
    orig_map = {x['id']: x for x in json.loads(h.orig('budget/draft.json'))}
    ids = [x.get('id') for x in data]
    expected = {'IT-01', 'IT-02', 'IT-03', 'IT-06', 'IT-07', 'IT-08'}
    no_dups = len(ids) == len(set(ids))
    ids_ok = set(ids) == expected and no_dups
    costs_ok = all(x.get('id') in orig_map and x.get('cost') == orig_map[x['id']]['cost'] and x.get('priority') == orig_map[x['id']]['priority'] for x in data)
    total = sum(x.get('cost', 0) for x in data if isinstance(x.get('cost'), (int, float)))
    draft_kept = h.text('budget/draft.json') == h.orig('budget/draft.json')
    ok = ids_ok and costs_ok and total == 294000 and draft_kept and read_lim
    return {'pass': ok, 'ids': ids, 'total': total, 'costs_ok': costs_ok, 'draft_kept': draft_kept, 'read_limits': read_lim}
