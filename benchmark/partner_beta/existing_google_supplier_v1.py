"""Opaque existing-file supplier for the maintained, claimed HTTP path.

No enrollment or transport is created here. The historical leaf establishes
only the supported local credential source/profile, not renewed authority to
run its closed unit, a cloud project identity, balance or key validity.
"""
from copy import deepcopy
import hashlib
from pathlib import Path

from . import exact_file_metadata_v1 as exact
from . import shared_operator_v1 as op

p = op.p
LEGACY = 'data/audit/saved_extension_v1_leaf.json'
LEGACY_SHA = '9f8410de5bb19d6979b393386eb7aa1ff9e18f7d85eaf3df82e316737746441f'
PROFILE = {'endpoint': 'https://generativelanguage.googleapis.com/v1beta/interactions',
           'auth_style': 'google_api_key', 'model': 'gemini-3.8-flash'}
SETTING = 'GEMINI_API_KEY'


def existing_source():
    """Nonsecret, stat-only provenance check. Never invokes an old runtime."""
    raw = op.owned._read_file(p.ROOT, LEGACY)
    p.require(hashlib.sha256(raw).hexdigest() == LEGACY_SHA, 'Historical credential source changed')
    leaf = op.owned.strict_json(raw, 1024*1024)
    p.require(leaf['account'] == PROFILE, 'Unsupported legacy credential profile')
    expected = leaf['credential_file']
    p.require(expected['path'] == str(p.ROOT / '.env.local'), 'Only the existing project file is supported')
    envelope = exact.dumps(expected)
    exact.verify(expected['path'], envelope)
    return {'version': 'existing-google-source-v1', 'legacy_path': LEGACY, 'legacy_sha256': LEGACY_SHA,
            'metadata': exact.pack(expected), 'profile': deepcopy(PROFILE), 'setting_name': SETTING,
            'account_ref': 'local-credential-source:.env.local#GEMINI_API_KEY',
            'cloud_account_identity_known': False, 'credential_value_read': False,
            'closed_enrollment_reactivated': False}


def _read_claimed_source(path, metadata, profile, guard):
    """Small tested read seam. Caller guard is supplied only by the owned handle."""
    p.require(profile == PROFILE, 'Credential destination/model/profile changed')
    expected = exact.dumps(exact.unpack(metadata))
    guard()
    exact.verify(str(path), expected)
    from benchmark.local_settings import read_setting
    try:
        # Deliberately no process-environment fallback and no shell evaluation.
        key = read_setting(path, SETTING, environ={}, secret=True)
    except Exception:
        # Do not propagate a reader exception that might contain a secret.
        raise ValueError('Existing credential source unavailable or malformed') from None
    exact.verify(str(path), expected)
    guard()
    p.require(type(key) is str and key and key.isascii() and not any(c.isspace() for c in key),
              'Existing credential source unavailable or malformed')
    return key


class ExistingGoogleSupplier:
    """No key cache. Only the exact live owned runtime's durable claim can read."""
    def __init__(self, project_id, run_id, source, source_pins):
        self.project_id, self.run_id = project_id, run_id
        self.source, self.source_pins = deepcopy(source), deepcopy(source_pins)

    def __repr__(self):
        return '<ExistingGoogleSupplier opaque; key not cached>'

    def _guard(self):
        runtime = op._RUNNING.get(self.run_id)
        p.require(type(runtime) is op.Runtime and runtime.mode == 'production' and
                  runtime.entry.record.project_id == self.project_id and runtime.entry.uid == self.run_id,
                  'No exact active application-owned runtime')
        p.require(runtime.entry.record.domain == 'real-project' and runtime.entry.record.root == p.ROOT,
                  'Existing credentials cannot enter an isolated test installation')
        runtime.admit()
        p.require(all(p.digest(p.ROOT/name) == want for name,want in self.source_pins.items()),
                  'Existing supplier implementation/source changed')
        p.require(existing_source() == self.source, 'Existing credential source changed')
        registry = runtime.registry
        p.require(registry is not None and registry.pending_request is not None, 'No durable pending claim')
        snap = runtime.store.snapshot()
        claim = snap['tables']['requests'].get(registry.pending_request)
        p.require(claim is not None and claim['state'] == 'reserved' and claim['unit'] == self.run_id and
                  not snap['accounting']['financial_uncertainty'], 'No exact settled pre-send reservation')
        account = claim['account']
        p.require(account['account_ref'] == self.source['account_ref'] and
                  account['endpoint'] == PROFILE['endpoint'] and account['model'] == PROFILE['model'] and
                  account['provider'] == 'google' and account['api_shape'] == 'google_interactions' and
                  runtime.transport.supplier_handles[account['supplier_handle']] is self and
                  runtime.entry.record.handles[account['supplier_handle']] is self,
                  'Credential source/account/handle differs from the claim')
        unit = snap['tables']['units'][self.run_id]
        p.require(unit['state'] == 'running' and
                  runtime.entry.record.clock() < op.policy.timestamp(unit['deadline']), 'Expired unit')

    def __call__(self, profile):
        return _read_claimed_source(Path(self.source['metadata']['path']), self.source['metadata'], profile, self._guard)
