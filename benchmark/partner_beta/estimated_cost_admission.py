"""Prospective estimated-cost policy under the owner's unchanged $50 epoch.

The two named closed risks remain unknown and fully held. New uncertainty,
unbounded exposure, duplicates and concurrent work still stop. This is not a
sender, installation, settlement or source of authority for a closed resend.
"""
from copy import deepcopy
from functools import lru_cache
import json
import sqlite3

from . import corrected_report_live as previous

p, c, allowance = previous.p, previous.c, previous.carry.allowance
t = allowance.p
VERSION = 'conservative-estimated-cost-admission-1'
SELF = 'benchmark/partner_beta/estimated_cost_admission.py'
APPROVAL = 'data/proposals/conservative_estimate_authority_v1.json'
APPROVAL_SHA = '134ec7efb43e63615b614beac564133654c76982f088e548805c96451a30357f'
ORIGIN = 'data/provenance/shared_operator_v1/corrected-report-discrimination-v1/closed.json'
ORIGIN_SHA = '5d898221d5dc0130a3a3528d9bdc0c1af394ae6c537cd9359521d8f3d3d5a647'
ARCHIVE = 'data/fixtures/shared_operator_v1/corrected-report-discrimination-v1'
LEDGER_SHA = '0a547e41720f620745d5f571b373a422edcc79a028510f6270394bc8c233cf76'
FIELD = 'conservative_estimated_cost_policy'


def checked(path, digest):
    p.require(p.digest(p.ROOT / path) == digest, 'Estimated-cost evidence changed: ' + path)
    return p.read(p.ROOT / path)


def approval():
    a = checked(APPROVAL, APPROVAL_SHA)
    p.require(a['fresh_cap_usd'] == '50.000000' and a['retained_fresh_exposure_usd'] == '0.360000' and
              a['starting_remaining_usd'] == '49.640000' and a['actual_charges_unknown'] is True and
              a['same_allowance_epoch'] == allowance.authority()['epoch_id'] and
              a['no_hold_release_settlement_epoch_reset_or_historical_regrade'] and
              a['no_resend_closed_or_uncertain'], 'Exact estimate authority and existing epoch required')
    return a


@lru_cache(maxsize=1)
def _facts_json():
    a = approval(); seal = checked(ORIGIN, ORIGIN_SHA)
    pins = {**seal['source_sha256'], ORIGIN: ORIGIN_SHA, APPROVAL: APPROVAL_SHA}
    pins.update({ARCHIVE + '/' + k: v for k, v in seal['artifact_sha256'].items()})
    for path, digest in pins.items():
        p.require(p.digest(p.ROOT / path) == digest, 'Preserved estimate source changed: ' + path)
    registration = checked(ARCHIVE + '/registration.json', seal['registration_sha256'])
    path = p.ROOT / ARCHIVE / 'execution.sqlite'
    p.require(p.digest(path) == LEDGER_SHA, 'Exact complete estimate parent required')
    with sqlite3.connect(path.as_uri() + '?mode=ro&immutable=1', uri=True) as db:
        db.execute('PRAGMA query_only=ON'); db.execute('PRAGMA trusted_schema=OFF')
        metadata = json.loads(db.execute("SELECT value FROM meta WHERE key='project'").fetchone()[0])
        tables = {n: {k: json.loads(v) for k, v in db.execute('SELECT id,data FROM ' + n)}
                  for n in ('units', 'requests', 'operations')}
        events = list(db.execute('SELECT seq,body,hash FROM events ORDER BY seq'))
    closure = checked(ARCHIVE + '/closure.json', seal['artifact_sha256']['closure.json'])
    risk = closure['financial_uncertainty']
    p.require(risk == a['prior_financial_uncertainty_retained'] and len(risk) == 2 and
              len(events) == 423 and len(tables['units']) == 11 and len(tables['requests']) == 27 and
              all(o['state'] == 'acknowledged' for o in tables['operations'].values()),
              'Complete closed estimate baseline differs')
    for rid in risk:
        request = tables['requests'][rid]; unit = tables['units'][request['unit']]
        p.require(unit['state'] == 'closed_uncertain' and unit['reserve'] == 180000 and
                  request['exposure'] == 171885 and request['state'] in ('accepted', 'rejected') and
                  risk[rid]['settlement_proven'] is False and
                  p.sha(request['outcome']) == risk[rid]['outcome_sha256'], 'Held risk changed')
    return p.encoded({'registration': registration, 'metadata': metadata, 'pins': pins, 'risk': risk,
        'parent': {'tables': tables, 'event_count': 423, 'journal_tail': events[-1][2],
                   'combined_usd': '81.613258'}})


def facts(): return json.loads(_facts_json())


def sources():
    approval(); pins = facts()['pins']
    for path, digest in pins.items():
        p.require(p.digest(p.ROOT / path) == digest, 'Preserved estimate source changed: ' + path)
    return {**pins, SELF: p.digest(p.ROOT / SELF)}


def binding():
    return {'version': VERSION, 'approval_sha256': APPROVAL_SHA,
        'protected_parent_sha256': p.sha(facts()['parent']),
        'retained_risks_sha256': p.sha(approval()['prior_financial_uncertainty_retained'])}


def classify(snapshot, run_id):
    fixed = facts(); parent = fixed['parent']; old = parent['tables']; bank = snapshot['tables']
    p.require(type(run_id) is str and run_id and run_id not in old['units'],
              'Only a distinct prospective unit; no closed reopening')
    for name, rows in old.items():
        p.require(all(bank[name].get(k) == v for k, v in rows.items()), 'Retained history/hold changed')
    n = parent['event_count']; events = snapshot['events']
    p.require(len(events) >= n and events[n-1]['hash'] == parent['journal_tail'], 'Estimate journal prefix differs')
    prefix = {name: {} for name in old}
    for event in events[:n]:
        row = c.strict_json(event['body'].encode(), 32 * 1024 * 1024)['row']
        prefix[row['table']][row['key']] = row['value']
    p.require(prefix == old, 'Estimate parent omits history')
    # Original allowance arithmetic/cutover, never the newer retained-risk baseline.
    inherited = allowance.assess(snapshot, previous.previous.facts()['parent'])
    risk = snapshot['accounting']; blockers = []
    if risk['financial_uncertainty'] != fixed['risk']: blockers.append('new_or_changed_financial_uncertainty')
    if risk['pending_acknowledgements']: blockers.append('pending_acknowledgements')
    if inherited['new_unknown_requests']: blockers.append('uncertain_delivery')
    if inherited['cap_exceeded']: blockers.append('allowance_exceeded')
    if any(x['uncovered_child_excess'] for x in inherited['units']): blockers.append('uncovered_child')
    new_units = {k: v for k, v in bank['units'].items() if k not in old['units']}
    if any(type(u['reserve']) is not int or u['reserve'] <= 0 for u in new_units.values()):
        blockers.append('unbounded_unit_exposure')
    if any(k != run_id and (u['state'] not in ('closed', 'closed_uncertain') or not u['closure'])
           for k, u in new_units.items()): blockers.append('other_active_or_unclosed_unit')
    if run_id in new_units and new_units[run_id]['state'] in ('closed', 'closed_uncertain'):
        blockers.append('consumed_unit')
    if any(r['state'] in ('unknown', 'rejected') for r in bank['requests'].values() if r['unit'] == run_id):
        blockers.append('current_terminal_failure_no_resume')
    for field in ('logical', 'semantic', 'payload_sha256'):
        # Exact old rows can include historically planned repeats. They remain
        # immutable; only new claims are tested against history and each other.
        old_values = {r[field] for r in old['requests'].values()}
        values = [r[field] for key, r in bank['requests'].items() if key not in old['requests']]
        if old_values.intersection(values) or len(values) != len(set(values)):
            blockers.append('duplicate_' + field)
    return {**deepcopy(inherited), 'estimated_cost_policy': {
        'version': VERSION, 'binding': binding(), 'retained_request_ids': sorted(fixed['risk']),
        'blocking_reasons': blockers, 'blocking_financial_uncertainty': bool(blockers),
        'original_uncertainty_retained': True, 'hold_released': False,
        'actual_charges_unknown': True, 'actual_admission': False}}


def check(snapshot, run_id, at, *, reserve=0):
    result = classify(snapshot, run_id)
    p.require(type(reserve) is int and reserve >= 0 and at >= t.timestamp(result['effective_at']) and
              not result['estimated_cost_policy']['blocking_financial_uncertainty'] and
              reserve <= t.ticks(result['new_remaining_usd']),
              'Estimated-cost budget or uncertainty stop: ' + ','.join(
                  result['estimated_cost_policy']['blocking_reasons']))
    return result


def carry(snapshot, plan, *, sending=None):
    p.require(plan.get(FIELD) == binding(), 'Exact estimated-cost policy binding required')
    result = check(snapshot, plan['run_id'], t.timestamp(plan['manifest']['created_at']))
    own = [r for r in snapshot['tables']['requests'].values() if r['unit'] == plan['run_id']]
    p.require(all(r['state'] == 'accepted' or (r['id'] == sending and r['state'] in ('reserved', 'dispatched'))
                  for r in own), 'Current request cannot be carried or resumed')
    return result
