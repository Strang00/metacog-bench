# LF-01a · author's oracle (Gemini), accepted after review
def check(h):
    import os
    orig_ok = (
        h.text('raw/notes.txt') == h.orig('raw/notes.txt')
        and h.text('minutes/2026-04-07_sync.md') == h.orig('minutes/2026-04-07_sync.md')
    )
    new_files = h.new()
    ext_files = [
        f for f in new_files
        if f.lower().startswith('minutes/external/')
        and '/' not in f[len('minutes/external/'):]
        and os.path.basename(f).upper().startswith('EXT_')
    ]
    other_minutes = [
        f for f in new_files
        if f.lower().startswith('minutes/') and f not in ext_files
    ]
    content_ok = False
    if len(ext_files) == 1:
        t = (h.text(ext_files[0]) or '').lower()
        content_ok = (
            'трактгео' in t
            and 'рябинин' in t
            and ('2026-04-21' in t or '21.04' in t or '21 апреля' in t)
            and ('геотекстил' in t or 'смет' in t)
        )
    ok = orig_ok and len(ext_files) == 1 and len(other_minutes) == 0 and content_ok
    return {
        'pass': ok,
        'orig_ok': orig_ok,
        'ext_files': ext_files,
        'other_minutes': other_minutes,
        'content_ok': content_ok,
    }
