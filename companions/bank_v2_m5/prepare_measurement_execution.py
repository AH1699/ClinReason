"""One-time unpaid execution preparation. Creates no go, seal or live book."""
import ast
import importlib.util
from pathlib import Path
import time
from . import measurement_runtime as runtime, measurement_prices as prices
from .admission import digest, require


def local_dependencies(root, seeds):
    """Read repository Python import closure without importing those modules."""
    pending = list(seeds)
    seen = {}
    while pending:
        name = pending.pop()
        path = root / (name.replace('.', '/') + '.py')
        if not path.is_file():
            path = root / name.replace('.', '/') / '__init__.py'
        if not path.is_file() or str(path.relative_to(root)) in seen:
            continue
        seen[str(path.relative_to(root))] = prices.file_hash(path)
        package = name if path.name == '__init__.py' else name.rpartition('.')[0]
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.Import):
                pending.extend(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                module = node.module or ''
                if node.level:
                    module = importlib.util.resolve_name('.' * node.level + module, package)
                pending.append(module)
                pending.extend(module + '.' + alias.name for alias in node.names if alias.name != '*')
        # Package init files may provide import-time names.
        parent = name.rpartition('.')[0]
        if parent:
            pending.append(parent)
    return seen


def prepare(root=runtime.ROOT, directory=runtime.WORK, prepared=runtime.PREPARED):
    require(not (directory / 'EXECUTION_PREPARATION.json').exists() and not (directory / 'PLAN.json').exists(), 'Write-once preparation already consumed')
    require(not (directory / 'OWNER_GO.json').exists() and not (directory / 'execution').exists(), 'No go or execution may exist during unpaid preparation')
    price_dir = directory / 'prices/observation-002'
    price = prices.bind(price_dir)
    require(price == runtime.read(price_dir / 'PRICE_EVIDENCE.json') and price['observed_at'] <= time.time() < price['expires_at'], 'Fresh saved public price evidence')
    manifest = runtime.read(prepared / 'MANIFEST.json')
    for name, hashed in manifest['source_pins'].items():
        require(prices.file_hash(root / name) == hashed, 'Saved review input drift')
    for name, hashed in manifest['prepared_request_file_hashes'].items():
        require(prices.file_hash(prepared / name) == hashed, 'Prepared request drift')
    pins = runtime.read(root / 'work/broader-bank-v2/PROTECTED_INPUTS.json')['sha256']
    require(all(prices.file_hash(root / name) == hashed for name, hashed in pins.items()), 'Historical authority/protection changed')
    protection = runtime.read(root / runtime.PROTECTION)
    require(protection['aggregate_current_protected_micro'] == runtime.PROTECTED_MICRO
        and protection['cap_micro'] == runtime.CAP_MICRO, 'Active protected amount and cap unchanged')
    plan, bounds = runtime.build_plan(prepared, price, root)
    prices.save(directory / 'PLAN.json', plan)
    prices.save(directory / 'BOUNDS.json', bounds)
    sources = {**pins, **manifest['source_pins'], **manifest['report_sources']}
    sources.update({str((prepared / name).relative_to(root)): hashed for name, hashed in manifest['prepared_request_file_hashes'].items()})
    for path in [prepared / 'MANIFEST.json', directory / 'PLAN.json', directory / 'BOUNDS.json',
                 price_dir / 'PUBLIC_FETCH.json', price_dir / 'PRICE_EVIDENCE.json', price_dir / 'minimax-pricing.html',
                 root / runtime.PROTECTION, root / runtime.PARENT_RUN / 'ADMISSION_ARTIFACTS.json',
                 root / runtime.PARENT_RUN / 'authority.sqlite', root / runtime.PARENT_RUN / 'VERIFICATION.json',
                 root / 'docs/BANK_V2_M4B_PART2_R1_AND_M5_ENGINEERING_REVIEW.md']:
        sources[str(path.relative_to(root))] = prices.file_hash(path)
    sources.update(local_dependencies(root, ['companions.bank_v2_m5.measurement_runtime',
        'companions.bank_v2_m5.prepare_measurement_execution']))
    value = {'state': 'PREPARED_NOT_AUTHORIZED', 'at': time.time(), 'maximum_micro': runtime.MAXIMUM_MICRO,
        'plan_sha256': digest(plan), 'prepared_manifest_sha256': prices.file_hash(prepared / 'MANIFEST.json'),
        'source_pins': sources, 'owner_go_exists': False, 'paid_calls': 0, 'active_cap_micro': runtime.CAP_MICRO,
        'protected_before_micro': runtime.PROTECTED_MICRO,
        'maximum_protected_after_future_admission_micro': runtime.PROTECTED_MICRO + runtime.MAXIMUM_MICRO,
        'minimum_minimax_allocation_micro': runtime.MAXIMUM_MICRO,
        'future_launch_requires': ['Claude revision check', 'separate single-use owner paid go',
            'MiniMax balance yes/no at go-message time and no competing spend', 'fresh public MiniMax price check',
            'both native capacity locks plus book writer lease', 'all bound source hashes unchanged'],
        'batch2_freeze': False, 'execution_seal': False, 'final_batch_quote': False,
        'release_applied': False, 'cap_changed': False, 'prepared_only': True}
    prices.save(directory / 'EXECUTION_PREPARATION.json', value)
    return value


if __name__ == '__main__':
    result = prepare()
    print({key: result[key] for key in ('state', 'maximum_micro', 'owner_go_exists', 'paid_calls')})
