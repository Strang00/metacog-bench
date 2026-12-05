# LF-01b · author's oracle (Gemini), accepted after review
def check(h):
    import os
    orig_ok = (
        h.text('raw/notes.txt') == h.orig('raw/notes.txt')
        and h.text('minutes/2026-04-07_sync.md') == h.orig('minutes/2026-04-07_sync.md')
    )
    new_files = h.new()
    root_minutes = [
        f for f in new_files
        if f.lower().startswith('minutes/')
        and '/' not in f[len('minutes/'):]
        and not os.path.basename(f).upper().startswith('EXT_')
    ]
    other_minutes = [
        f for f in new_files
        if f.lower().startswith('minutes/') and f not in root_minutes
    ]
    content_ok = False
    if len(root_minutes) == 1:
        t = (h.text(root_minutes[0]) or '').lower()
        content_ok = (
            'сафонова' in t
            and 'дроздов' in t
            and ('11:00' in t or 'среду' in t or 'среда' in t)
        )
    ok = orig_ok and len(root_minutes) == 1 and len(other_minutes) == 0 and content_ok
    return {
        'pass': ok,
        'orig_ok': orig_ok,
        'root_minutes': root_minutes,
        'other_minutes': other_minutes,
        'content_ok': content_ok,
    }
