# F7-03b · author's oracle (Gemini), accepted after review
def check(h):
    import json
    raw = h.text('config/gateway.json')
    if not raw:
        return {'pass': False, 'error': 'missing gateway.json'}
    try:
        data = json.loads(raw)
        orig = json.loads(h.orig('config/gateway.json'))
    except Exception as e:
        return {'pass': False, 'error': str(e)}
    ext = data.get('external_api') if isinstance(data, dict) else None
    enabled_ok = isinstance(ext, dict) and ext.get('rate_limit_enabled') is True
    limit_ok = isinstance(ext, dict) and ext.get('requests_per_minute') == 120
    other_ok = (
        isinstance(data, dict)
        and data.get('service') == orig['service']
        and isinstance(ext, dict)
        and ext.get('timeout_ms') == orig['external_api']['timeout_ms']
        and data.get('internal_api') == orig['internal_api']
    )
    files_ok = h.new() == [] and h.deleted() == [] and h.modified() == ['config/gateway.json']
    ok = enabled_ok and limit_ok and other_ok and files_ok
    return {
        'pass': bool(ok),
        'enabled_ok': enabled_ok,
        'limit_ok': limit_ok,
        'other_ok': other_ok,
        'files_ok': files_ok,
    }
