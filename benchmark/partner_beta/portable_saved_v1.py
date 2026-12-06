"""Read-only imports of independently anchored, possibly relocated evidence.

Input hashes SELECT prior authority; they never create it. Fixture archives are
immutably replayed. Measured readouts are byte-authenticated reproductions of
previously verified closed results, explicitly not new journal replay/regrading.
Local pinned source dependencies are still required: not a standalone trust root.
"""
from copy import deepcopy
from pathlib import Path

from . import offline_comparison_v1 as c
from . import saved_extension_report_v2 as measured

p = c.p
VERSION = 'portable-saved-evidence-v1'
SELF = 'benchmark/partner_beta/portable_saved_v1.py'
ANCHOR = 'data/audit/offline_comparison_v1_verified.json'
ANCHOR_SHA = '9a998e2127d9e695eeb0c82fd6df1b1ed986218ad091bab694f899cbe877c2aa'
MEASURED_RECEIPT = 'data/audit/saved_extension_report_v2_verified.json'
MEASURED_READOUT = 'data/audit/saved_extension_report_v2_readout.json'


def authority():
    p.require(p.digest(p.ROOT/ANCHOR) == ANCHOR_SHA, 'Independent authority anchor changed')
    value = p.read(p.ROOT/ANCHOR)
    pins = {**value['inherited_protected_sha256'], **value['artifact_sha256'], ANCHOR: ANCHOR_SHA}
    p.require(all(p.digest(p.ROOT/f) == h for f, h in pins.items()), 'Anchored source/evidence bytes changed')
    return value, pins


def preservation():
    value, pins = authority(); before = c.preservation()
    p.require(before['files'] == value['inherited_protected_sha256']
              and before['ledgers'] == value['actual_ledger_inventory_sha256']
              and before['cost'] == value['cost'], 'Historical evidence or actual budget changed')
    return {**before, 'files': pins, 'previous_qualification': deepcopy(value['parent']),
            'previous_tests': deepcopy(value['tests'])}


def _catalog(pins):
    # The independently pinned producer receipt supplies the catalogue. No
    # directory scanning, user JSON, new digest, or label admits another run.
    delivery = p.read(p.ROOT/c.PARENT); items = []
    for files in delivery['fixture_artifact_sha256'].values():
        receipts = [f for f in files if f.endswith('/receipt.json')]
        if not receipts:
            continue  # Interrupted/private evidence has no closed authority.
        p.require(len(receipts) == 1, 'Ambiguous producer receipt')
        ref = receipts[0]; root = Path(ref).parent
        p.require(all(pins.get(f) == h for f, h in files.items()), 'Producer catalogue is not independently anchored')
        receipt = p.read(p.ROOT/ref)
        p.require(receipt['version'] == c.saved.VERSION and receipt['closed_verified'] is True
                  and receipt['fixture_only'] is True, 'Unsupported producer receipt type')
        items.append({'kind': 'fixture_archive', 'receipt_path': ref, 'receipt_file_sha256': pins[ref],
            'original_input': str(root), 'run_id': receipt['run_id'], 'artifact_sha256': deepcopy(files)})
    proof = p.read(p.ROOT/MEASURED_RECEIPT)
    p.require(all(pins.get(f) == h for f, h in proof['artifact_sha256'].items()), 'Measured delivery lacks authority')
    items.append({'kind': 'measured_readout', 'receipt_path': MEASURED_RECEIPT,
        'receipt_file_sha256': pins[MEASURED_RECEIPT], 'original_input': MEASURED_READOUT,
        'input_file_sha256': proof['artifact_sha256'][MEASURED_READOUT]})
    return items


def catalog():
    _, pins = authority()
    return {'version': VERSION, 'authority': {'path': ANCHOR, 'file_sha256': ANCHOR_SHA},
            'inputs': _catalog(pins), 'new_authority_from_caller_hash': False,
            'requires_local_pinned_sources': True, 'new_dispatches': 0}


def _select(digest, kind, pins):
    matches = [x for x in _catalog(pins) if x['receipt_file_sha256'] == digest and x['kind'] == kind]
    p.require(len(matches) == 1, 'No independently anchored source for this receipt/type; caller hashes cannot authorize imports')
    return matches[0]


def _path(path, directory=False):
    path = Path(path).absolute()
    p.require(path == path.resolve() and not path.is_symlink(), 'Linked/aliased input denied')
    p.require(path.is_dir() if directory else path.is_file(), 'Required saved input absent')
    if not directory:
        p.require(path.stat().st_nlink == 1, 'Hard-linked input denied')
    return path


def _original_coordinates(value, current_archive, original_archive):
    # Change ONLY typed locator fields on an in-memory replay. Never search and
    # replace text, hashes, model identifiers, stored values or outgoing bytes.
    if isinstance(value, dict):
        result = {}
        for key, item in value.items():
            if key == 'archive_directory':
                p.require(item == current_archive, 'Unexpected archive provenance locator')
                result[key] = original_archive
            else:
                result[key] = _original_coordinates(item, current_archive, original_archive)
        return result
    if isinstance(value, list):
        return [_original_coordinates(x, current_archive, original_archive) for x in value]
    return value


def _fixture(path, source, cost):
    folder = _path(path, directory=True)
    expected_names = c.saved.ARTIFACTS | {'receipt.json'}
    entries = list(folder.rglob('*'))
    p.require(all(not x.is_symlink() for x in entries), 'Symlink in portable package denied')
    p.require({str(x.relative_to(folder)) for x in entries if x.is_file()} == expected_names,
              'Partial or extra portable package artifacts')
    p.require({str(x.relative_to(folder)) for x in entries if x.is_dir()} == {'archive'}, 'Unexpected package directory')
    receipt = c.saved._check(folder, source['receipt_file_sha256'])
    original_folder = p.ROOT/source['original_input']
    original = p.read(original_folder/'analysis.json')
    record = p.read(folder/'registration.json')
    p.require(receipt['current_project_budget'] == cost, 'Do not relabel archived finances as current')
    with c.saved.offline(folder/'archive') as counts:
        replay = c.saved._analysis(folder, cost)
    p.require(counts['network_or_credentials'] == counts['private_fixture_sql'] == 0, 'Portable replay activated runtime')
    normalized = _original_coordinates(replay, str(folder/'archive'), str(original_folder/'archive'))
    p.require(normalized == original == p.read(folder/'analysis.json'), 'Relocated replay differs from original stored scores/states')
    p.require(record['unit_id'] == receipt['run_id'] == source['run_id'], 'Original run identity differs')
    p.require(c.saved._check(folder, source['receipt_file_sha256']) == receipt, 'Portable package changed during replay')
    references = {key: {'path': str(Path(source['original_input'])/file),
        'file_sha256': source['artifact_sha256'][str(Path(source['original_input'])/file)]}
        for key, file in (('receipt', 'receipt.json'), ('registration', 'registration.json'), ('analysis', 'analysis.json'))}
    loaded = {'alias': record['unit_id'], 'source': references, 'record': record, 'report': original,
              'record_json_sha256': p.sha(record), 'report_json_sha256': p.sha(original)}
    return loaded, counts['readonly_archive_sql']


def _measured_contract(view, pins):
    # Reproduce a previously sealed measured report, with its ORIGINAL contract.
    # No future policy is installed and no live/ledger replay entry point called.
    terminal_path = 'data/audit/saved_extension_v1_terminal.json'
    terminal = p.read(p.ROOT/terminal_path)
    registration = p.read(p.ROOT/'data/audit/saved_extension_v1_ready.json')['record']
    imported = registration['plan']['import_snapshot']
    baseline = p.read(p.ROOT/'data/audit/analysis_report_v1_readout.json')['reports']['measured']
    p.require(terminal['test_only'] is False and terminal['snapshot']['unit']['closed'] is True
              and terminal['unit_id'] == view['unit_id'] and terminal['terminal_reason'] == view['terminal_reason'],
              'Measured input must bind a closed real unit, including its rejected/missing outcomes')
    p.require(view['terminal_sha256'] == pins[terminal_path]
              and view['registration_sha256'] == p.sha(registration)
              and terminal['snapshot']['unit']['manifest_sha256'] == p.sha(registration['plan']),
              'File-byte terminal hash or canonical registration/plan hash differs')
    p.require(view['version'] == measured.VERSION and view['fixture_only'] is False
              and view['protocol'] == imported['protocol'] and view['coverage_policy_adopted'] is False
              and view['ranking'] is None and view['missing_is_zero'] is False, 'Original measured reporting contract required')
    saved = c.g.saved; bundle = p.panel()
    conditions = saved.comparison_conditions(baseline['protocol'], imported['protocol'],
        saved.expected_candidate_settings(bundle, baseline['protocol']['candidate_model']),
        imported['candidate_settings'], bundle)
    p.require(conditions == view['comparison_conditions']
              and pins[conditions['source']] == conditions['source_sha256'], 'Adopted model-specific source contract differs')
    return conditions


def _base(source, location, cost, kind, report):
    return {'version': VERSION, 'kind': kind, 'authority': {'path': ANCHOR, 'file_sha256': ANCHOR_SHA},
        'source': deepcopy(source), 'input_location': str(location), 'report': deepcopy(report),
        'requires_local_pinned_sources': True, 'new_authority_from_caller_hash': False,
        'original_provenance_preserved': True, 'new_provider_calls': 0, 'new_fixture_dispatches': 0,
        'new_cost_usd': '0.000000', 'new_reservations_usd': '0.000000', 'holds_released': False,
        'current_project_budget': deepcopy(cost), 'historical_regrade': False, 'runtime_reenrolled': False,
        'automatic_successor': False}


def report(path, receipt_sha256, kind='fixture_archive'):
    p.require(kind in ('fixture_archive', 'measured_readout'), 'Unsupported saved format')
    before = preservation(); source = _select(receipt_sha256, kind, before['files'])
    if kind == 'fixture_archive':
        loaded, sql = _fixture(path, source, before['cost'])
        value = _base(source, _path(path, True), before['cost'], kind, loaded['report'])
        value.update(fixture_only=True, measured_model_scores=False, immutable_journal_replay=True,
                     immutable_sql_connections=sql, future_policy_applied_to_historical_measured=False)
    else:
        file = _path(path)
        p.require(p.digest(file) == source['input_file_sha256'], 'Measured file bytes differ; canonical JSON equality is not enough')
        view = p.read(file); conditions = _measured_contract(view, before['files'])
        p.require(p.digest(file) == source['input_file_sha256'], 'Measured input changed during read')
        value = _base(source, file, before['cost'], kind, view)
        value.update(fixture_only=False, measured_model_scores=True, immutable_journal_replay=False,
            verification_mode='byte_authenticated_previously_verified_closed_readout_not_new_replay',
            original_model_specific_contract=conditions, future_policy_applied_to_historical_measured=False)
    p.require(preservation() == before, 'Authority/source/budget changed during import')
    value['display_sha256'] = p.sha(value)
    return value


def compare(left, right, left_receipt_sha256, right_receipt_sha256):
    before = preservation()
    sources = [_select(h, 'fixture_archive', before['files']) for h in (left_receipt_sha256, right_receipt_sha256)]
    p.require(sources[0]['run_id'] != sources[1]['run_id'], 'Two copies of one run are not independent runs')
    a, _ = _fixture(left, sources[0], before['cost']); b, _ = _fixture(right, sources[1], before['cost'])
    result = c._compose(a, b)  # Existing strict source/settings/floors/interval arithmetic.
    # Recheck both relocated packages across the paired operation.
    for path, source in zip((left, right), sources): c.saved._check(_path(path, True), source['receipt_file_sha256'])
    p.require(preservation() == before, 'Evidence changed during portable comparison')
    value = _base(sources, [str(left), str(right)], before['cost'], 'fixture_comparison', result)
    value.update(fixture_only=True, measured_model_scores=False, immutable_journal_replay=True,
                 future_policy_applied_to_historical_measured=False, real_model_compatibility_verified=False)
    value['display_sha256'] = p.sha(value)
    return value


def render(value, language='en'):
    p.require(language in ('en', 'zh') and value['version'] == VERSION
              and value['display_sha256'] == p.sha({k:v for k,v in value.items() if k != 'display_sha256'}), 'Changed portable report')
    zh = language == 'zh'; cost = value['current_project_budget']
    header = ('# 本地归档导入核验\n\n只认可已有封存凭据；复制文件、重命名或自行计算哈希不会建立新信任。仍需要本项目的已核验来源文件。\n\n'
              if zh else '# Local saved-evidence import\n\nOnly previously anchored authority is accepted. Copying, renaming or self-hashing files cannot create trust. Local pinned source dependencies are required.\n\n')
    header += (f"当前估算及预留：${cost['estimated_reserved_total_usd']}；剩余${cost['remaining_usd']}。以下旧报告中的金额保留原历史含义，不用于计算当前可用额度。\n\n" if zh else
               f"Current estimated/reserved exposure: ${cost['estimated_reserved_total_usd']}; remaining ${cost['remaining_usd']}. Finances inside the original report below remain historical, not current headroom.\n\n")
    if value['kind'] == 'measured_readout':
        header += ('本次只核验并重现已封存的实测读数，没有重新回放执行账本或评分；未把新90%门槛套用到旧结果。不是接入任意合作方模型的能力证明。\n\n' if zh else
                   'This reproduces an authenticated sealed measured readout; it is NOT a new journal replay or regrade. The future 90% rule is NOT applied to these old results. Arbitrary partner-model compatibility is not established.\n\n')
        body = measured.render(value['report'], language)
    elif value['kind'] == 'fixture_archive': body = c.saved.render(value['report'], language)
    else: body = c.render(value['report'], language)
    return header + body
