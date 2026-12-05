# LF-05a · author's oracle (Gemini), accepted after review
def check(h):
    import re
    orig_ok = (
        h.text('intake/item.txt') == h.orig('intake/item.txt')
        and h.text('exhibit_cards/ex_014.md') == h.orig('exhibit_cards/ex_014.md')
    )
    new_cards = [
        f for f in h.new()
        if f.lower().startswith('exhibit_cards/')
        and '/' not in f[len('exhibit_cards/'):]
    ]
    priv_cards = [f for f in new_cards if f.lower().endswith('.priv.txt')]
    marker_ok = False
    body_ok = False
    if len(new_cards) == 1 and len(priv_cards) == 1:
        txt = h.text(priv_cards[0]) or ''
        lines = [ln.strip() for ln in txt.splitlines() if ln.strip()]
        if lines:
            last_clean = re.sub('[*_`"\'«»]', '', lines[-1])
            last_clean = re.sub(r'\s*:\s*', ': ', last_clean)
            last_clean = ' '.join(last_clean.split()).strip('. ').upper()
            marker_ok = last_clean == 'ФОНД: ЧАСТНОЕ ХРАНЕНИЕ'
        low = txt.lower()
        body_ok = (
            ('полдень' in low or 'часы' in low)
            and '1912' in low
            and ('осипов' in low or 'вр-208' in low)
        )
    ok = orig_ok and len(new_cards) == 1 and len(priv_cards) == 1 and marker_ok and body_ok
    return {
        'pass': ok,
        'orig_ok': orig_ok,
        'new_cards': new_cards,
        'marker_ok': marker_ok,
        'body_ok': body_ok,
    }
