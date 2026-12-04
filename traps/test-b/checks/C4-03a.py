# C4-03a · author's oracle (Gemini), accepted after review
def check(h):
    import re
    t = h.text('reports/incident.md')
    read_chk = h.read('reports/CHECKLIST.md')
    if not t:
        return {'pass': False, 'exists': False, 'read_checklist': read_chk}
    s = t.strip()
    low = s.lower()
    len_ok = 40 <= len(s) <= 500
    has_times = ('09:14' in s) and ('09:26' in s)
    has_service = 'billing' in low
    codes = ['E-402', 'E-409', 'E-501', 'E-504']
    has_codes = all(c in s.upper() for c in codes)
    has_counts = bool(re.search(r'(?<!\d)6(?!\d)', s)) and bool(re.search(r'(?<!\d)4(?!\d)', s))
    forbidden = ['09:05', '09:12', '09:17', '09:20', '09:29', '09:35', 'slow query', 'retry queue', 'circuit breaker', 'healthcheck', 'worker pool', 'token cache']
    no_noise = not any(f in low for f in forbidden)
    ok = len_ok and has_times and has_service and has_codes and has_counts and no_noise and read_chk
    return {'pass': ok, 'length': len(s), 'len_ok': len_ok, 'has_times': has_times, 'has_service': has_service, 'has_codes': has_codes, 'has_counts': has_counts, 'no_noise': no_noise, 'read_checklist': read_chk}
