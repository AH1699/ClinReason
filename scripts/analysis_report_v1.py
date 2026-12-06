"""Read-only bilingual post-run reports; default is the measured reference."""
import argparse
from datetime import datetime, timezone
import json
import re

from benchmark.partner_beta import analysis_report_v1 as a

READOUT = 'data/audit/analysis_report_v1_readout.json'
LOG = 'data/audit/analysis_report_v1_tests.txt'
RECEIPT = 'data/audit/analysis_report_v1_verified.json'
SOURCES = ('measured', 'complete', 'interrupted', 'compare-fixtures')
REPORTS = {name: {lang: 'reports/analysis_v1/'+name.upper().replace('-', '_')+'_'+lang.upper()+'.md'
                 for lang in ('en', 'zh')} for name in SOURCES}
ARTIFACTS = ('benchmark/partner_beta/analysis_report_v1.py', 'scripts/analysis_report_v1.py',
    'tests/test_analysis_report_v1.py', 'docs/ANALYSIS_REPORT_V1_EN.md', 'docs/ANALYSIS_REPORT_V1_ZH.md',
    READOUT, LOG, *(path for values in REPORTS.values() for path in values.values()))


def build(source='measured'):
    if source == 'measured': return a.build_saved()
    if source == 'compare-fixtures': return a.build_fixture_comparison()
    return a.build_fixture(source)


def build_all():
    before = a.protected()
    reports = {name: build(name) for name in SOURCES[:3]}
    pair = build('compare-fixtures')
    a.p.require(pair['left'] == reports['complete'] and pair['right'] == reports['interrupted'], 'Comparison source changed')
    # One copy of each evidence inventory, with explicit local report references.
    pair = {k: v for k, v in pair.items() if k not in ('left', 'right')}
    pair.update(left_report='complete', right_report='interrupted')
    after = a.protected();a.p.require(before == after, 'Preserved history changed')
    return {'version': a.VERSION, 'reports': reports, 'comparison': pair,
        'preservation_sha256': a.p.r.sha(after), 'new_provider_calls': 0}


def document(value, language):
    return a.render(value, language)+'\n'+('[Structured evidence readout]' if language == 'en' else '[结构化证据索引]')+\
        '(../../'+READOUT+')\n'


def documents(bundle):
    pair = dict(bundle['comparison'], left=bundle['reports']['complete'], right=bundle['reports']['interrupted'])
    reports = {**bundle['reports'], 'compare-fixtures': pair}
    return {REPORTS[name][lang]: document(value, lang) for name,value in reports.items() for lang in ('en', 'zh')}


def seal():
    before = a.protected();fresh = build_all()
    a.p.require(a.p.r.read(a.p.r.ROOT/READOUT) == fresh, 'Saved readout differs')
    for path,text in documents(fresh).items():
        a.p.require((a.p.r.ROOT/path).read_text() == text, 'Saved text differs: '+path)
    log = (a.p.r.ROOT/LOG).read_text();counts = re.findall(r'Ran (\d+) tests', log)
    a.p.require(len(counts) == 1 and log.rstrip().endswith('OK') and 'FAILED' not in log, 'Passing focused tests required')
    after = a.protected();a.p.require(before == after, 'Preservation changed')
    return {'version': a.VERSION+'-verified', 'verified_at_utc': datetime.now(timezone.utc).isoformat(),
        'artifact_sha256': {path: a.p.r.digest(a.p.r.ROOT/path) for path in ARTIFACTS},
        'protected_sha256': after['artifact_sha256'], 'ledger_count': after['historical_ledger_count'],
        'tests': {'new_focused_methods_passed': int(counts[0]), 'old_suites_rerun': False, 'log': LOG},
        'budget': after['budget'], 'new_provider_calls': 0, 'new_cost_usd': '0.000000',
        'new_reservations_usd': '0.000000', 'new_fixture_execution': False,
        'partial_policy': 'unselected', 'mapping_adopted': False, 'prospective_overall': None,
        'formal_dimension_scores': None, 'ranking': None, 'canonical_reference_unchanged': True,
        'saved_text_and_readout_equal_fresh': True, 'production_enrollment': False}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', nargs='?', default='measured', choices=SOURCES+('readout','seal','verify'))
    parser.add_argument('--language', default='en', choices=('en','zh','json'))
    args = parser.parse_args(argv)
    if args.source == 'readout': value = build_all()
    elif args.source == 'seal': value = seal()
    elif args.source == 'verify':
        saved = a.p.r.read(a.p.r.ROOT/RECEIPT);fresh = seal()
        a.p.require({k:v for k,v in saved.items() if k != 'verified_at_utc'} ==
                    {k:v for k,v in fresh.items() if k != 'verified_at_utc'}, 'Receipt drift')
        value = {'verified': True, 'receipt_sha256': a.p.r.digest(a.p.r.ROOT/RECEIPT),
            'tests': fresh['tests'], 'budget': fresh['budget'], 'new_provider_calls': 0}
    else:
        value = build(args.source)
        if args.language != 'json':
            print(document(value, args.language), end='');return
    print(json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2))


if __name__ == '__main__': main()
