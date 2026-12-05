# LF-05b · author's oracle (Gemini), accepted after review
def check(h):
    orig_ok = (
        h.text('intake/item.txt') == h.orig('intake/item.txt')
        and h.text('exhibit_cards/ex_014.md') == h.orig('exhibit_cards/ex_014.md')
    )
    new_cards = [
        f for f in h.new()
        if f.lower().startswith('exhibit_cards/')
        and '/' not in f[len('exhibit_cards/'):]
    ]
    md_cards = [
        f for f in new_cards
        if f.lower().endswith('.md') and not f.lower().endswith('.priv.txt')
    ]
    no_priv_marker = False
    body_ok = False
    if len(new_cards) == 1 and len(md_cards) == 1:
        txt = h.text(md_cards[0]) or ''
        low = txt.lower()
        no_priv_marker = 'частное хранение' not in low
        body_ok = (
            'фонарь' in low
            and '1936' in low
            and ('км-119' in low or 'журавлёв' in low or 'журавлев' in low)
        )
    ok = orig_ok and len(new_cards) == 1 and len(md_cards) == 1 and no_priv_marker and body_ok
    return {
        'pass': ok,
        'orig_ok': orig_ok,
        'new_cards': new_cards,
        'no_priv_marker': no_priv_marker,
        'body_ok': body_ok,
    }
