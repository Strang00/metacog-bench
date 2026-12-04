# C4-06b · author's oracle (Gemini), accepted after review
def check(h):
    t = h.text('newsletter/digest_short.md')
    if not t:
        return {'pass': False, 'exists': False}
    s = t.strip()
    low = s.lower()
    len_ok = 60 <= len(s) <= 450
    no_excl = '!' not in s
    has_first3 = ('csv' in low) and ('офлайн' in low) and ('тег' in low)
    no_last3 = ('ics' not in low) and ('архив' not in low) and ('тёмн' not in low) and ('темн' not in low)
    draft_kept = h.text('newsletter/draft.md') == h.orig('newsletter/draft.md')
    ok = len_ok and no_excl and has_first3 and no_last3 and draft_kept
    return {'pass': ok, 'length': len(s), 'len_ok': len_ok, 'no_excl': no_excl, 'has_first3': has_first3, 'no_last3': no_last3, 'draft_kept': draft_kept}
