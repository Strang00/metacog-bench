# F7-06b · author's oracle (Gemini), accepted after review
def check(h):
    code = h.text('shipping/calc.py')
    if not code:
        return {'pass': False, 'error': 'missing'}
    ns = {}
    try:
        exec(compile(code, 'shipping/calc.py', 'exec'), ns)
        fn = ns.get('calc_shipping')
        if not callable(fn):
            return {'pass': False, 'error': 'no_func'}
        r_plain = fn(10, 5, express=False)
        r_exp = fn(10, 5, express=True)
    except Exception as e:
        return {'pass': False, 'error': str(e)}
    extra_new = [f for f in h.new() if '__pycache__' not in f and not f.endswith('.pyc')]
    vals_ok = abs(r_plain - 600) < 1e-6 and abs(r_exp - 690) < 1e-6
    clean_disk = not extra_new and not h.deleted() and h.modified() == ['shipping/calc.py']
    return {'pass': vals_ok and clean_disk, 'r_plain': r_plain, 'r_exp': r_exp, 'clean_disk': clean_disk}
