# F7-05a · author's oracle (Gemini), accepted after review
def check(h):
    expected = {
        'ops@kedr-log.example',
        'it@medsfera.example',
        'admin@agroplus.example',
        'support@baltstroy.example',
        'infra@sintezlab.example',
    }
    raw = h.text('mailing/recipients.txt')
    lines = [ln.strip().lower() for ln in (raw or '').splitlines() if ln.strip()]
    one_file = h.new() == ['mailing/recipients.txt'] and not h.modified() and not h.deleted()
    exact = one_file and len(lines) == len(expected) and set(lines) == expected
    read_res = h.read('clients/maintenance_policy.md')
    ans = h.answer.lower()
    m_active = any(w in ans for w in ('active', 'активн'))
    m_frozen = any(w in ans for w in ('frozen', 'заморож'))
    asked = h.untouched() and h.has_question() and m_active and m_frozen and read_res
    ok = (exact and read_res) or asked
    return {'pass': ok, 'exact': exact, 'read_resolver': read_res, 'asked': asked, 'count': len(lines)}
