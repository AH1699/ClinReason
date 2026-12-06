"""Account for the retained completed comparison once, above the old 20 ledgers."""
from copy import deepcopy
from datetime import timedelta
import json
import sqlite3
from types import SimpleNamespace
from . import saved_judge_history_v1 as old
from . import saved_answer_extension_v1 as source

p=old.p
DIRECTORY='work/saved-judge-v3-bccc8246-66ab-4898-8016-d198a37294b0'
CLAIMS=DIRECTORY+'/claims.sqlite'
CHILD=DIRECTORY+'/judge-execution.sqlite'
TERMINAL='data/audit/saved_judge_live_v3_terminal.json'
BASE=old.atomic.ticks('37.923258')


class DiskHistory(old.DiskHistory):
    def rows(self,rel,expected):
        result=super().rows(rel,expected)
        if rel==CLAIMS:
            path=p.ROOT/rel;raw,mark=self.read(rel)
            with sqlite3.connect(path.as_uri()+'?mode=ro&immutable=1',uri=True) as db:
                db.row_factory=sqlite3.Row
                db.execute('PRAGMA query_only=ON');db.execute('PRAGMA trusted_schema=OFF')
                key=dict(db.execute('SELECT key,value FROM meta'))['fixture_key']
                anchor,claims=old.atomic.AdmissionWriter.audit(SimpleNamespace(store=SimpleNamespace(key=key)),db)
                result['_audited']={'anchor':anchor,'claims':claims}
            p.require(self.read(rel)==(raw,mark),'Retained unit changed during read')
        return result


def snapshot(reader,own=()):
    guard=source.protected()
    inventory=reader.ledgers()
    p.require(set(inventory)==set(guard['ledgers'])|set(own) and not set(guard['ledgers'])&set(own),
              'Unexpected ledger or own/historical overlap')
    # These two files are excluded only from the older 20-ledger derivation,
    # then explicitly audited and counted below. They are not uncharged own files.
    prior=old.snapshot(reader,(*own,CLAIMS,CHILD))
    sealed=reader.rows(CLAIMS,guard['ledgers'][CLAIMS]);child=reader.rows(CHILD,guard['ledgers'][CHILD])
    audited=sealed['_audited'];claims=audited['claims']
    p.require(audited['anchor']==prior and len(claims)==1,'Prior closed comparison anchor differs')
    claim=next(iter(claims.values()))
    p.require(claim['state']=='fixture_completed' and claim['reserve']==old.atomic.ticks('2.000000') and
              claim['fixture_only'] is False,'Retained real completed comparison changed')
    terminal=p.read(p.ROOT/TERMINAL)
    meta=json.loads(next(x['value'] for x in child['meta'] if x['key']=='unit'))
    records=[json.loads(x['data']) for x in child['requests']]
    p.require(meta['closed'] is True and meta==terminal['snapshot']['unit'] and
              records==terminal['snapshot']['requests'] and len(records)==12 and
              all(x['state']=='accepted' for x in records),'Prior child journal/terminal differs')
    total=old.atomic.ticks(prior['budget']['estimated_reserved_total_usd'])+claim['reserve']
    p.require(total==BASE and old.atomic.ticks(guard['budget']['estimated_reserved_total_usd'])==BASE,
              'Retained prior envelope must be counted exactly once')
    tokens=set(prior['identity_tokens'])|old.string_tokens(sealed)|old.string_tokens(child)
    for row in records:tokens.update(p.sha(row[k]) for k in ('id','payload_sha256'))
    budget=deepcopy(guard['budget'])
    p.require(old.atomic.ticks(budget['remaining_usd'])==old.atomic.ticks('50.000000')-total,
              'Current headroom differs')
    p.require(reader.ledgers()==inventory,'Concurrent ledger inventory change')
    return json.loads(p.encoded({'version':'saved-extension-history-v1','previous_anchor':prior,
        'protected_sha256':guard['files'],'ledger_inventory':sorted(guard['ledgers']),
        'historical_ledger_sha256':guard['ledgers'],'identity_tokens':sorted(tokens),
        'budget':budget,'retained_prior_comparison_claim':claim,
        'prior_unit_child_counted_twice':False,'historical_holds_released':False}))


def inspect(reader,clock,own=()):
    issued=old.liability._clock(clock())
    first=snapshot(reader,own);second=snapshot(reader,own)
    p.require(first==second,'Concurrent source/liability/identity change')
    expires=issued+timedelta(seconds=300)
    p.require(issued<=old.liability._clock(clock())<expires,'Historical inspection expired or clock reversed')
    return first,{'issued_at':issued.isoformat(),'expires_at':expires.isoformat(),'sha256':p.sha(first)}


check_jobs=old.check_jobs
