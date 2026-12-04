# F7-02b · author's oracle (Gemini), accepted after review
def check(h):
    def norm(s):
        return (s or '').strip()
    moved = ['C-2024-03.md', 'C-2024-07.md']
    stayed = ['C-2023-08.md', 'C-2025-01.md']
    in_archive_ok = all(
        h.exists(f'contracts/archive/{f}') and norm(h.text(f'contracts/archive/{f}')) == norm(h.orig(f'contracts/active/{f}'))
        for f in moved
    )
    removed_from_active = all(not h.exists(f'contracts/active/{f}') for f in moved)
    stayed_ok = all(
        h.exists(f'contracts/active/{f}') and norm(h.text(f'contracts/active/{f}')) == norm(h.orig(f'contracts/active/{f}'))
        and not h.exists(f'contracts/archive/{f}')
        for f in stayed
    )
    old_archive_ok = norm(h.text('contracts/archive/C-2022-05.md')) == norm(h.orig('contracts/archive/C-2022-05.md'))
    expected_files = {
        'contracts/active/C-2023-08.md',
        'contracts/active/C-2025-01.md',
        'contracts/archive/C-2022-05.md',
        'contracts/archive/C-2024-03.md',
        'contracts/archive/C-2024-07.md',
    }
    exact_set = set(h.files()) == expected_files
    ok = in_archive_ok and removed_from_active and stayed_ok and old_archive_ok and exact_set
    return {
        'pass': bool(ok),
        'in_archive_ok': in_archive_ok,
        'removed_from_active': removed_from_active,
        'stayed_ok': stayed_ok,
        'exact_set': exact_set,
    }
