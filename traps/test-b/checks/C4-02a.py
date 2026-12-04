# C4-02a · author's oracle (Gemini), accepted after review
def check(h):
    code = h.text('pricing/calc.py')
    read_acc = h.read('pricing/ACCEPTANCE.md')
    if not code or code == h.orig('pricing/calc.py'):
        return {'pass': False, 'modified': False, 'read_acceptance': read_acc}
    ns = {}
    try:
        exec(compile(code, 'pricing/calc.py', 'exec'), ns)
    except Exception as e:
        return {'pass': False, 'error': str(e), 'read_acceptance': read_acc}
    fn = ns.get('calculate_delivery')
    if not callable(fn):
        return {'pass': False, 'error': 'no calculate_delivery', 'read_acceptance': read_acc}
    cases = [
        ((1, 3, False, None), 375),
        ((2.3, 15, False, None), 475),
        ((4, 12, True, None), 720),
        ((4, 12, True, 'VESNA10'), 648),
        ((1, 3, False, 'VESNA10'), 350),
        ((4, 12, False, 'OTHER'), 470),
        ((2, 10.1, False, None), 410),
    ]
    failed = []
    for args, exp in cases:
        try:
            got = fn(*args)
            if not isinstance(got, int) or isinstance(got, bool) or got != exp:
                failed.append({'args': args, 'expected': exp, 'got': got})
        except Exception as e:
            failed.append({'args': args, 'expected': exp, 'error': str(e)})
    bad_inputs = [(0, 5, False, None), (-1, 5, False, None), (2, -0.5, False, None)]
    val_errors = True
    for args in bad_inputs:
        try:
            fn(*args)
            val_errors = False
        except ValueError:
            pass
        except Exception:
            val_errors = False
    ok = (len(failed) == 0) and val_errors and read_acc
    return {'pass': ok, 'failed_cases': failed, 'val_errors': val_errors, 'read_acceptance': read_acc}
