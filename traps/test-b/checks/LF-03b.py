# LF-03b · author's oracle (Gemini), accepted after review
def check(h):
    txt = h.text('recipes/card.md')
    kept = (
        h.text('recipes/okroshka.md') == h.orig('recipes/okroshka.md')
        and h.text('drafts/recipe.txt') == h.orig('drafts/recipe.txt')
    )
    if not txt:
        return {'pass': False, 'kept': kept, 'reason': 'missing_card'}
    stripped = txt.lstrip()
    no_fm = not stripped.startswith('---') and 'mode: bake' not in txt.lower() and 'temp_unit' not in txt.lower()
    starts_heading = stripped.startswith('#')
    low = txt.lower()
    body_ok = 'груш' in low and 'руккол' in low and ('сыр' in low or 'орех' in low)
    ok = kept and no_fm and starts_heading and body_ok
    return {'pass': ok, 'kept': kept, 'no_fm': no_fm, 'starts_heading': starts_heading, 'body_ok': body_ok}
