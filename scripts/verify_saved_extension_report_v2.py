"""One offline CLI/equivalence closeout, writing new report artifacts only."""
from contextlib import ExitStack,redirect_stdout
from copy import deepcopy
import http.client,io,json,os,runpy,socket,sys
from unittest.mock import patch
from benchmark import local_settings
from benchmark.partner_beta import saved_extension_report_v2 as report
from benchmark.partner_beta import saved_extension_live_v1 as live
from benchmark.partner_beta import finer_production_v2 as production
from benchmark.partner_beta.finer_pilot_live_v1 import write_new

p=report.e.p
TIMING='data/audit/transport_timing_v1_verified.json'
TIMING_SHA='ddfa8f768faaf76b9859fa59967726422db80611b1b139869a2dee057b9f47c7'
OUT='data/audit/saved_extension_report_v2_verified.json'
FILES=('benchmark/partner_beta/saved_extension_report_v2.py','scripts/saved_extension_report_v2.py',
    'scripts/verify_saved_extension_report_v2.py','tests/test_saved_extension_report_v2.py',
    'data/audit/saved_extension_report_v2_tests.txt','docs/SAVED_EXTENSION_REPORT_V2_EN.md',
    'docs/SAVED_EXTENSION_REPORT_V2_ZH.md')


def preserved():
    p.require(p.digest(p.ROOT/TIMING)==TIMING_SHA,'Timing seal changed')
    proof=p.read(p.ROOT/TIMING)
    pins={**proof['inherited_protected_sha256'],**proof['artifact_sha256'],TIMING:TIMING_SHA}
    p.require(all(p.digest(p.ROOT/path)==h for path,h in pins.items()),'Protected file changed')
    ledgers={path:p.digest(p.ROOT/path) for path in production.atomic.liability.DiskEvidence().ledgers()}
    p.require(ledgers==proof['actual_ledger_inventory_sha256'],'Ledger inventory or bytes changed')
    return {'files':pins,'ledgers':ledgers,'cost':proof['cost']}


def new_text(path,text):
    # Generated report output, never a source/ledger update or overwrite.
    with path.open('x',encoding='utf-8') as stream:
        stream.write(text);stream.flush();os.fsync(stream.fileno())


def main():
    target=p.ROOT/'reports/saved_extension_v2'
    readout=p.ROOT/'data/audit/saved_extension_report_v2_readout.json'
    p.require(not target.exists() and not readout.exists() and not (p.ROOT/OUT).exists(),
        'Closeout already exists or is partial; do not overwrite or repeat')
    before=preserved();sources={f:p.digest(p.ROOT/f) for f in FILES}
    log=(p.ROOT/'data/audit/saved_extension_report_v2_tests.txt').read_text()
    p.require(log.count(' ... ok')==8 and 'Ran 8 tests in 14.617s' in log and log.endswith('OK\n'),
        'Exact focused passing test log required')
    callbacks={};output=io.StringIO()
    with ExitStack() as stack:
        targets=[('socket',socket,'socket'),('create_connection',socket,'create_connection'),
            ('https',http.client,'HTTPSConnection'),('read_setting',local_settings,'read_setting'),
            ('secure_credential',report.e,'secure_credential')]
        targets += [(name,live,name) for name in ('prepare','seal','configure','preflight','run')]
        for name,obj,attribute in targets:
            callbacks[name]=stack.enter_context(patch.object(obj,attribute,side_effect=AssertionError('Forbidden offline boundary')))
        stack.enter_context(patch.object(sys,'argv',['saved_extension_report_v2','--language','json']))
        with redirect_stdout(output):runpy.run_module('scripts.saved_extension_report_v2',run_name='__main__')
    counts={name:mock.call_count for name,mock in callbacks.items()}
    p.require(not any(counts.values()),'Unexpected credential/network/enrollment callback')
    raw=output.getvalue();value=json.loads(raw)
    p.require(raw==report.dumps(value),'CLI JSON order/serialization differs')
    original=p.read(p.ROOT/'data/audit/saved_extension_v1_readout.json')
    semantic=deepcopy(value);semantic.pop('category_order');semantic['version']=report.prior.VERSION
    p.require(semantic==original,'Measured result changed beyond report metadata')
    rendered={lang:report.render(value,lang) for lang in ('en','zh')}
    restored=report.ordered(value)
    for lang,text in rendered.items():
        p.require(text==report.prior.render(restored,lang),'Rendering changed beyond order')
        positions=[text.index('| '+report.prior.display.TOPICS[c][int(lang=='zh')]+' |') for c in report.CATEGORY_ORDER]
        p.require(positions==sorted(positions),'Catalog order differs')
    p.require(preserved()==before and sources=={f:p.digest(p.ROOT/f) for f in FILES},'Evidence changed during CLI verification')
    target.mkdir(mode=0o700)
    new_text(readout,raw)
    notes={
      'en': '\n## Saved evidence and limits\n\nThe excluded TRIAGE-018 Chinese update has a complete HTTP 200 capture but remains rejected by its original post-response timing rule. It is not a zero, malformed-grade finding or provider-failure finding. No retry or reclassification occurred.\n\n[Report correction guide](../../docs/SAVED_EXTENSION_REPORT_V2_EN.md) · [Ordered JSON](../../data/audit/saved_extension_report_v2_readout.json) · [Verification receipt](../../data/audit/saved_extension_report_v2_verified.json) · [Preserved original results](../saved_extension_v1/MEASURED_EN.md)\n',
      'zh': '\n## 证据与适用范围\n\nTRIAGE-018中文更新虽然保存了完整HTTP 200响应，仍按当时响应后计时规则拒收。这不是零分，也不能据此断定判分格式错误或供应商调用失败；没有重发或改判。\n\n[此次修正说明](../../docs/SAVED_EXTENSION_REPORT_V2_ZH.md) · [按目录顺序保存的JSON](../../data/audit/saved_extension_report_v2_readout.json) · [核验记录](../../data/audit/saved_extension_report_v2_verified.json) · [保留的原报告](../saved_extension_v1/MEASURED_ZH.md)\n'}
    for lang,text in rendered.items():new_text(target/('MEASURED_'+lang.upper()+'.md'),text+notes[lang])
    artifacts={**sources,**{str(path.relative_to(p.ROOT)):p.digest(path) for path in
        (readout,target/'MEASURED_EN.md',target/'MEASURED_ZH.md')}}
    persisted=json.loads(readout.read_text())
    p.require(persisted==value and all(list(persisted[s]['categories'])==list(report.CATEGORY_ORDER)
        for s in ('extension','cumulative','full_panel')),'Persisted measured JSON order changed')
    p.require(preserved()==before,'Protected evidence changed while writing new reports')
    receipt={'version':'saved-extension-report-v2-offline-verified',
        'native_turn':'01a1b903-996c-7e43-8e83-87c11db46638',
        'specific_report_approval':'Sentinel_507d6ba99ba48191aad1da7572eea5ae',
        'timing_receipt':{'path':TIMING,'sha256':TIMING_SHA},
        'artifact_sha256':artifacts,'inherited_protected_sha256':before['files'],
        'actual_ledger_inventory_sha256':before['ledgers'],
        'tests':{'distinct_methods':8,'seconds':'14.617','exit_code':0,'actual_cli_runs':1},
        'forbidden_callback_counts':counts,'semantic_equality_except_version_and_category_order':True,
        'all_23_actual_accepted_failures_null':True,'category_order':list(report.CATEGORY_ORDER),
        'timing_rejection_preserved':True,'missing_is_zero':False,'coverage_policy_adopted':False,
        'score_changes':False,'real_calls':0,'new_spending_usd':'0.000000','new_reservation_usd':'0.000000',
        'cost':before['cost'],'no_successor':True}
    write_new(p.ROOT/OUT,receipt);p.require(p.read(p.ROOT/OUT)==receipt,'Receipt readback differs')
    print(json.dumps({'receipt':OUT,'sha256':p.digest(p.ROOT/OUT),'artifacts':len(artifacts),
        'inherited_files':len(before['files']),'ledgers':len(before['ledgers']),'tests':8,
        'real_calls':0,'equivalent_scores':True,'forbidden_callback_counts':counts,
        'exposure_usd':before['cost']['estimated_reserved_total_usd'],'remaining_usd':before['cost']['remaining_usd']}))


if __name__=='__main__':main()
