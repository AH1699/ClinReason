"""Offline before/after measurements through unchanged inert HTTP boundaries."""
from pathlib import Path
from statistics import median
import argparse
import json

from benchmark.partner_beta import finer_boundary_v1 as n
from tests.finer_boundary_fixtures_v1 import evidence_scope,measured_first_request

RECEIPT='data/audit/finer_live_v3_closed_verified.json'
RECEIPT_SHA='66b3fb1d64b6a16a7a1e1372990c8e4dce44302bede2ef0dfef5a3264baf3376'


def preserved():
    n.p.require(n.p.digest(n.p.ROOT/RECEIPT)==RECEIPT_SHA,'Closed receipt changed')
    prior=n.p.read(n.p.ROOT/RECEIPT)
    pins={**prior['protected_sha256'],**prior['artifact_sha256'],**prior['closed_runtime_sha256'],RECEIPT:RECEIPT_SHA}
    for name,want in pins.items():n.p.require(n.p.digest(n.p.ROOT/name)==want,'Preserved source/history changed: '+name)
    return pins,prior['budget']


def measure(evidence='memory',pairs=1):
    n.p.require(evidence in ('memory','disk') and type(pairs) is int and 1<=pairs<=2,'Bounded offline measurement only')
    pins,budget=preserved();data,inventory=evidence_scope()
    disk=n.liability.DiskEvidence()
    closed_owned=tuple(sorted(name for name in pins if name.startswith('work/finer-stage-v3-coordinator/') and name.endswith('.sqlite')))
    expected=tuple(sorted((*inventory,*closed_owned)))
    n.p.require(disk.ledgers()==expected,'Actual ledger inventory changed before fixture measurement')
    def setup(h):
        h.reader.read=disk.read
        def ledgers():
            n.p.require(disk.ledgers()==expected,'Real inventory changed during disk-backed fixture measurement')
            return tuple(sorted((*inventory,*(str(f) for f in h.directory.iterdir() if n.liability.LEDGER_NAME.search(f.name)))))
        h.reader.ledgers=ledgers
    results=[]
    for pair in range(pairs):
        # AB then BA reduces fixed ordering bias; fixtures are recreated equally.
        for optimized in ((False,True) if pair%2==0 else (True,False)):
            result=measured_first_request(data,inventory,optimized,reader_setup=setup if evidence=='disk' else None)
            results.append(dict(result,pair=pair,evidence=evidence))
    n.p.require(preserved()==(pins,budget) and disk.ledgers()==expected,'Real history/inventory changed')
    before=[x for x in results if not x['optimized']];after=[x for x in results if x['optimized']]
    for a,b in zip(sorted(before,key=lambda x:x['pair']),sorted(after,key=lambda x:x['pair'])):
        n.p.require(all(a[k]==b[k] for k in ('payload_sha256','value_sha256','billing','state','lower_http_sends')), 'Outcome changed')
        n.p.require((a['fresh_calls'],b['fresh_calls'])==(7,7) and (a['snapshot_calls'],b['snapshot_calls'])==(28,14), 'Boundary/snapshot counts differ')
    btime=median(x['wall_seconds'] for x in before);atime=median(x['wall_seconds'] for x in after)
    return {'version':n.VERSION,'fixture_only':True,'evidence':evidence,'paired_trials':pairs,'results':results,
        'median_before_seconds':btime,'median_after_seconds':atime,'observed_wall_reduction_fraction':1-atime/btime,
        'real_provider_calls':0,'new_real_reservations_usd':'0.000000','actual_budget_unchanged':budget,
        'protected_files_verified':len(pins),'actual_ledger_inventory_count':len(expected),
        'fixture_historical_ledger_count':len(inventory),'closed_owned_ledgers_excluded_from_fixture_only':list(closed_owned),
        'scope':'Same frozen historical evidence, payload and lower mocked credential/HTTPS interfaces; first complete request only. Setup/closure excluded. Disk mode uses actual non-secret evidence reads and full real inventory enumeration, with the exact closed coordinator excluded ONLY from the simulated liability fixture. All real held exposure remains in actual_budget_unchanged.',
        'limits':'Not a live performance SLA or production authorization. Inert HTTP excludes network latency; source hashing, own temporary ledger audits and seven boundaries remain. No cross-boundary cache.'}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence',choices=('memory','disk'),default='memory')
    parser.add_argument('--pairs',type=int,choices=(1,2),default=1)
    args=parser.parse_args();print(json.dumps(measure(args.evidence,args.pairs),ensure_ascii=False,sort_keys=True,indent=2))
