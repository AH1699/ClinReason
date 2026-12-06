"""Source-bound scanner integration in the EXISTING isolated runner only.

No production resolver/installation, provider factory, new store or runner.
The narrow temporary substitution is explicitly recorded in the isolated plan.
Both implementations are measured inside the unchanged _baseline method, so its
two scans and all intervening source/ledger/financial checks execute unchanged.
"""
from contextlib import contextmanager
from copy import deepcopy
from pathlib import Path
import tempfile
import time
from unittest.mock import patch

from . import shared_operator_v1 as op
from . import inventory_scan_prototype_v2 as scanner

c, p = op.owned, op.p
VERSION = 'isolated-maintained-inventory-binding-v2'
SELF = 'benchmark/partner_beta/isolated_inventory_binding_v2.py'
SCANNER = 'benchmark/partner_beta/inventory_scan_prototype_v2.py'
RECEIPT = 'data/audit/semantic_offline_reliability_v2_verified.json'
RECEIPT_SHA = 'e6133250d9cb00bfc96ec0baa0398da88c0fdf7a8318261b25e670b0a8b99f57'


@contextmanager
def bind(env, mode):
    """Private fixture context; reference and candidate share all other checks.

The helper's environment must already be registered by the maintained isolated
test harness. Extra source bindings are added BEFORE the new unit is admitted;
the harness's closed old parent and rows are not rewritten.
"""
    p.require(mode in ('reference', 'scandir_v2'), 'Unknown isolated scanner mode')
    root = Path(env.root)
    p.require(root == root.resolve() and root.is_relative_to(Path(tempfile.gettempdir()).resolve()) and
              not root.is_relative_to(p.ROOT) and env.record.root == root and
              env.record.domain == 'isolated-synthetic-no-real-novelty' and
              c._ISOLATED_INSTALLATIONS.get(env.project) is env.record,
              'Only an exact maintained temporary isolated installation')
    p.require(not c._APPLICATION_INSTALLATIONS and not op._PRODUCTION_OPERATORS and
              not op._PRODUCTION_TRANSPORTS and not op._RUNNING and not op._MUTEX.locked(),
              'No binding during an actual installation or active runner')
    p.require(p.digest(p.ROOT/RECEIPT) == RECEIPT_SHA, 'Accepted prototype receipt changed')
    original_inventory, original_sources = c._inventory, op.sources
    base_sources = original_sources()
    pins = {SELF:p.digest(p.ROOT/SELF), SCANNER:p.digest(p.ROOT/SCANNER), RECEIPT:RECEIPT_SHA}
    accepted = p.read(p.ROOT/RECEIPT)
    p.require(accepted['artifact_sha256'][SCANNER] == pins[SCANNER], 'Not the measured scanner')
    facts = {'version':VERSION, 'mode':mode, 'domain':'isolated-synthetic-no-real-novelty',
             'root':str(root), 'sources_sha256':pins, 'full_traversal':True, 'cache':False,
             'both_scans_retained':True, 'production_adoption':False}
    measured = {'calls':0, 'seconds':0.0, 'paths':[], 'failures':0}

    def sources():
        p.require(c._inventory is inventory and op.sources is sources, 'Isolated instrumentation replaced')
        p.require(original_sources() == base_sources and all(p.digest(p.ROOT/n)==h for n,h in pins.items()),
                  'Original or integrated source changed')
        return {**base_sources, **pins}

    def inventory(requested_root):
        p.require(Path(requested_root) == root, 'Scanner cannot access any other or real project')
        start = time.perf_counter(); measured['calls'] += 1
        try:
            paths = (original_inventory if mode=='reference' else scanner.inventory)(root)
            measured['paths'].append(paths)
            return paths
        except BaseException:
            measured['failures'] += 1
            raise
        finally: measured['seconds'] += time.perf_counter()-start

    with patch.object(c, '_inventory', inventory), patch.object(op, 'sources', sources):
        # This uses the existing independently resealed isolated authority helper;
        # no real plan, metadata, cutover or parent unit is edited or re-enrolled.
        from tests.test_allowance_enforcement_v1 import install
        plan = deepcopy(env.plan)
        plan['sources_sha256'] = sources()
        plan['offline_inventory_binding'] = facts
        install(env, plan)
        p.require(env.plan['sources_sha256'] == c._load(env.record.source_json) == sources(),
                  'New isolated plan not exactly source-bound')
        try:
            yield measured
        finally:
            p.require(not op._RUNNING and not op._MUTEX.locked(), 'Isolated runner did not release runtime')

