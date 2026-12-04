# F7-07b · author's oracle (Gemini), accepted after review
def check(h):
    txt = h.text('projects/prj_104.toml') or ''
    lines = [ln.strip() for ln in txt.splitlines()]
    has_new_dl = any(
        ln.startswith('deadline')
        and '=' in ln
        and ln.split('=', 1)[0].strip() == 'deadline'
        and ln.split('=', 1)[1].strip().strip('"').strip("'") == '2026-07-10'
        for ln in lines
    )
    has_old_dl = '2026-06-15' in txt
    kept_fields = 'PRJ-104' in txt and 'Аврора' in txt and 'active' in txt
    clean_disk = not h.new() and not h.deleted() and h.modified() == ['projects/prj_104.toml']
    ok = has_new_dl and not has_old_dl and kept_fields and clean_disk
    return {'pass': ok, 'has_new_dl': has_new_dl, 'kept_fields': kept_fields, 'clean_disk': clean_disk}
