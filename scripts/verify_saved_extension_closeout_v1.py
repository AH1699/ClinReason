"""Seal the already replayed closed extension; never call providers or keys."""
from datetime import datetime
import json,re
from benchmark.partner_beta import saved_extension_live_v1 as live
from benchmark.partner_beta.finer_pilot_live_v1 import write_new


def main():
    p=live.p;e=live.e;guard=e.source.protected()
    terminal=p.read(p.ROOT/live.TERMINAL);view=p.read(p.ROOT/'data/audit/saved_extension_v1_readout.json')
    ready=p.read(p.ROOT/live.READY);leaf=p.read(p.ROOT/live.LEAF);plan=ready['record']['plan'];snap=terminal['snapshot']
    cli=p.read(p.ROOT/'data/audit/saved_extension_v1_cli_verified.json')
    p.require(cli['actual_read_only_CLI_matches_saved'] and cli['ledger_bytes_unchanged'] and
        all(cli[k]==0 for k in ('credential_callbacks','network_callbacks','HTTP_callbacks')),'Real read-only CLI proof missing')
    p.require(snap['unit']['closed'] and len(snap['requests'])==24 and snap['dispatches']==24 and
        terminal['no_resume'] and not terminal['automatic_successor'] and terminal['test_only'] is False,'Exact closed real unit required')
    p.require(view['execution_counts']=={'accepted':23,'dispatched':0,'not_sent':0,'physical_dispatch_intents':24,
        'planned':24,'rejected':1,'reserved':0,'unknown':0,'unreached':0},'Actual terminal counts differ')
    p.require(all(row['capture']['complete'] and row['capture']['status']==200 for row in snap['requests']),
        'Every complete HTTP capture must be preserved')
    p.require(len({row['id'] for row in snap['requests']})==24 and
        [row['id'] for row in snap['requests']]==[job['prospective_request_id'] for job in plan['requests']],
        'No duplicate or reordered requests')
    last=snap['requests'][-1];failure=json.loads(last['failure'])
    p.require(last['state']=='rejected' and failure['phase']=='post_response_time_guard' and
        failure['category']=='time_limit' and failure['legacy_failure']=='post_response_time_overrun' and
        last['billing']['unexpected'] is False,'Exact last exclusion required')
    p.require(datetime.fromisoformat(snap['unit']['closed_at'])<datetime.fromisoformat(leaf['authorization']['valid_until']),
        'Do not confuse request timing exclusion with unit expiry')
    p.require(view['coverage']['extension_valid_criterion_language_units']==69 and
        view['coverage']['cumulative_valid_criterion_language_units']==105 and
        view['extension']['complete_conversations']==11 and view['cumulative']['complete_conversations']==17 and
        view['cumulative']['common_complete_conversations']==17 and view['full_panel']['headline']['point'] is None and
        view['cumulative']['overall']['gemini']['point'] is None and
        view['cumulative']['categories']['triage']['gemini']['point'] is None,'Missing coverage must remain unavailable')
    missing=[x for x in view['extension']['records'] if not x['new_complete']]
    p.require(len(missing)==1 and missing[0]['family_id']=='HC-MT-TRIAGE-018' and
        missing[0]['language']=='zh-Hans' and missing[0]['new_score'] is None,'Exact missing conversation differs')
    p.require(view['cost']['estimated_reserved_total_usd']=='39.923258' and view['cost']['remaining_usd']=='10.076742'
        and view['token_estimate_usd']=='0.335705' and view['cost']['child_estimated_reserved_usd']=='1.636413'
        and view['unknown_or_unsent_child_reserve_usd']=='0.000000' and not view['cost']['child_counted_twice'],
        'Retained envelope accounting differs')
    for path,digest in {**ready['record']['implementation'],**plan['import_snapshot']['source_file_sha256']}.items():
        p.require(p.digest(p.ROOT/path)==digest,'Frozen implementation/source changed: '+path)
    ledgers={path:p.digest(p.ROOT/path) for path in e.history.DiskHistory().ledgers()}
    p.require(ledgers==cli['ledger_sha256'] and len(ledgers)==24 and
        all(ledgers[path]==digest for path,digest in guard['ledgers'].items()),'Actual ledger preservation failed')
    artifacts=set(ready['record']['implementation'])|{
        live.READY,live.TERMINAL,'data/audit/saved_extension_v1_preflight.json',
        'data/audit/saved_extension_v1_readout.json','data/audit/saved_extension_v1_cli_verified.json',
        'data/audit/saved_extension_v1_observed_progress.jsonl',
        'scripts/saved_extension_report_v1.py','scripts/verify_saved_extension_closeout_v1.py',
        'docs/SAVED_EXTENSION_V1_EN.md','docs/SAVED_EXTENSION_V1_ZH.md',
        'reports/saved_extension_v1/MEASURED_EN.md','reports/saved_extension_v1/MEASURED_ZH.md'}
    receipt={'version':'saved-extension-v1-closed-verified','verified_at':e.now().isoformat(),
        'unit_id':live.UNIT,'actual_calls':24,'candidate_calls':0,'retries':0,'successor':False,
        'execution_counts':view['execution_counts'],'coverage':view['coverage'],
        'cost':{**view['cost'],'token_estimate_usd':view['token_estimate_usd'],
            'unknown_or_unsent_child_reserve_usd':'0.000000','old_holds_usd':'23.000000',
            'old_envelopes_usd':['7.100000','2.000000'],'original_five_dollar_reservation_retained':True,
            'invoice_verified':False},'timing_exclusion':{'position':23,'request_id':last['id'],
            'failure':failure,'billing':last['billing'],'raw_sha256':last['capture']['raw_sha256'],
            'unit_deadline_exceeded':False,'grade_adopted':False,'provider_latency_isolated':False},
        'artifact_sha256':{path:p.digest(p.ROOT/path) for path in sorted(artifacts)},
        'inherited_protected_sha256':guard['files'],
        'selected_source_file_sha256':plan['import_snapshot']['source_file_sha256'],
        'actual_ledger_inventory_sha256':ledgers,
        'tests':{'offline_runtime':14,'offline_reporting':4,'actual_read_only_CLI':True},
        'clinical_validation':False,'bilingual_signoff':False,'policy_adoption':False,'tuning':False,
        'missing_is_zero':False,'no_regrade_or_replay_of_paid_requests':True}
    path=p.ROOT/'data/audit/saved_extension_v1_verified.json';write_new(path,receipt)
    links=0
    for name in ('docs/SAVED_EXTENSION_V1_EN.md','docs/SAVED_EXTENSION_V1_ZH.md',
        'reports/saved_extension_v1/MEASURED_EN.md','reports/saved_extension_v1/MEASURED_ZH.md'):
        doc=p.ROOT/name
        for target in re.findall(r'\]\(([^)]+)\)',doc.read_text()):
            if '://' in target:continue
            p.require((doc.parent/target).resolve().is_file(),'Broken local result link');links+=1
    p.require(ledgers=={path:p.digest(p.ROOT/path) for path in e.history.DiskHistory().ledgers()},'Ledger changed while sealing')
    print(p.encoded({'receipt':str(path.relative_to(p.ROOT)),'sha256':p.digest(path),'artifacts':len(artifacts),
        'inherited_files':len(guard['files']),'selected_source_files':len(receipt['selected_source_file_sha256']),
        'ledgers':len(ledgers),'local_links_verified':links,'cost':receipt['cost']}),flush=True)


if __name__=='__main__':main()
