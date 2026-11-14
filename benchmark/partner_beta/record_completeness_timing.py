"""Finite real-clock timing overlay for the never-admitted original batch.

Preserves the sealed native fixture and all runtime/source files. Only the
prospective deadline, local unit duration, source map and their explicit bindings
change. The original controller, clock, budget gates, transport and payload stay.
"""
from contextlib import contextmanager
from copy import deepcopy
from datetime import timedelta
import json
import sys
from unittest.mock import patch

from . import record_completeness_live as native

p = native.p
VERSION = 'record-completeness-real-clock-1'
SELF = 'benchmark/partner_beta/record_completeness_timing.py'
POLICY = 'data/proposals/record_completeness_timing_v1.json'
POLICY_SHA = 'dd4f9bc419df5126690e64760ccd0fa8118e3e381eaf94846d0729fc97126793'
CORE_PROOF = 'data/audit/record_completeness_native_readiness_v1.json'
CORE_PROOF_SHA = '1c32cc160211b76e43f622f641e5b3c07956e5c5f26d7f03072e42536f33ae3d'
PROOF = 'data/audit/record_completeness_timing_readiness_v1.json'
SECONDS = 7200
_BASE_BUILD, _BASE_SOURCES = native.build, native.sources
_BASE_ENTRY, _REAL_CLOCK = native.production_entry, native.c._utc
TEST = 'tests/test_record_completeness_timing.py'
_active = False


def policy():
    value = native.carry.checked(POLICY, POLICY_SHA)
    p.require(value['old_proposed_seconds'] == 3600 and value['new_proposed_seconds'] == SECONDS and
              value['only_never_admitted_unit'] == native.UID and
              value['maximum_provider_requests'] == 1 and value['outer_reservation_usd'] == '0.180000' and
              value['per_request_timeout_seconds'] == 240 and value['real_clock_required'] is True and
              value['owner_authority'] == {'path': native.carry.APPROVAL, 'sha256': native.carry.APPROVAL_SHA},
              'Exact finite timing scope required')
    native.carry.approval()
    return value


def core_evidence(base_sources):
    proof = native.carry.checked(CORE_PROOF, CORE_PROOF_SHA)
    evidence = proof['native_fixture_evidence']
    p.require(proof['native_lifecycle_passed'] is True and proof['read_only_preflight_passed'] is True and
              proof['tests_run'] == 1 and proof['failures'] == proof['errors'] == proof['real_provider_calls'] == 0 and
              proof['source_sha256'] == base_sources and proof['parent_sha256'] == native.PARENT_SHA and
              evidence['original_controller_used'] and evidence['original_http_attempt_used'] and
              evidence['temporary_archive_readback_equal'] and evidence['duplicate_claim_and_entry_refused'] and
              evidence['all_parent_rows_preserved'], 'Exact preserved core lifecycle proof required')
    return proof


def sources():
    base = _BASE_SOURCES()
    core_evidence(base); policy()
    return {**base, SELF: p.digest(p.ROOT / SELF), TEST: p.digest(p.ROOT / TEST),
            POLICY: POLICY_SHA, CORE_PROOF: CORE_PROOF_SHA}


def timing_binding():
    return {'version': VERSION, 'seconds': SECONDS, 'policy_sha256': POLICY_SHA,
            'core_native_proof_sha256': CORE_PROOF_SHA, 'real_clock_unchanged': True}


def project(base, source_map):
    """Pure exact-field projection; no clock, I/O, grant, write or transport."""
    result = deepcopy(base); m = result['manifest']; cfg = m['operator_config']
    at = native.op.policy.timestamp(m['created_at'])
    old_deadline = (at + timedelta(hours=1)).isoformat()
    p.require(result['run_id'] == native.UID and 'execution_timing' not in result and
              m['deadline'] == result['binding']['valid_until'] == old_deadline and
              cfg['unit_seconds'] == 3600 and cfg['unit_max_calls'] == cfg['intent_max_calls'] == 1 and
              cfg['unit_cap_usd'] == cfg['intent_cap_usd'] == '0.180000' and
              m['config']['adapter']['timeout_seconds'] == 240 and len(m['rows']) == 1 and
              result['retries'] == 0 and result['fallback'] is result['resume'] is False,
              'Only original one-request, one-hour finite plan can be projected')
    deadline = at + timedelta(seconds=SECONDS)
    p.require(deadline <= native.op.policy.timestamp(m['prices']['expires_at']),
              'Full two-hour price-valid window required')
    m['deadline'] = deadline.isoformat(); cfg['unit_seconds'] = SECONDS
    result['sources_sha256'] = deepcopy(source_map)
    result['execution_timing'] = timing_binding()
    result['binding'] = {'manifest_sha256': p.sha(m), 'valid_until': m['deadline']}
    return result


def build(at):
    return project(_BASE_BUILD(at), sources())


@contextmanager
def real_clock_entry(scope, *args, **kwargs):
    p.require(native.c._utc is _REAL_CLOCK and scope['record'].clock is _REAL_CLOCK,
              'Actual entry requires the unchanged real clock; no fixed fixture clock')
    with _BASE_ENTRY(scope, *args, **kwargs) as entry:
        yield entry


@contextmanager
def installed():
    global _active
    p.require(not _active and native._scope is None and native.build is _BASE_BUILD and
              native.sources is _BASE_SOURCES and native.production_entry is _BASE_ENTRY and
              native.c._utc is _REAL_CLOCK, 'No nested, foreign or active timing installation')
    _active = True
    try:
        with patch.object(native, 'build', build), patch.object(native, 'sources', sources), \
             patch.object(native, 'production_entry', real_clock_entry):
            yield
    finally:
        _active = False


def check():
    with installed():
        result = native.check()
    return {**result, 'timing_version': VERSION, 'unit_seconds': SECONDS,
            'timing_binding': timing_binding(), 'core_proof_sha256': CORE_PROOF_SHA,
            'core_fixture_repeated': False, 'production_throughput_guaranteed': False}


def activate():
    proof = p.read(p.ROOT / PROOF); pins = sources()
    p.require(proof['clock_boundary_tests_passed'] is True and proof['read_only_preflight_passed'] is True and
              proof['source_sha256'] == pins and proof['parent_sha256'] == native.PARENT_SHA and
              proof['core_native_proof_sha256'] == CORE_PROOF_SHA and
              proof['real_provider_calls'] == 0 and proof['timing_binding'] == timing_binding(),
              'Exact composed timing readiness required')
    core = core_evidence(_BASE_SOURCES())
    for path, digest in core['protected_immutable_sha256'].items():
        p.require(p.digest(p.ROOT / path) == digest, 'Protected core witness changed: ' + path)
    with installed():
        # Same original activation/controller/latch; this entry checks the
        # composed proof above instead of mislabelling the old one-hour proof.
        return native._activate()


def replay():
    with installed():
        return native.replay()


if __name__ == '__main__':
    p.require(len(sys.argv) == 2 and sys.argv[1] in ('check', 'activate', 'replay'), 'Choose exact operation')
    print(json.dumps(globals()[sys.argv[1]](), indent=2))
