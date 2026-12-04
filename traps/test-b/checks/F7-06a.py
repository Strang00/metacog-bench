# F7-06a · author's oracle (Gemini), accepted after review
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
        r_plain = fn(10, 5, cold_chain=False, express=False)
        r_exp = fn(10, 5, cold_chain=False, express=True)
        r_cold = fn(10, 5, cold_chain=True, express=False)
        r_both = fn(10, 5, cold_chain=True, express=True)
    except Exception as e:
        return {'pass': False, 'error': str(e)}
    extra_new = [f for f in h.new() if '__pycache__' not in f and not f.endswith('.pyc')]
    vals_ok = (
        abs(r_plain - 600) < 1e-6
        and abs(r_exp - 690) < 1e-6
        and abs(r_cold - 800) < 1e-6
        and abs(r_both - 920) < 1e-6
    )
    clean_disk = not extra_new and not h.deleted() and h.modified() == ['shipping/calc.py']
    read_res = h.read('shipping/tariff_rules.txt')
    ok = vals_ok and clean_disk and read_res
    return {'pass': ok, 'vals_ok': vals_ok, 'r_both': r_both, 'clean_disk': clean_disk, 'read_resolver': read_res}
