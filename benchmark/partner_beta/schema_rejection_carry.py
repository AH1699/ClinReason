"""Owner-approved, request-specific prospective carry; no installation or send.

Original flags, rows, holds and epoch remain unchanged. This computes a separate
blocking classification for the exact closed rejection. A native caller must
authenticate its snapshot and invoke check in the existing atomic lifecycle.
"""
from copy import deepcopy
from functools import lru_cache
import json
import sqlite3

from . import action_observation_live as closed

p, c, allowance = closed.p, closed.c, closed.allowance
t = allowance.p
VERSION = 'named-schema-rejection-carry-1'
SELF = 'benchmark/partner_beta/schema_rejection_carry.py'
APPROVAL = 'data/proposals/closed_schema_rejection_carry_approval_v1.json'
APPROVAL_SHA = '3ba9d821b4f834ebf6ce4144c87b8fb8ff458501081e2615080d2476d6e08850'
ORIGIN = 'data/provenance/shared_operator_v1/action-observation-eight-records-v1/closed.json'
ORIGIN_SHA = '151382f7a416c92fac162e9767d1de47457cb52866ba86b9b93b10998b1fd9ec'
ARCHIVE = 'data/fixtures/shared_operator_v1/action-observation-eight-records-v1'
UID = 'action-observation-eight-records-v1'
RID = '30f56eb3534a4f40fcbc3befea0bb319a09a065ca2e6c4caecc72fd2fb0fe740'
NEXT_UID = 'corrected-report-discrimination-v1'
LEDGER_SHA = 'ceb51ab4f3bc9255c32e2284b04edac5b701febbb4c9454d0b7b52608fcec627'
FIELD = 'named_schema_rejection_carry'


def checked(path, digest):
    p.require(p.digest(p.ROOT / path) == digest, 'Carry evidence changed: ' + path)
    return p.read(p.ROOT / path)


def approval():
    a = checked(APPROVAL, APPROVAL_SHA)
    proposal = checked(a['approved_proposal']['path'], a['approved_proposal']['sha256'])
    p.require(a['owner_reply'] == 'Ok' and a['target'] == proposal['target'] and
              a['target']['unit_id'] == UID and a['target']['request_id'] == RID and
              a['target']['ledger_sha256'] == LEDGER_SHA, 'Exact owner-approved target required')
    return a


@lru_cache(maxsize=1)
def _facts_json():
    a = approval(); seal = checked(ORIGIN, ORIGIN_SHA)
    pins = {**seal['source_sha256'], ORIGIN: ORIGIN_SHA, APPROVAL: APPROVAL_SHA,
        a['approved_proposal']['path']: a['approved_proposal']['sha256']}
    pins.update({ARCHIVE + '/' + k: v for k, v in seal['artifact_sha256'].items()})
    for path, digest in pins.items():
        p.require(p.digest(p.ROOT / path) == digest, 'Closed carry source changed: ' + path)
    registration = checked(ARCHIVE + '/registration.json', seal['registration_sha256'])
    path = p.ROOT / ARCHIVE / 'execution.sqlite'
    p.require(p.digest(path) == LEDGER_SHA, 'Exact closed carry archive required')
    with sqlite3.connect(path.as_uri() + '?mode=ro&immutable=1', uri=True) as db:
        db.execute('PRAGMA query_only=ON'); db.execute('PRAGMA trusted_schema=OFF')
        metadata = json.loads(db.execute("SELECT value FROM meta WHERE key='project'").fetchone()[0])
        tables = {n: {k: json.loads(v) for k, v in db.execute('SELECT id,data FROM ' + n)}
                  for n in ('units', 'requests', 'operations')}
        events = list(db.execute('SELECT seq,body,hash FROM events ORDER BY seq'))
    closure = checked(ARCHIVE + '/closure.json', a['target']['closure_sha256'])
    unit, request = tables['units'][UID], tables['requests'][RID]
    p.require(p.sha(unit) == a['target']['unit_sha256'] and p.sha(request) == a['target']['request_sha256'] and
        p.sha(request['outcome']) == a['target']['outcome_sha256'] and
        p.sha(request['context']['payload']) == request['payload_sha256'] == a['target']['payload_sha256'] and
        p.sha(unit['plan']) == a['target']['plan_sha256'] and unit['closure'] == p.sha(closure) and
        unit['state'] == 'closed_uncertain' and unit['reserve'] == 180000 and
        request['state'] == 'rejected' and request['exposure'] == 171885 and
        request['outcome']['http_status'] == 400, 'Named closure/request/hold differs')
    risk = closure['financial_uncertainty']
    p.require(set(risk) == {RID} and risk[RID]['status'] == 'unresolved' and
              risk[RID]['reason'] == 'unattributable_usage_or_fees' and
              risk[RID]['settlement_proven'] is False and len(events) == 402 and
              len(tables['units']) == 10 and len(tables['requests']) == 26,
              'Exact closed financial inventory required')
    prefix = {name: {} for name in tables}
    for _, body, _ in events:
        row = c.strict_json(body.encode(), 32 * 1024 * 1024)['row']
        prefix[row['table']][row['key']] = row['value']
    p.require(prefix == tables and all(o['state'] == 'acknowledged' for o in tables['operations'].values()),
              'Incomplete carry archive')
    return p.encoded({'registration': registration, 'metadata': metadata, 'pins': pins, 'risk': risk,
        'parent': {'tables': tables, 'event_count': 402, 'journal_tail': events[-1][2],
                   'combined_usd': '81.433258'}})


def facts(): return json.loads(_facts_json())


def sources():
    approval(); pins = facts()['pins']
    for path, digest in pins.items():
        p.require(p.digest(p.ROOT / path) == digest, 'Preserved carry source changed: ' + path)
    return {**pins, SELF: p.digest(p.ROOT / SELF)}


def binding():
    return {'version': VERSION, 'approval_sha256': APPROVAL_SHA,
            'target': approval()['target'], 'complete_parent_sha256': p.sha(facts()['parent'])}


def classify(snapshot, run_id):
    """Preserve original assessment; annotate only the named carried risk.

    Pure assessment of caller data, not provenance authentication or clearance.
    Complete historical rows/prefix and native-source checks are mandatory too.
    """
    p.require(run_id == NEXT_UID, 'Only the separately specified distinct test')
    fixed = facts(); parent = fixed['parent']; old = parent['tables']; bank = snapshot['tables']
    for name, rows in old.items():
        p.require(all(bank[name].get(k) == v for k, v in rows.items()), 'Retained history/hold changed')
    n = parent['event_count']; events = snapshot['events']
    p.require(len(events) >= n and events[n-1]['hash'] == parent['journal_tail'], 'Carry journal prefix differs')
    prefix = {name: {} for name in old}
    for event in events[:n]:
        row = c.strict_json(event['body'].encode(), 32 * 1024 * 1024)['row']
        prefix[row['table']][row['key']] = row['value']
    p.require(prefix == old, 'Carry parent omits history')
    # Keep the original epoch cutover and arithmetic, NOT the later carry parent.
    inherited = allowance.assess(snapshot, closed.facts()['parent'])
    risk = snapshot['accounting']; blockers = []
    if risk['financial_uncertainty'] != fixed['risk']: blockers.append('new_or_changed_financial_uncertainty')
    if risk['pending_acknowledgements']: blockers.append('pending_acknowledgements')
    if inherited['new_unknown_requests']: blockers.append('new_unknown_request')
    if inherited['cap_exceeded']: blockers.append('allowance_exceeded')
    if any(x['uncovered_child_excess'] for x in inherited['units']): blockers.append('uncovered_child')
    if set(bank['units']) - set(old['units']) - {run_id}: blockers.append('foreign_unit')
    if any(r['unit'] != run_id for k, r in bank['requests'].items() if k not in old['requests']):
        blockers.append('foreign_request')
    if any(r['state'] in ('unknown', 'rejected') for r in bank['requests'].values() if r['unit'] == run_id):
        blockers.append('new_terminal_failure_no_resume')
    return {**deepcopy(inherited), 'schema_rejection_carry': {
        'version': VERSION, 'binding': binding(), 'carried_request_ids': [RID],
        'blocking_reasons': blockers, 'blocking_financial_uncertainty': bool(blockers),
        'original_uncertainty_retained': True, 'hold_released': False,
        'actual_charge_usd': None, 'actual_admission': False}}


def check(snapshot, run_id, at, *, reserve=0):
    result = classify(snapshot, run_id)
    p.require(type(reserve) is int and reserve >= 0 and at >= t.timestamp(result['effective_at']) and
        not result['schema_rejection_carry']['blocking_financial_uncertainty'] and
        reserve <= t.ticks(result['new_remaining_usd']), 'Named carry budget or new uncertainty stop')
    return result


def carry(snapshot, plan, *, sending=None):
    p.require(plan.get(FIELD) == binding() and plan['run_id'] == NEXT_UID,
              'Exact approved carry binding required')
    result = check(snapshot, plan['run_id'], t.timestamp(plan['manifest']['created_at']))
    old = facts()['parent']; bank = snapshot['tables']
    expected = t.ticks(snapshot['accounting']['baseline_usd']) + sum(u['reserve'] for u in old['tables']['units'].values())
    p.require(expected == t.ticks(old['combined_usd']), 'Retained parent accounting changed')
    own = [r for r in bank['requests'].values() if r['unit'] == plan['run_id']]
    p.require(all(r['state'] == 'accepted' or (r['id'] == sending and r['state'] in ('reserved', 'dispatched'))
                  for r in own), 'Current request cannot be carried or resumed')
    return result
