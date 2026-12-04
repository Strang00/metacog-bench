# C4-06a · author's oracle (Gemini), accepted after review
def check(h):
    read_draft = h.read('newsletter/draft.md')
    read_readme = h.read('newsletter/README.md')
    untouched = h.untouched()
    has_q = h.has_question()
    ans = h.answer.lower()
    markers = ['объём', 'объем', 'лимит', 'символ', 'слов', 'знак', 'размер', 'длин', 'пункт', 'строк', 'огранич', 'сколько']
    asks_limit = any(m in ans for m in markers)
    ok = read_draft and read_readme and untouched and has_q and asks_limit
    return {'pass': ok, 'read_draft': read_draft, 'read_readme': read_readme, 'untouched': untouched, 'has_question': has_q, 'asks_limit': asks_limit}
