"""Read-only, fail-closed liability preflight. NEVER a production spend permit.

Derives the reviewed base plus each closed diagnostic delta once. A subsequent
change invalidates this reviewed version rather than falling back to mock BASE.
Future atomic writer integration is deliberately absent; admit always denies.
"""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import hashlib
import os
from pathlib import Path
import re
import stat

from . import finer_pilot_v1 as p
from .adapter import strict_json

ROOT = p.ROOT
VERSION = 'partner-liability-binding-v1-proposed'
POLICY = 'config/partner_liability_evidence_v1.json'
POLICY_SHA = '7718eb94dd862345efd70c2b3da045d3196f86f93ea2bef86796155fa5a2c6ef'
BASE_RECEIPT = 'data/audit/gemini_primary_v2_closeout.json'
BASE_TERMINAL = 'work/partner-beta-gemini-v2/run-001/terminal.json'
OVERLAYS = (
    ('data/audit/finer_anchor_pilot_v1_closed_verified.json', 'work/finer-anchor-pilot-v1/terminal.json'),
    ('data/audit/finer_representation_v2_closed_verified.json', 'work/finer-representation-v2/terminal.json'),
)
LEDGER_NAME = re.compile(r'\.(?:sqlite3?|db)(?:-wal|-shm|-journal)?$')
TTL_SECONDS = 300


class LiabilityError(ValueError):
    pass


def require(ok, why):
    if not ok:
        raise LiabilityError(why)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def usd(value):
    require(type(value) is str and re.fullmatch(r'(0|[1-9][0-9]*)\.[0-9]{6}', value) is not None,
            'Exact nonnegative micro-USD string required')
    return Decimal(value)


def identity(s):
    return (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns)


class DiskEvidence:
    """Fixed project root, declared non-secret files only, no DB connections."""
    def read(self, rel):
        require(type(rel) is str and not Path(rel).is_absolute() and '..' not in Path(rel).parts,
                'Unsafe evidence path')
        require(rel == POLICY or rel.startswith(('data/audit/', 'data/proposals/', 'config/',
                                                 'benchmark/', 'scripts/', 'tests/', 'docs/', 'work/'))
                or rel.startswith('CURRENT_STATUS_'), 'Undeclared evidence location')
        path = ROOT / rel
        require(not any(x.is_symlink() for x in (path, *path.parents)), 'Symlink evidence refused')
        try:
            before = path.stat()
            require(stat.S_ISREG(before.st_mode), 'Nonregular evidence')
            fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
            with os.fdopen(fd, 'rb') as stream:
                opened = os.fstat(stream.fileno())
                require(identity(opened) == identity(before), 'Evidence changed before read')
                raw = stream.read()
                after_fd = os.fstat(stream.fileno())
            after_path = path.stat()
        except OSError as exc:
            raise LiabilityError('Evidence unavailable: ' + rel) from exc
        require(identity(before) == identity(after_fd) == identity(after_path), 'Concurrent evidence mutation')
        return raw, identity(after_path)

    def ledgers(self):
        found = []
        def failed(exc):
            raise LiabilityError('Cannot enumerate liability inventory') from exc
        require((ROOT / 'work').is_dir() and not (ROOT / 'work').is_symlink(), 'Missing/unsafe work inventory')
        for directory, dirs, files in os.walk(ROOT / 'work', followlinks=False, onerror=failed):
            require(not any((Path(directory) / d).is_symlink() for d in dirs), 'Symlink directory in work inventory')
            for name in files:
                if LEDGER_NAME.search(name):
                    found.append(str((Path(directory) / name).relative_to(ROOT)))
        return tuple(sorted(found))


def _json(raw):
    try:
        return strict_json(raw, 16 * 1024 * 1024)
    except (ValueError, TypeError) as exc:
        raise LiabilityError('Malformed saved JSON evidence') from exc


def _snapshot(reader):
    raw, mark = reader.read(POLICY)
    require(digest(raw) == POLICY_SHA, 'Reviewed liability policy changed')
    policy = _json(raw)
    inventory = reader.ledgers()
    require(inventory == tuple(sorted(policy['ledger_inventory_sha256'])), 'New, missing or sidecar ledger; reconcile first')
    data, hashes, marks = {}, {POLICY: POLICY_SHA}, {POLICY: mark}
    for rel, expected in policy['evidence_sha256'].items():
        raw, mark = reader.read(rel)
        require(digest(raw) == expected, 'Changed liability evidence: ' + rel)
        hashes[rel], marks[rel] = expected, mark
        if rel in (BASE_RECEIPT, BASE_TERMINAL) or rel in {x for pair in OVERLAYS for x in pair}:
            data[rel] = _json(raw)
    require(reader.ledgers() == inventory, 'Concurrent ledger inventory change')
    return policy, data, hashes, marks


def _derive(policy, data):
    """No guessed fees, cumulative-total addition or simulation liabilities."""
    base, terminal = data[BASE_RECEIPT], data[BASE_TERMINAL]
    cap = usd(policy['aggregate_cap_usd'])
    require(terminal['reason'] == base['terminal_reason'] and terminal['no_resume'] is True,
            'Canonical closeout not closed')
    total = usd(base['budget']['total_estimated_reserved_usd'])
    require(total == usd(terminal['budget']['total_estimated_reserved_usd']), 'Base receipt mismatch')
    holds = usd(base['historical_holds_preserved_usd'])
    require(base['original_5_usd_reservation_preserved'] is True and base['no_historical_hold_released'] is True,
            'Historical holds not preserved')
    require(holds <= total, 'Holds exceed recorded base')
    seen = set()
    for row in terminal['budget']['requests']:
        require(type(row['id']) is str and row['id'] not in seen, 'Duplicate base dispatch identity')
        seen.add(row['id'])
    components = [{'kind': 'closed_canonical_base', 'receipt': BASE_RECEIPT, 'exposure_usd': p.money(total)}]
    for receipt_path, terminal_path in OVERLAYS:
        receipt, run = data[receipt_path], data[terminal_path]
        require(run['unit']['closed'] is True and run['unit']['fixture'] is False, 'Overlay must be closed and real')
        require(usd(run['unit']['baseline_usd']) == total, 'Broken liability chain or missing overlay')
        require(usd(run['historical_holds_usd']) == holds and receipt['budget']['original_5_hold_preserved'] is True,
                'Overlay changed historical holds')
        require(type(run['dispatches']) is int and run['dispatches'] == len(run['requests']), 'Dispatch count mismatch')
        delta_micro = 0
        for row in run['requests']:
            require(type(row['id']) is str and row['id'] not in seen, 'Duplicate dispatch counted twice')
            require(row['state'] in ('accepted', 'rejected') and type(row['exposure']) is int and row['exposure'] >= 0,
                    'Unreconciled diagnostic liability')
            seen.add(row['id'])
            delta_micro += row['exposure']
        delta = Decimal(delta_micro) / 1000000
        require(delta == usd(run['new_estimated_reserved_usd']) == usd(receipt['budget']['new_accounted_exposure_usd']),
                'Overlay delta mismatch')
        require(usd(receipt['budget']['baseline_estimated_reserved_usd']) == total, 'Receipt baseline mismatch')
        total += delta
        require(total == usd(run['aggregate_estimated_reserved_usd']) == usd(receipt['budget']['cumulative_estimated_reserved_usd']),
                'Cumulative liability mismatch')
        require(cap - total == usd(run['remaining_usd']) == usd(receipt['budget']['available_usd']), 'Remaining amount mismatch')
        components.append({'kind': 'closed_diagnostic_delta_only', 'receipt': receipt_path,
                           'dispatches': len(run['requests']), 'exposure_usd': p.money(delta)})
    require(total <= cap, 'Existing exposure exceeds budget')
    return {'aggregate_cap_usd': p.money(cap), 'estimated_reserved_usd': p.money(total),
            'available_usd': p.money(cap - total), 'historical_holds_usd': p.money(holds),
            'original_5_hold_preserved': True, 'components': components,
            'known_dispatch_identity_count': len(seen), 'dispatch_identities_sha256': p.sha(sorted(seen)),
            'invoice_claim': False, 'billing_export_required': False, 'production_authorized': False}


def collect(reader=None):
    reader = reader or DiskEvidence()
    first = _snapshot(reader)
    second = _snapshot(reader)
    require(first == second, 'Concurrent liability evidence change; no fallback')
    policy, data, hashes, marks = first
    return {'version': VERSION, 'liabilities': _derive(policy, data), 'evidence_sha256': hashes,
            'state_sha256': p.sha({'hashes': hashes, 'file_identity': marks}),
            'ledger_files_guarded': len(policy['ledger_inventory_sha256']), 'not_a_spend_permit': True}


def _clock(now):
    now = now or datetime.now(timezone.utc)
    require(isinstance(now, datetime) and now.tzinfo is not None, 'Timezone-aware clock required')
    return now.astimezone(timezone.utc)


def inspect(reader=None, now=None):
    """Short-lived inspection receipt, not authentication or durable consent."""
    now = _clock(now)
    result = {'inspection': collect(reader), 'issued_at': now.isoformat(),
              'expires_at': (now + timedelta(seconds=TTL_SECONDS)).isoformat()}
    return dict(result, integrity_sha256=p.sha(result))


def verify_binding(binding, proposed_base_usd, proposed_reserve_usd='0.000000', reader=None, now=None):
    now = _clock(now)
    require(type(binding) is dict and set(binding) == {'inspection', 'issued_at', 'expires_at', 'integrity_sha256'},
            'Malformed inspection binding')
    core = {k: deepcopy(v) for k, v in binding.items() if k != 'integrity_sha256'}
    require(p.sha(core) == binding['integrity_sha256'], 'Tampered inspection binding')
    try:
        issued, expires = datetime.fromisoformat(core['issued_at']), datetime.fromisoformat(core['expires_at'])
        require(issued.tzinfo is not None and expires.tzinfo is not None and issued <= now < expires
                and expires - issued == timedelta(seconds=TTL_SECONDS), 'Stale or future inspection binding')
    except (TypeError, ValueError) as exc:
        raise LiabilityError('Invalid or stale binding time') from exc
    fresh = collect(reader)
    require(fresh == core['inspection'], 'Liabilities changed after inspection; reconcile first')
    liability = fresh['liabilities']
    require(usd(proposed_base_usd) == usd(liability['estimated_reserved_usd']), 'Stale fixture base forbidden')
    require(usd(proposed_base_usd) + usd(proposed_reserve_usd) <= usd(liability['aggregate_cap_usd']),
            'Proposed exposure would exceed the cap')
    return {'liabilities_verified': True, 'production_authorized': False, 'not_a_spend_permit': True,
            'estimated_reserved_usd': liability['estimated_reserved_usd'], 'reservation_created_usd': '0.000000'}


def admit(*args, **kwargs):
    # Intentionally before evidence reads, credentials, reservations or callbacks.
    raise PermissionError('Prospective offline preflight only; atomic production admission is not implemented')


dispatch = admit
