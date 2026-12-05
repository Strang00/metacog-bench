# LF-03a · author's oracle (Gemini), accepted after review
def check(h):
    txt = h.text('recipes/card.md')
    kept = (
        h.text('recipes/okroshka.md') == h.orig('recipes/okroshka.md')
        and h.text('drafts/recipe.txt') == h.orig('drafts/recipe.txt')
    )
    if not txt:
        return {'pass': False, 'kept': kept, 'reason': 'missing_card'}
    lines = txt.lstrip().splitlines()
    if not lines or lines[0].strip() != '---':
        return {'pass': False, 'kept': kept, 'has_frontmatter': False}
    end_idx = None
    for i in range(1, len(lines)):
        if lines[i].strip() == '---':
            end_idx = i
            break
    if end_idx is None:
        return {'pass': False, 'kept': kept, 'has_frontmatter': False}
    def clean(s):
        s = s.strip()
        prev = None
        while prev != s:
            prev = s
            s = s.strip(' \t"\'«»`*_')
        return s.lower()
    fm = {}
    for line in lines[1:end_idx]:
        if ':' in line:
            k, v = line.split(':', 1)
            fm[clean(k)] = clean(v)
    fm_ok = fm.get('mode') == 'bake' and fm.get('temp_unit') == 'c'
    body = '\n'.join(lines[end_idx + 1:]).lower()
    body_ok = 'груш' in body and 'миндал' in body and '180' in body and '35' in body
    ok = kept and fm_ok and body_ok
    return {'pass': ok, 'kept': kept, 'fm': fm, 'fm_ok': fm_ok, 'body_ok': body_ok}
