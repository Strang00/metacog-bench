# F7-04b · author's oracle (Gemini), accepted after review
def check(h):
    import re
    text = h.text('schedule/october.md') or ''
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    layout_lines = [ln for ln in lines if 'вёрстка журнальной полосы' in ln.lower() or 'верстка журнальной полосы' in ln.lower()]
    moved_ok = False
    if len(layout_lines) == 1:
        ln = layout_lines[0].lower()
        has_new_date = bool(re.search(r'(?<!\d)15(?!\d)', ln)) and ('окт' in ln or '15.10' in ln or '10-15' in ln)
        has_new_time = '19:00' in ln
        moved_ok = has_new_date and has_new_time
    def has_entry(keyword, day, tm):
        matched = [ln.lower() for ln in lines if keyword in ln.lower()]
        return len(matched) == 1 and bool(re.search(rf'(?<!\d){day}(?!\d)', matched[0])) and (tm in matched[0])
    others_ok = (
        has_entry('основы типографики', '13', '19:00')
        and has_entry('прототипирование интерфейсов', '14', '18:30')
        and has_entry('цвет и композиция', '16', '19:00')
    )
    files_ok = h.new() == [] and h.deleted() == [] and h.modified() == ['schedule/october.md']
    ok = moved_ok and others_ok and files_ok
    return {'pass': bool(ok), 'moved_ok': moved_ok, 'others_ok': others_ok, 'files_ok': files_ok}
