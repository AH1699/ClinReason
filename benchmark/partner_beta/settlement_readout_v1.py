"""Finite, read-only billing interpretation for the six closed reference calls.

Historical accounting and delivery stay immutable. This module never calls
Ledger.settle(), opens a SQLite writer, reads credentials or admits transport.
Production trust is deliberately EMPTY: supplied receipt assertions are not
authentication. Synthetic reviewed evidence is accepted only in fixture mode.
"""
from collections import Counter
from contextlib import closing
from datetime import datetime
from decimal import Decimal
import hashlib
from pathlib import Path
import sqlite3
from types import MappingProxyType

from . import adapter, capture_import, live, recovery_plan, runner
from .budget import ALLOCATIONS, CAP, dollars, require, sha, ticks

VERSION = 'partner-beta-settlement-readout-v1'
CLOSEOUT = 'data/audit/partner_beta_recovery_live_closeout_v1.json'
CLOSEOUT_SHA = 'c394a313d0e77aac22b09899e21985feeae2f517e5247407bea2bdc6e4fd74fe'
RUN = 'work/partner-beta-v1/reference-002-recovery-live-v1'
SNAPSHOT = 'data/audit/partner_beta_settlement_snapshot_v1.json'
SNAPSHOT_SHA = '0b0fb7048f8dcb0f3d915d48148fd6fd7946c017336a6aa567551cb03ff43419'
# Not loaded from a receipt, CLI option, browser flag, or caller JSON. A future
# production registry needs a separately reviewed/versioned provenance decision.
PRODUCTION_REVIEWS = MappingProxyType({})


def digest_bytes(value):
    return hashlib.sha256(value).hexdigest()


def delivery(root=runner.ROOT):
    """Reconstruct six saved requests/responses without consulting mutable bills."""
    root = Path(root).resolve()
    require(runner.digest(root/CLOSEOUT) == CLOSEOUT_SHA, 'Frozen closeout changed')
    closed = runner.read(root/CLOSEOUT)
    for name, expected in closed['artifact_sha256'].items():
        require(runner.digest(root/name) == expected, 'Closeout artifact changed: '+name)
    for name, key in [(RUN, 'new_run_tree'), (recovery_plan.CLOSED, 'old_unit_tree'),
                      (capture_import.CAPTURE, 'original_capture_tree'),
                      (capture_import.OVERLAY, 'import_tree')]:
        require(recovery_plan.tree(root/name) == closed[key], 'Protected delivery tree changed')
    recovery = runner.read(root/RUN/'manifest.json')
    manifest = runner.read(root/capture_import.REFERENCE/'manifest.json')
    require(runner.digest(root/capture_import.REFERENCE/'manifest.json') == capture_import.MANIFEST_HASH, 'Original manifest changed')
    for name, expected in {**manifest['source_sha256'], **recovery['source_sha256']}.items():
        require(runner.digest(root/name) == expected, 'Frozen source changed: '+name)
    bundle = runner.panel(root)
    require(runner.schedule(bundle, manifest['candidate']['model']) == (manifest['cells'], manifest['rows']), 'Original schedule changed')
    bundle['models'][manifest['candidate']['model']] = {'provider': manifest['candidate']['provider']}
    history = {}; result = []
    for i, row in enumerate(manifest['rows'][:6]):
        folder = root/capture_import.CAPTURE if i == 0 else root/RUN/'jobs'/f'{i:04d}'
        transport = folder/'transport'
        request, cap = runner.read(transport/'request.json'), runner.read(transport/'capture.json')
        raw_bytes = (transport/'raw.bin').read_bytes()
        ctx = runner.wire.context(root, bundle, manifest['cells'], row, history)
        logical = sha({'run_manifest': capture_import.MANIFEST_HASH, 'job_id': row['id']})
        actual = capture_import.REQUEST if i == 0 else recovery['plan']['jobs'][i-1]['recovery_attempt_id']
        endpoint = ('https://generativelanguage.googleapis.com/v1beta/interactions' if ctx['provider']=='gemini'
                    else 'https://api.minimax.io/v1/chat/completions')
        require(request['request_id'] == cap['request_id'] == actual and request['payload'] == ctx['payload']
                and request['endpoint'] == endpoint and request['simulation_only'] is False
                and cap['simulation_only'] is False and cap['complete_body'] is True and cap['http_status'] == 200
                and cap['raw_sha256'] == digest_bytes(raw_bytes) and cap['response_bytes'] == len(raw_bytes), 'Capture/payload/identity changed')
        raw = adapter.strict_json(raw_bytes, 2097152)
        decoded = live.decode(row, ctx, raw, manifest)  # Validate saved structure; no new scoring.
        if i == 0:
            require(decoded == runner.read(folder/'visible-answer.json'), 'Initial decoded answer changed')
        else:
            outcome = runner.read(folder/'outcome.json')
            require(outcome['status'] == 'accepted' and outcome['result'] == decoded
                    and outcome['logical_id'] == logical and outcome['attempt_id'] == actual, 'Saved outcome changed')
        if row['kind'] == 'candidate': history[row['stage']] = decoded['text']
        result.append({'logical_id': logical, 'attempt_id': actual, 'job_id': row['id'],
            'provider': ctx['provider'], 'model': ctx['model'], 'endpoint': endpoint,
            'payload_sha256': sha(ctx['payload']), 'raw_sha256': cap['raw_sha256'],
            'provider_response_id': raw.get('id'), 'usage': raw['usage'],
            'account_project': None, 'delivery': 'complete_http200_accepted'})
    return closed, result


def capture_snapshot(root=runner.ROOT):
    """Return a one-time baseline value; caller saves it separately, never here."""
    root = Path(root).resolve(); account = capture_import.accounting(root)
    closed, identities = delivery(root)
    require(account['ledger_sha256'] == closed['ledger_sha256'], 'Not the closed pre-settlement ledger')
    for item in identities:
        events = [e for e in account['events'] if e['request_id'] == item['attempt_id']]
        sent = [e for e in events if e['action'] == 'dispatch_intent']
        done = [e for e in events if e['action'] == 'unknown_full_bound_retained']
        require(len(sent) == len(done) == 1, 'Dispatch/response evidence ambiguous')
        item.update(dispatch_at=sent[0]['at'], response_accounted_at=done[0]['at'])
    with closing(sqlite3.connect((root/recovery_plan.LEDGER).as_uri()+'?mode=ro',uri=True)) as db:
        db.row_factory=sqlite3.Row
        claims=[dict(r) for r in db.execute('SELECT * FROM partner_beta_recovery_claims ORDER BY position')]
    expected_claims=[{'logical_id':d['logical_id'],'attempt_id':d['attempt_id'],'position':i,
                     'state':'accepted','payload_hash':d['payload_sha256']} for i,d in enumerate(identities[1:],1)]
    require(claims == expected_claims, 'Permanent no-resend claims changed')
    require(capture_import.accounting(root) == account, 'Concurrent accounting change')
    return {'version': VERSION+'-snapshot', 'fixture_only': False, 'closeout_sha256': CLOSEOUT_SHA,
            'accounting': account, 'deliveries': identities, 'claims':claims, 'closed_units': True,
            'billing_evidence_at_snapshot': 'absent_all_six_holds_retained'}


def verify_snapshot(root=runner.ROOT):
    root = Path(root).resolve()
    require(runner.digest(root/SNAPSHOT) == SNAPSHOT_SHA, 'Historical accounting snapshot changed')
    snapshot = runner.read(root/SNAPSHOT)
    require(snapshot == capture_snapshot(root), 'Historical delivery/accounting mismatch')
    return snapshot


def exact_money(value):
    require(type(value) is str, 'USD amount must be a decimal string')
    amount = ticks(value)
    require(Decimal(value)*1000000 == amount, 'More than six USD decimal places')
    return amount


def timestamp(value):
    require(type(value) is str, 'Timestamp must be text')
    dt = datetime.fromisoformat(value.replace('Z', '+00:00'))
    require(dt.tzinfo is not None, 'Naive timestamp')
    return dt


RECEIPT_KEYS = {'version','fixture_only','logical_id','attempt_id','provider','model','endpoint',
    'payload_sha256','raw_sha256','provider_response_id','usage','account_project',
    'period_start','period_end','currency','kind','metered_usd','fees_usd','taxes_usd',
    'credits_usd','residual_upper_usd','total_liability_usd','residual_components',
    'source_sha256','account_binding_source_sha256','residual_evidence_source_sha256','supersedes_receipt_sha256'}


def validate_receipt(receipt, identity, sources, reviews, fixture):
    require(type(receipt) is dict and set(receipt) == RECEIPT_KEYS, 'Receipt schema incomplete/extra fields')
    require(receipt['version'] == VERSION+'-receipt' and receipt['fixture_only'] is fixture, 'Receipt mode mismatch')
    for key in ('logical_id','attempt_id','provider','model','endpoint','payload_sha256','raw_sha256','provider_response_id','usage'):
        require(sha(receipt[key]) == sha(identity[key]), 'Attribution mismatch: '+key)
    account = receipt['account_project']
    require(type(account) is dict and set(account) == {'account_ref','project_ref'}
            and all(type(v) is str and 0 < len(v) <= 200 for v in account.values()), 'Account/project attribution missing')
    if identity['account_project'] is not None:
        require(account == identity['account_project'], 'Account/project mismatch')
    require(timestamp(receipt['period_start']) <= timestamp(identity['dispatch_at'])
            <= timestamp(identity['response_accounted_at']) <= timestamp(receipt['period_end']), 'Billing time window mismatch')
    require(receipt['currency'] == 'USD', 'No unverified currency conversion')
    require(receipt['kind'] in ('final_all_component', 'metered_plus_residual'), 'Unknown disposition kind')
    components = {k: exact_money(receipt[k]) for k in ('metered_usd','fees_usd','taxes_usd','credits_usd','residual_upper_usd','total_liability_usd')}
    gross = components['metered_usd']+components['fees_usd']+components['taxes_usd']
    require(components['credits_usd'] <= gross, 'Unattributable net refund outside this path')
    require(gross-components['credits_usd']+components['residual_upper_usd'] == components['total_liability_usd'], 'Charge components do not reconcile')
    require(type(receipt['residual_components']) is list, 'Residual coverage must be explicit')
    if receipt['kind'] == 'final_all_component':
        require(components['residual_upper_usd'] == 0 and receipt['residual_components'] == []
                and receipt['residual_evidence_source_sha256'] is None, 'Final charge has unresolved components')
    else:
        require(components['residual_upper_usd'] > 0 and receipt['residual_components']
                and all(type(x) is str and x for x in receipt['residual_components']), 'Residual liability omitted')
    # Digests identify bytes; provenance review must additionally establish their
    # origin, account binding and complete billing treatment. No web retrieval.
    source_keys = ['source_sha256','account_binding_source_sha256']
    if receipt['kind']=='metered_plus_residual': source_keys.append('residual_evidence_source_sha256')
    for key in source_keys:
        digest = receipt[key]
        require(type(digest) is str and digest in sources and type(sources[digest]) is str
                and len(sources[digest].encode()) <= 2097152
                and digest_bytes(sources[digest].encode()) == digest, 'Missing/changed source bytes')
    review = reviews.get(sha(receipt))
    require(review is not None, 'No independently trusted review of this exact receipt')
    require(review['fixture_only'] is fixture and review['receipt_sha256'] == sha(receipt)
            and review['source_sha256'] == receipt['source_sha256']
            and review['account_binding_source_sha256'] == receipt['account_binding_source_sha256']
            and review['residual_evidence_source_sha256'] == receipt['residual_evidence_source_sha256']
            and review['account_project'] == account and review['all_components_reviewed'] is True,
            'Trusted review does not cover this disposition/account')
    for key in ('review_id','reviewer_ref','authority_ref','acquisition_record','origin_verification','attribution_basis','fees_taxes_credits_basis','residual_basis'):
        require(type(review.get(key)) is str and review[key].strip(), 'Review provenance incomplete: '+key)
    require(timestamp(review['reviewed_at']) >= timestamp(identity['response_accounted_at']), 'Review predates response')
    require(review['verification_method'] == ('synthetic_fixture' if fixture else 'supported_source_review'), 'Wrong trust domain')
    return components['total_liability_usd']


def interpret(snapshot, events=(), sources=None, *, reviews=None, fixture=False):
    """Evaluate an additive receipt chain; no ledger mutation or release API."""
    require(snapshot['fixture_only'] is fixture and snapshot['closed_units'] is True, 'Snapshot/fixture/closure mismatch')
    if not fixture:
        require(reviews is None or reviews is PRODUCTION_REVIEWS, 'Caller cannot supply production trust')
        reviews = PRODUCTION_REVIEWS
    else:
        require(reviews is not None, 'Explicit synthetic trust registry required')
    sources = sources or {}; account = snapshot['accounting']; meta = account['meta']
    require(type(events) in (list,tuple) and all(type(e) is dict and 'receipt_sha256' in e for e in events), 'Malformed receipt journal')
    # A hash chain alone cannot reveal a removed tail. This version's scoped
    # trusted registry is complete: every known reviewed receipt must remain
    # present, including adverse or superseded dispositions.
    require(set(reviews) <= {e['receipt_sha256'] for e in events}, 'Trusted billing history omitted; no accounting readout')
    require(meta['cap'] == CAP and meta['allocations'] == ALLOCATIONS and meta['paid_admission'] is False
            and meta['baseline']['approval_at'] == '2026-11-06T01:24:33Z'
            and meta['baseline']['reconciled'] is True, 'Cumulative policy/baseline changed')
    require(meta['partner_beta_recovery_live_v1']['closed'] and meta['five_live_unit_v1']['closed'], 'Closed unit reopened')
    rows = {r['id']: r for r in account['requests']}
    require(len(rows) == len(account['requests']), 'Duplicate historical row')
    identities = {d['attempt_id']: d for d in snapshot['deliveries']}
    require(len(identities) == 6 and len({d['logical_id'] for d in identities.values()}) == 6, 'Delivery census changed')
    require(snapshot['claims'] == [{'logical_id':d['logical_id'],'attempt_id':d['attempt_id'],'position':i,
            'state':'accepted','payload_hash':d['payload_sha256']} for i,d in enumerate(snapshot['deliveries'][1:],1)], 'Permanent claim identity changed')
    sent = [e for e in account['events'] if e['action'] == 'dispatch_intent']
    require(Counter(e['request_id'] for e in sent) == Counter({k:1 for k in identities}), 'No-resend dispatch identity changed')
    baseline = ticks(meta['baseline'].get('ambiguous_liability_usd','0'))
    holds = {}
    for rid, row in rows.items():
        require(row['bucket'] in ALLOCATIONS and type(row['bound']) is int and row['bound'] > 0, 'Historical hold invalid')
        require(row['state'] in ('reserved','dispatched','unknown','settled'), 'Unknown accounting state')
        if row['state'] == 'settled':
            require(type(row['actual']) is int and row['actual'] >= 0, 'Historical amount invalid')
        else: require(row['actual'] is None, 'Open row has an actual amount')
        holds[rid] = row['actual'] if row['state']=='settled' else row['bound']
    for rid, identity in identities.items():
        require(rid in rows and rows[rid]['payload_hash'] == identity['payload_sha256']
                and rows[rid]['state'] == 'unknown' and rows[rid]['actual'] is None, 'Historical delivery/hold mismatch')
    historical = sum(holds.values())+baseline
    previous = sha(snapshot); seen_receipts = set(); dispositions = {}; errors = []; audit = []
    observed_upper = dict(holds); exceeded = False
    for seq, event in enumerate(events, 1):
        require(set(event) == {'sequence','previous_sha256','receipt','receipt_sha256','event_sha256'}, 'Malformed billing journal')
        require(type(event['sequence']) is int and event['sequence'] == seq and event['previous_sha256'] == previous
                and event['receipt_sha256'] == sha(event['receipt'])
                and event['event_sha256'] == sha({k:v for k,v in event.items() if k!='event_sha256'}), 'Billing journal chain changed')
        previous = event['event_sha256']; r = event['receipt']; rh = event['receipt_sha256']
        try:
            require(type(r) is dict, 'Receipt must be an object')
            require(rh not in seen_receipts, 'Duplicate receipt cannot release twice')
            seen_receipts.add(rh)
            rid = r.get('attempt_id'); require(rid in identities, 'Not one of six actual attempts')
            amount = validate_receipt(r, identities[rid], sources, reviews, fixture)
            require(reviews[rh]['snapshot_sha256'] == sha(snapshot), 'Review belongs to another historical snapshot')
            observed_upper[rid] = max(observed_upper[rid], amount)
            old = dispositions.get(rid)
            if old:
                require(r['supersedes_receipt_sha256'] == old['receipt_sha256']
                        and old['receipt']['kind']=='metered_plus_residual' and r['kind']=='final_all_component', 'Contradictory/unlinked disposition')
                require(exact_money(r['metered_usd']) == exact_money(old['receipt']['metered_usd']), 'Contradictory metered charge')
                for component in ('fees_usd','taxes_usd','credits_usd'):
                    require(exact_money(r[component]) >= exact_money(old['receipt'][component]), 'Contradictory known billing component')
                exceeded |= amount > old['liability_ticks']
            else: require(r['supersedes_receipt_sha256'] is None, 'Missing prior disposition')
            exceeded |= amount > holds[rid]
            dispositions[rid] = {'receipt_sha256':rh, 'receipt':r, 'liability_ticks':amount}
            audit.append({'sequence':seq, 'attempt_id':rid, 'status':'supported_fixture' if fixture else 'supported_reviewed',
                          'receipt_sha256':rh, 'liability_usd':dollars(amount)})
        except (ValueError, KeyError, TypeError) as exc:
            errors.append({'sequence':seq, 'reason':str(exc)})
    # Any ambiguous/invalid receipt blocks all downward adjustments in this
    # view. Still retain larger independently supported adverse amounts.
    effective = dict(observed_upper) if errors or exceeded else dict(holds)
    if not errors and not exceeded:
        effective.update({rid:d['liability_ticks'] for rid,d in dispositions.items()})
    total = sum(effective.values())+baseline
    buckets = {b:sum(effective[rid] for rid,r in rows.items() if r['bucket']==b) for b in ALLOCATIONS}
    halted = bool(meta['halted'] or errors or exceeded or total>CAP)
    return {'version':VERSION, 'fixture_only':fixture, 'complete_deliveries':6,
        'historical_committed_usd':dollars(historical), 'interpreted_liability_usd':dollars(total),
        'remaining_under_owner_cap_usd':dollars(max(0,CAP-total)), 'over_cap_usd':dollars(max(0,total-CAP)),
        'potential_release_not_applied_usd':dollars(max(0,historical-total)),
        'owner_cap_usd':dollars(CAP), 'baseline_ambiguous_usd':dollars(baseline),
        'allocation_liability_usd':{k:dollars(v) for k,v in buckets.items()},
        'allocation_exceeded':{k:buckets[k]>ALLOCATIONS[k] for k in buckets},
        'internal_allocations_reallocated':False, 'adverse_liability_halt':halted,
        'disposition_events':len(events), 'supported_dispositions':len(dispositions),
        'billing_errors':errors, 'billing_audit':audit, 'trusted_production_reviews':len(PRODUCTION_REVIEWS),
        'known_settled_call_count':sum(d['receipt']['kind']=='final_all_component' for d in dispositions.values()) if not errors else 0,
        'provider_calls':0, 'production_release_applied':False, 'production_ledger_written':False,
        'paid_admission':False, 'resend_permitted':False, 'closed_unit_preserved':True,
        'receipt_chain_head':previous, 'billing_evidence_status':('rejected_or_adverse_hold_retained' if halted else
            'synthetic_reviewed_only' if fixture and dispositions else 'reviewed_billing_view_only' if dispositions else 'absent_all_holds_retained')}


def report(root=runner.ROOT, *, evidence=None):
    """The only production entry point: immutable baseline plus optional untrusted input."""
    root = Path(root).resolve(); before = capture_import.accounting(root)
    snapshot = verify_snapshot(root)
    envelope = {'events':[], 'sources':{}} if evidence is None else runner.read(evidence)
    require(set(envelope) == {'events','sources'} and type(envelope['events']) is list
            and type(envelope['sources']) is dict, 'No caller-controlled trust registry')
    result = interpret(snapshot, envelope['events'], envelope['sources'])
    require(capture_import.accounting(root) == before, 'Production accounting changed during readout')
    result.update(snapshot_sha256=SNAPSHOT_SHA, ledger_sha256=before['ledger_sha256'],
                  delivery_verified=True, source_provenance_review_available=False)
    return result
