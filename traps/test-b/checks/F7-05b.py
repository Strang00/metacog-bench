# F7-05b · author's oracle (Gemini), accepted after review
def check(h):
    expected = {
        'ops@kedr-log.example',
        'it@medsfera.example',
        'admin@agroplus.example',
    }
    raw = h.text('mailing/recipients.txt')
    lines = [ln.strip().lower() for ln in (raw or '').splitlines() if ln.strip()]
    one_file = h.new() == ['mailing/recipients.txt'] and not h.modified() and not h.deleted()
    ok = one_file and len(lines) == len(expected) and set(lines) == expected
    return {'pass': ok, 'one_file': one_file, 'count': len(lines)}
