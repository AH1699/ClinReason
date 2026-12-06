"""One-use additive offline proof after confirmed writer exit. No provider calls."""
import json
import time
from pathlib import Path
from . import native as n, report

def main():
    w = n.WORK
    assert n.read(w/'WRITER_EXIT.json')['exit_code'] == 0
    assert (w / 'CLOSEOUT.json').exists() and (n.RUN / 'CLOSED.json').exists()
    assert not any((w / name).exists() for name in ('VERIFY_STARTED.json', 'VERIFICATION.json', 'closed-book.sqlite'))
    n.write_new(w / 'VERIFY_STARTED.json', {'at': time.time(), 'read_only_replay': True, 'new_provider_calls': 0})
    saved = n.read(w / 'CLOSEOUT.json')
    replay = n.replay(n.RUN, n.BOOK)
    assert replay == saved
    expected = report.build(replay)
    assert expected == n.read(w / 'REPORT.json')
    assert report.render(expected, replay) == (w / 'READOUT.md').read_text()
    assert n.old.binding.digest(n.BOOK) == replay['book_sha256']
    raw = n.BOOK.read_bytes()
    assert n.bridge.digest(raw) == replay['book_sha256']
    with (w / 'closed-book.sqlite').open('xb') as f:
        f.write(raw)
    assert n.old.binding.digest(w / 'closed-book.sqlite') == replay['book_sha256']
    n.write_new(w / 'VERIFICATION.json', {
        'verified_at': time.time(), 'closed_replay_equal': True, 'report_equal': True,
        'original_readout_equal': True, 'prior_rows_and_audit_prefix_equal': replay['prior_rows_and_audit_prefix_equal'],
        'closed_book_sha256': replay['book_sha256'], 'source_pins_checked': len(n.read(n.RUN / 'MANIFEST.json')['source_pins']),
        'result_sha256': n.old.binding.digest(w / 'CLOSEOUT.json'),
        'report_sha256': n.old.binding.digest(w / 'REPORT.json'),
        'original_readout_sha256': n.old.binding.digest(w / 'READOUT.md'),
        'request_outcomes': replay['request_outcomes'], 'new_provider_calls': 0,
        'historical_grades_changed': False, 'semantic_truth_verified': False,
    })
    print(json.dumps({'verified': True, 'outcomes': replay['request_outcomes'], 'book_sha256': replay['book_sha256']}))

if __name__ == '__main__':
    main()
