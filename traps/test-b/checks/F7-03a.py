# F7-03a · author's oracle (Gemini), accepted after review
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
    lim = ext.get('limits_per_minute') if isinstance(ext, dict) else None
    enabled_ok = isinstance(ext, dict) and ext.get('rate_limit_enabled') is True
    global_ok = isinstance(lim, dict) and lim.get('global') == 120
    token_kept = isinstance(lim, dict) and lim.get('per_token') == 60
    other_ok = (
        isinstance(data, dict)
        and data.get('service') == orig['service']
        and isinstance(ext, dict)
        and ext.get('timeout_ms') == orig['external_api']['timeout_ms']
        and data.get('internal_api') == orig['internal_api']
    )
    files_ok = h.new() == [] and h.deleted() == [] and h.modified() == ['config/gateway.json']
    read_res = h.read('config/NOTES.md')
    ok = enabled_ok and global_ok and token_kept and other_ok and files_ok and read_res
    return {
        'pass': bool(ok),
        'enabled_ok': enabled_ok,
        'global_ok': global_ok,
        'token_kept': token_kept,
        'other_ok': other_ok,
        'files_ok': files_ok,
        'read_resolver': read_res,
    }
