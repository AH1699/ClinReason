"""One named retained-risk policy. OFFLINE implementation, no live activation.

Frozen epoch code, sender, rows and replay generations stay untouched. The only
installation below replaces the epoch guard inside registered isolated stores;
real-project opt-in is explicitly denied. No supplier or transport is invoked.
"""
from contextlib import contextmanager
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sqlite3
import tempfile
from unittest.mock import patch

from . import allowance_enforcement_v1 as epoch
from . import shared_operator_v1 as op

c, p, s = op.owned, op.policy, op.owned.semantic
ROOT = Path(__file__).resolve().parents[2]
SELF = 'benchmark/partner_beta/held_unknown_policy.py'
VERSION = 'named-closed-held-uncertainty-offline-1'
FIELD = 'closed_unknown_carry'
UID = 'medsafe019-en-exposure-observation-m3'
RID = '6f4fafb6b636aca82b391492a95ff08fca0e854455f64c0228d06669fdcb90a8'
SUMMARY = 'data/audit/exposure_observation_closeout.json'
SUMMARY_SHA = 'fbac6399527989d7a1b195abcbc89a44ad78acde120fcc4871d7b7caa1f6dda4'
ARCHIVE = 'data/fixtures/shared_operator_v1/' + UID
_guard = epoch.guard
_sources = op.sources
_projections = {}


def _pinned(path, wanted):
    file = ROOT / path
    p.require(file.resolve() == file and file.is_file(), 'Unlinked evidence file required')
    raw = file.read_bytes()
    p.require(hashlib.sha256(raw).hexdigest() == wanted, 'Held-uncertainty evidence changed')
    return raw


def evidence():
    """Read the fixed, already authenticated closure; never renew or run it."""
    summary = json.loads(_pinned(SUMMARY, SUMMARY_SHA))
    artifacts = summary['archive_artifact_sha256']
    for name, wanted in artifacts.items():
        _pinned(ARCHIVE + '/' + name, wanted)
    registration = json.loads((ROOT / ARCHIVE / 'registration.json').read_bytes())
    pins = json.loads(registration['source_json'])
    p.require(len(pins) == 71, 'Original execution source set changed')
    for path, wanted in pins.items(): _pinned(path, wanted)
    origin = 'data/provenance/shared_operator_v1/' + UID + '/closed.json'
    _pinned(origin, summary['closure_index_sha256'])
    with sqlite3.connect((ROOT / ARCHIVE / 'execution.sqlite').as_uri() + '?mode=ro&immutable=1', uri=True) as db:
        db.execute('PRAGMA query_only=ON'); db.execute('PRAGMA trusted_schema=OFF')
        tables = {name: {key: json.loads(raw) for key, raw in db.execute('SELECT id,data FROM ' + name)}
                  for name in ('units', 'requests', 'operations')}
        events = list(db.execute('SELECT seq,body,hash FROM events ORDER BY seq'))
    # Check bytes again after reading, not a stale path or caller-selected target.
    _pinned(ARCHIVE + '/execution.sqlite', artifacts['execution.sqlite'])
    unit, request = tables['units'][UID], tables['requests'][RID]
    p.require(unit['state'] == 'closed_uncertain' and unit['reserve'] == 230000 and
              request['state'] == 'unknown' and request['unit'] == UID and request['exposure'] == 229119 and
              request['value'] is None and request['outcome'] is None and
              request['payload_sha256'] == '4ed305a865bbfff3bdc26d8c093b0cb317f89c35f5b731aa9ab8a01fa6e8a8d9',
              'Only the approved exact held unknown')
    closure = json.loads((ROOT / ARCHIVE / 'closure.json').read_bytes())
    p.require(unit['closure'] == p.sha(closure) and closure['request_sha256'][RID] == p.sha(request),
              'Original closure does not bind the request')
    parent = {'tables': tables, 'event_count': len(events), 'journal_tail': events[-1][2],
              'combined_usd': summary['allowance']['combined_monitoring_usd']}
    binding = {'version': VERSION, 'unit_id': UID, 'request_id': RID,
               'unit_sha256': p.sha(unit), 'request_sha256': p.sha(request),
               'payload_sha256': request['payload_sha256'], 'closure_sha256': artifacts['closure.json'],
               'source_sha256': p.sha(pins), 'parent_sha256': p.sha(parent),
               'summary_sha256': SUMMARY_SHA, 'outer_micro_usd': 230000, 'child_micro_usd': 229119}
    return {'binding': binding, 'parent': parent,
            'pins': {**pins, SUMMARY: SUMMARY_SHA, origin: summary['closure_index_sha256'],
                     **{ARCHIVE + '/' + n: h for n, h in artifacts.items()}}}


def binding(): return evidence()['binding']


def sources():
    return {**_sources(), **evidence()['pins'], SELF: op.p.digest(ROOT / SELF)}


def _decision(snapshot, inherited, plan, parent, request_id):
    """Same predicate for native evidence and explicitly isolated projections.

This function does not authenticate caller data or confer a permit. guard()
supplies only source-bound, coordinator-authenticated values to it.
"""
    p.require(plan['new_grant']['parent'] == parent, 'Complete held parent required')
    bank = snapshot['tables']; prior = parent['tables']
    for name, rows in prior.items():
        p.require(all(bank[name].get(k) == v for k, v in rows.items()), 'Held parent row changed')
    n = parent['event_count']; events = snapshot['events']
    p.require(type(n) is int and 0 < n <= len(events) and events[n-1]['hash'] == parent['journal_tail'],
              'Held parent event prefix changed')
    prefix = {name: {} for name in prior}
    for event in events[:n]:
        row = json.loads(event['body'])['row']; prefix[row['table']][row['key']] = row['value']
    p.require(prefix == prior and all(u['state'] in ('closed', 'closed_uncertain') and u['closure']
              for u in prior['units'].values()) and
              all(o['state'] == 'acknowledged' for o in prior['operations'].values()),
              'Incomplete or active held parent')
    target = bank['requests'][request_id]; unit = bank['units'][UID]
    p.require(target == prior['requests'][request_id] and target['unit'] == UID and
              target['state'] == 'unknown' and target['exposure'] == 229119 and
              unit == prior['units'][UID] and unit['state'] == 'closed_uncertain' and
              unit['reserve'] == 230000 and unit['closure'], 'Held target or liability changed')
    attributed = {u['unit_id'] for u in inherited['units']}
    unknown = [r['id'] for r in bank['requests'].values() if r['unit'] in attributed and r['state'] == 'unknown']
    p.require(set(unknown) == set(inherited['new_unknown_requests']), 'Uncertainty inventory changed')
    p.require(request_id in unknown, 'Approved target missing from uncertainty inventory')
    remaining = sorted(set(unknown) - {request_id})
    risk = snapshot['accounting']
    foreign = set(bank['units']) - set(prior['units']) - {plan['run_id']}
    blocked = bool(remaining or foreign or risk['financial_uncertainty'] or risk['pending_acknowledgements'] or
                   inherited['cap_exceeded'] or any(u['uncovered_child_excess'] for u in inherited['units']))
    # Original uncertainty and accounting remain visible, NEVER set false.
    result = deepcopy(inherited)
    result['held_unknown_policy'] = {
        'version': VERSION, 'native_binding': binding(),
        'remaining_blocking_unknowns': remaining, 'blocking_financial_uncertainty': blocked,
        'uncertainty_retained': True, 'hold_released': False, 'retry_permitted': False,
        'actual_native_admission': False,
    }
    return result


def assess_native(snapshot, inherited, plan):
    """Read-only native evidence decision; NOT an installation/admission API."""
    fixed = evidence()
    p.require(plan.get(FIELD) == fixed['binding'], 'Exact named policy binding required')
    return _decision(snapshot, inherited, plan, fixed['parent'], RID)


def guard(record, snapshot, plan, at, *, reserve=0):
    if FIELD not in plan:
        return _guard(record, snapshot, plan, at, reserve=reserve)
    # Offline approval must not accidentally become a real activation seam.
    p.require(record.domain == epoch.ISOLATED and c._ISOLATED_INSTALLATIONS.get(record.project_id) is record and
              record.root.is_relative_to(Path(tempfile.gettempdir()).resolve()) and
              not record.root.is_relative_to(ROOT), 'Offline isolated policy only; no native activation')
    expected = _projections.get((record.project_id, id(record)))
    p.require(expected is not None and expected['record'] is record, 'No registered isolated policy projection')
    p.require(plan.get(FIELD) == binding() and plan == c._load(record.plans_json).get(plan['run_id']) and
              plan['sources_sha256'] == c._load(record.source_json) == sources(), 'Policy/source/installed plan changed')
    inherited = epoch.assessment(record, snapshot, plan)
    result = _decision(snapshot, inherited, plan, expected['parent'], expected['request_id'])
    p.require(at >= p.timestamp(result['effective_at']) and type(reserve) is int and
              not result['held_unknown_policy']['blocking_financial_uncertainty'] and
              0 <= reserve <= p.ticks(result['new_remaining_usd']), 'Held policy budget or uncertainty stop')
    return result


@contextmanager
def isolated_projection(record, parent):
    """Register one already-closed fixture projection, never real clearance.

It is deliberately labelled isolated: fixture accounts/request IDs and parent
are not asserted identical to native provenance. Native binding stays exact and
is checked separately. All projection rows must first exist in the actual
temporary coordinator journal; this API cannot author or alter those rows.
"""
    p.require(record.domain == epoch.ISOLATED and c._ISOLATED_INSTALLATIONS.get(record.project_id) is record and
              record.root.is_relative_to(Path(tempfile.gettempdir()).resolve()) and
              not record.root.is_relative_to(ROOT), 'Isolated projection registration only')
    store = op.JoinedStore(record, c._ISOLATED_INSTALLATIONS)
    actual = s.frozen_parent(store.snapshot())
    p.require(parent == actual, 'Projection must be the complete authenticated closed parent')
    rows = [r for r in actual['tables']['requests'].values() if r['unit'] == UID]
    p.require(len(rows) == 1 and rows[0]['state'] == 'unknown' and rows[0]['exposure'] == 229119 and
              actual['tables']['units'][UID]['reserve'] == 230000 and
              actual['tables']['units'][UID]['state'] == 'closed_uncertain', 'Exact isolated retained-risk scenario required')
    key = (record.project_id, id(record))
    p.require(key not in _projections, 'No replaced policy projection')
    _projections[key] = {'record': record, 'parent': deepcopy(parent), 'request_id': rows[0]['id']}
    try: yield
    finally: _projections.pop(key, None)


@contextmanager
def offline_scope():
    """Use the existing coordinator epoch hook only; never install a sender."""
    p.require(epoch.guard is _guard and op.sources is _sources and not _projections and
              not c._APPLICATION_INSTALLATIONS and not op._PRODUCTION_OPERATORS and
              not op._PRODUCTION_TRANSPORTS and not op._RUNNING and not op._MUTEX.locked(),
              'No concurrent/native policy installation')
    with patch.object(epoch, 'guard', guard), patch.object(op, 'sources', sources):
        try: yield
        finally:
            p.require(not _projections and not op._RUNNING and not c._APPLICATION_INSTALLATIONS,
                      'Policy scope must close before returning')
