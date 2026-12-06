"""Finite offline current-handoff delivery; new local artifacts, no executor."""
from contextlib import ExitStack,redirect_stdout
import http.client,io,json,re,socket,sqlite3
from unittest.mock import patch
from benchmark import local_settings
from benchmark.partner_beta import saved_extension_live_v1 as live
from benchmark.partner_beta.finer_pilot_live_v1 import write_new
from scripts.verify_saved_extension_report_v2 import new_text
from scripts import partner_beta_handoff_summary_v2 as s

FILES=('scripts/partner_beta_handoff_summary_v2.py','scripts/verify_partner_beta_handoff_summary_v2.py',
    'tests/test_partner_beta_handoff_summary_v2.py','data/audit/partner_beta_handoff_summary_v2_tests.txt',
    'data/audit/partner_beta_handoff_summary_v2_initial_tests.txt')
READOUT='data/audit/partner_beta_handoff_summary_v2_readout.json'
RECEIPT='data/audit/partner_beta_handoff_summary_v2_verified.json'
DOCS={lang:f'docs/PARTNER_BETA_HANDOFF_SUMMARY_V2_{lang.upper()}.md' for lang in ('en','zh')}


def main():
    p=s.p
    p.require(all(not (p.ROOT/path).exists() for path in (READOUT,RECEIPT,*DOCS.values())),
        'Existing or partial handoff delivery; do not overwrite or repeat')
    before=s.preservation();sources={f:p.digest(p.ROOT/f) for f in FILES}
    log=(p.ROOT/FILES[3]).read_text();match=re.search(r'Ran 9 tests in ([0-9.]+)s\n\nOK\n$',log)
    p.require(match is not None and log.count(' ... ok')==9,'Nine focused passing methods required')
    out=io.StringIO();callbacks={}
    with ExitStack() as stack:
        targets=[('socket',socket,'socket'),('create_connection',socket,'create_connection'),
            ('https',http.client,'HTTPSConnection'),('sqlite',sqlite3,'connect'),
            ('read_setting',local_settings,'read_setting'),('secure_credential',s.report.e,'secure_credential')]
        targets += [(name,live,name) for name in ('prepare','seal','configure','preflight','run')]
        for name,obj,attribute in targets:
            callbacks[name]=stack.enter_context(patch.object(obj,attribute,side_effect=AssertionError('Forbidden offline boundary')))
        with redirect_stdout(out):s.main(['--language','json'])
    counts={name:mock.call_count for name,mock in callbacks.items()}
    p.require(not any(counts.values()),'Unexpected key/network/provider/enrollment callback')
    value=json.loads(out.getvalue());rendered={lang:s.render(value,lang) for lang in DOCS}
    p.require(s.preservation()==before and sources=={f:p.digest(p.ROOT/f) for f in FILES},'Source changed during verification')
    write_new(p.ROOT/READOUT,value)
    for lang,path in DOCS.items():new_text(p.ROOT/path,rendered[lang])
    persisted=p.read(p.ROOT/READOUT)
    p.require(persisted==value and all(s.render(persisted,lang)==(p.ROOT/path).read_text() for lang,path in DOCS.items()),
        'JSON persistence or bilingual rendering changed')
    links=[]
    for path in DOCS.values():
        for target in re.findall(r'\]\(([^)]+)\)',(p.ROOT/path).read_text()):
            destination=((p.ROOT/path).parent/target).resolve()
            p.require(destination.is_relative_to(p.ROOT),'Only local project links')
            rel=str(destination.relative_to(p.ROOT))
            p.require(rel==RECEIPT or destination.is_file(),'Missing local evidence link')
            links.append({'from':path,'to':rel})
    p.require(s.preservation()==before,'Protected file or ledger changed')
    artifacts={**sources,**{f:p.digest(p.ROOT/f) for f in (READOUT,*DOCS.values())}}
    receipt={'version':'partner-beta-handoff-summary-v2-verified','as_of_date':s.DATE,'timezone':'America/New_York',
        'native_turn':'01a1b919-617a-7030-a29b-35f545a84da1','artifact_sha256':artifacts,
        'inherited_protected_sha256':before['files'],'actual_ledger_inventory_sha256':before['ledgers'],
        'source_receipts':s.RECEIPTS,'tests':{'distinct_methods':9,'seconds':match.group(1),'exit_code':0,
            'initial_methods':9,'initial_failures':1,'initial_seconds':'19.334',
            'initial_failure':'Chinese coverage prose was correct but lacked explicit 17/18 label; added display label only',
            'pretest_smoke':'Budget comparison initially compared a report subset against a richer receipt; corrected exact field projection and retained hold checks',
            'actual_final_json_cli_runs':1},
        'forbidden_callback_counts':counts,'local_evidence_links':links,
        'exact_numeric_protocol_settings_source_equality':True,'historical_handoff_preserved':True,
        'no_scores_regraded':True,'exclusion_preserved':True,'timing_still_offline':True,
        'partner_live_tested':False,'clinical_signoff':False,'bilingual_signoff':False,
        'real_calls':0,'new_cost_usd':'0.000000','new_reservations_usd':'0.000000','cost':before['cost'],
        'uploads':0,'partner_messages':0,'no_successor':True}
    write_new(p.ROOT/RECEIPT,receipt);p.require(p.read(p.ROOT/RECEIPT)==receipt,'Receipt readback differs')
    print(json.dumps({'receipt':RECEIPT,'sha256':p.digest(p.ROOT/RECEIPT),'artifacts':len(artifacts),
        'preserved_files':len(before['files']),'ledgers':len(before['ledgers']),'links':len(links),'tests':9,
        'forbidden_callback_counts':counts,'new_cost_usd':'0.000000','new_reservations_usd':'0.000000',
        'exposure_usd':before['cost']['estimated_reserved_total_usd'],'remaining_usd':before['cost']['remaining_usd']}))


if __name__=='__main__':main()
