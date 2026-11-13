"""Narrow historical acceptance-artifact view for the prospective action unit.

Validate four preserved CLI/bundle/test acceptance artifacts, and every other
proof entry at its original path. The currently imported CLI is separately pinned
as executable code. Never override a digest function or substitute runtime code.
The source-fidelity cycle stays closed; only catalogue reconstruction uses this
view. The original source map returned to its archived plan is unchanged.
"""
from contextlib import contextmanager
import ast
from pathlib import Path
import sys
from unittest.mock import patch

from . import source_fidelity_live as historical

p = historical.p
SELF = 'benchmark/partner_beta/action_historical_artifacts.py'
MANIFEST = 'data/fixtures/historical_acceptance_artifacts_v1/manifest.json'
MANIFEST_SHA = '5ad83d4a16631a2d225afbdf856a8d1ae27c3bf0ed6d61c8321db952578334ad'
ALLOWED = frozenset(('scripts/beta.py', 'benchmark/partner_beta/offline_bundle.py',
                     'tests/test_beta_workflow.py', 'tests/test_offline_bundle.py'))
ORIGINAL_SOURCES = historical.sources
_active = False


def artifacts():
    p.require(p.digest(p.ROOT / MANIFEST) == MANIFEST_SHA, 'Historical artifact manifest changed')
    manifest = p.read(p.ROOT / MANIFEST)
    for ref in (manifest['original_proof'], manifest['historical_source_checker']):
        p.require(p.digest(p.ROOT / ref['path']) == ref['sha256'], 'Historical proof/checker changed')
    p.require(manifest['original_proof']['path'] == historical.PROOF and
              manifest['historical_source_checker']['path'] == historical.SELF and
              len(manifest['items']) == 4 and
              {i['original_path'] for i in manifest['items']} == ALLOWED,
              'Only four historical acceptance artifacts')
    proof = p.read(p.ROOT / historical.PROOF)['implementation_and_artifact_sha256']
    result = {}
    for item in manifest['items']:
        name, path = item['original_path'], item['artifact_path']
        p.require(path == 'data/fixtures/historical_acceptance_artifacts_v1/' +
                  name.replace('/', '__') + '.txt' and proof[name] == item['sha256'] and
                  p.digest(p.ROOT / path) == item['sha256'], 'Historical artifact bytes differ')
        result[name] = item
    return result


def current_executables():
    pins = p.read(p.ROOT / MANIFEST)['current_executable_sources']
    p.require(set(pins) == {'scripts/beta.py'}, 'Exact additional executable source required')
    for path, digest in pins.items():
        p.require(p.digest(p.ROOT / path) == digest, 'Current executable source changed: ' + path)
    return pins


def cli_history_interface(raw):
    result = {}
    for node in ast.parse(raw).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            if node.targets[0].id in ('CLOSEOUT', 'CLOSEOUT_SHA'):
                result[node.targets[0].id] = ast.dump(node)
        elif isinstance(node, ast.FunctionDef) and node.name == 'checked':
            result[node.name] = ast.dump(node)
    p.require(set(result) == {'CLOSEOUT', 'CLOSEOUT_SHA', 'checked'}, 'History interface missing')
    return result


def unloaded_nonruntime(items, runtime_sources):
    p.require(not set(items).intersection(runtime_sources), 'Executable source cannot use an artifact view')
    current = current_executables()
    historical_cli = p.ROOT / items['scripts/beta.py']['artifact_path']
    p.require(cli_history_interface(historical_cli.read_text()) ==
              cli_history_interface((p.ROOT / 'scripts/beta.py').read_text()),
              'Current CLI history interface changed')
    forbidden = {str((p.ROOT / path).resolve()) for path in set(items) - set(current)}
    for module in tuple(sys.modules.values()):
        name = getattr(module, '__file__', None)
        if isinstance(name, str):
            p.require(str(Path(name).resolve()) not in forbidden,
                      'Historical-only artifact imported into action runtime')


def sources():
    """Additional new-run pins; original source maps are not rewritten."""
    items = artifacts()
    return {MANIFEST: MANIFEST_SHA, SELF: p.digest(p.ROOT / SELF),
            **current_executables(),
            **{i['artifact_path']: i['sha256'] for i in items.values()}}


def historical_sources():
    p.require(_active, 'Historical artifact view is not installed')
    historical.authority()
    items = artifacts(); runtime = historical.offline.sources()
    unloaded_nonruntime(items, runtime)
    proof = p.read(p.ROOT / historical.PROOF)
    for name, digest in proof['implementation_and_artifact_sha256'].items():
        path = items[name]['artifact_path'] if name in items else name
        p.require(p.digest(p.ROOT / path) == digest, 'Historical proof entry differs: ' + name)
    # Check actual executable sources; no artifact may stand in for them.
    for name, digest in runtime.items():
        if name.endswith('.py'):
            p.require(p.digest(p.ROOT / name) == digest, 'Current executable source changed: ' + name)
    return {**runtime, **{name: p.digest(p.ROOT / name) for name in
                         (historical.SELF, historical.AUTH, historical.PRICE, historical.PROOF)}}


@contextmanager
def catalogue():
    global _active
    p.require(not _active and historical.sources is ORIGINAL_SOURCES,
              'Nested or foreign historical artifact view')
    artifacts()
    _active = True
    try:
        with patch.object(historical, 'sources', historical_sources):
            yield
    finally:
        _active = False
