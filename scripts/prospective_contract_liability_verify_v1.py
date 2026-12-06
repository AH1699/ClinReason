"""Read-only preservation verification and proposal index; never starts a run."""
import json
from benchmark.partner_beta import finer_stage_contract_v3 as c
from benchmark.partner_beta import partner_liability_binding_v1 as liability

AUDIT='data/audit/judge_output_contract_audit_v1_verified.json'
AUDIT_SHA='93c25eaa89dea37ef98874a282d34e2e28c8725286349c4e3fc901225b193d74'


def tree(path):
    files={str(f.relative_to(path)):c.v1.digest(f) for f in sorted(path.rglob('*')) if f.is_file()}
    return {'files':len(files),'sha256':c.v1.sha(files)}


def verify():
    root=c.v1.ROOT
    c.v1.require(c.v1.digest(root/AUDIT)==AUDIT_SHA,'Prior audit receipt changed')
    audit=c.v1.read(root/AUDIT);counts={}
    for name in ('artifact_sha256','frozen_source_sha256','historical_ledger_sha256','preserved_receipt_sha256'):
        for rel,h in audit[name].items():c.v1.require(c.v1.digest(root/rel)==h,'Prior audit binding changed: '+rel)
        counts['prior_audit_'+name]=len(audit[name])
    for rel in audit['preserved_receipt_sha256']:
        record=c.v1.read(root/rel)
        bindings=record.get('source_sha256',record.get('artifact_sha256',{}))
        c.v1.require(bool(bindings),'Empty preserved receipt')
        for path,h in bindings.items():c.v1.require(c.v1.digest(root/path)==h,'Historical source changed: '+path)
        counts[rel]=len(bindings)
    trees={rel:tree(root/rel) for rel in audit['preserved_run_trees']}
    c.v1.require(trees==audit['preserved_run_trees'],'Saved run tree changed')
    proposal=c.build();index=[]
    for e in proposal['payloads']:
        c.validate(c.fixture(e['packet'],e['supplements']),e['packet'],e['supplements'])
        index.append({'packet_id':e['packet_id'],'stage':e['packet']['scoring_stage'],
                      'packet_sha256':c.v1.sha(e['packet']),'supplements_sha256':c.v1.sha(e['supplements']),
                      'payload_sha256':e['payload_sha256'],
                      'schema_sha256':c.v1.sha(e['payload']['response_format']['schema'])})
    budget=liability.collect()
    return {'version':'prospective-contract-liability-verification-v1','role':'offline_only_not_an_admission',
            'contract_version':c.VERSION,'payload_index':index,'preserved_audit_receipt_sha256':AUDIT_SHA,
            'preserved_binding_counts':counts,'preserved_run_trees':trees,
            'liability_policy_sha256':liability.POLICY_SHA,'liabilities':budget['liabilities'],
            'ledger_inventory_files_guarded':budget['ledger_files_guarded'],
            'liability_evidence_files_guarded':len(budget['evidence_sha256'])-1,
            'new_calls':0,'new_estimate_usd':'0.000000','new_reservation_usd':'0.000000',
            'historical_results_promoted':0,'production_enabled':False,'rescores':0,
            'live_contract_enforcement_tested':False,'atomic_production_admission_implemented':False,
            'partner_access_received':False,'beta_deadline_utc':'2026-11-13T01:24:00Z'}


if __name__=='__main__':print(json.dumps(verify(),ensure_ascii=False,indent=2,sort_keys=True))
