"""Local-only, allowlisted offline beta packaging. No publication or live run.

The member manifest checks archive integrity, not provider provenance or release
clearance. Historical paths and source bytes are preserved inside the bundle.
"""
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import stat
import zipfile

from benchmark.partner_beta import submission_preview as submission

ROOT = Path(__file__).resolve().parents[2]
ARCHIVE_NAME = 'clinreason-offline-beta.zip'
MANIFEST_NAME = 'MANIFEST.json'
MAX_FILE_BYTES = 4 * 1024 * 1024
MAX_TOTAL_BYTES = 16 * 1024 * 1024
SECRET = re.compile(rb'(?<![A-Za-z0-9])(?:sk-[A-Za-z0-9_-]{24,}|AIza[A-Za-z0-9_-]{30,}|xai-[A-Za-z0-9_-]{30,})')

# Explicit runtime closure of the supported CLI, not a recursive repository copy.
# Legacy provider symbols are imported by S36; their API functions are never used
# by the supported offline commands. No live runner/admission registry is shipped.
CODE = (
    'benchmark/__init__.py', 'benchmark/boundary_s30.py', 'benchmark/boundary_s30_draft.py',
    'benchmark/boundary_s32_draft.py', 'benchmark/boundary_s35_draft.py', 'benchmark/candidate_exchange.py',
    'benchmark/config.py', 'benchmark/criterion_anchors.py', 'benchmark/db.py', 'benchmark/local_settings.py',
    'benchmark/minimax_s34.py', 'benchmark/multiturn.py', 'benchmark/multiturn_diagnostics.py',
    'benchmark/multiturn_judging.py', 'benchmark/partner_beta/__init__.py',
    'benchmark/partner_beta/criterion_trace.py', 'benchmark/partner_beta/evidence_report.py',
    'benchmark/partner_beta/category_comparisons.py',
    'benchmark/partner_beta/submission_report.py',
    'benchmark/partner_beta/submission_comparison.py',
    'benchmark/partner_beta/text_observation_report.py',
    'benchmark/partner_beta/model_report.py',
    'benchmark/partner_beta/score_display.py',
    'benchmark/partner_beta/interpretation_calibration.py',
    'benchmark/partner_beta/offline_scoring_examples.py',
    'benchmark/partner_beta/submission_coverage.py', 'benchmark/partner_beta/coverage_policy_v1.py',
    'benchmark/partner_beta/missing_reporting_v1.py', 'scripts/coverage_proposal_counts_v1.py',
    'benchmark/partner_beta/anchored_components_v1.py', 'benchmark/partner_beta/anchored_components_v2.py',
    'benchmark/partner_beta/semantic_quote_contract_v2.py',
    'benchmark/partner_beta/adapter.py', 'benchmark/partner_beta/budget.py',
    'benchmark/partner_beta/item_diagnostics.py', 'benchmark/partner_beta/submission_preview.py',
    'benchmark/partner_beta/offline_bundle.py', 'benchmark/pipeline.py', 'benchmark/provenance.py',
    'benchmark/providers/__init__.py', 'benchmark/providers/base.py', 'benchmark/providers/gemini.py',
    'benchmark/providers/grok.py', 'benchmark/providers/http_json.py',
    'benchmark/providers/minimax_conversation.py', 'benchmark/providers/mock.py',
    'benchmark/providers/observed_http.py', 'benchmark/reviews.py', 'benchmark/scoring.py',
    'benchmark/scoring_s26.py', 'benchmark/scoring_s28.py', 'benchmark/scoring_s31.py',
    'benchmark/scoring_s33.py', 'benchmark/scoring_s36.py', 'benchmark/transport_s29.py',
    'benchmark/validation.py', 'scripts/__init__.py', 'scripts/beta.py', 'scripts/beta_saved_scores_v1.py',
)
MATERIAL = (
    '.python-version', 'docs/BETA_WORKFLOW.md', 'docs/BETA_BUNDLE_README.md',
    'reports/beta_handoff/report.json', 'reports/beta_handoff/REPORT_EN.md', 'reports/beta_handoff/REPORT_ZH.md',
    'reports/model_comparison_beta_v1/report.json', 'reports/model_comparison_beta_v1/REPORT_EN.md',
    'reports/model_comparison_beta_v1/REPORT_ZH.md', 'reports/model_comparison_beta_v1/manifest.json',
    'reports/beta_observations_v2/report.json', 'reports/offline_component_contrasts_v1/report.json',
    'reports/source_fidelity_offline_example/example.json',
    'reports/source_fidelity_offline_example/EXAMPLE.md', 'data/proposals/source_fidelity_contrast_v1.json',
    'reports/record_completeness_bilingual_v1/EXAMPLE.md',
    'reports/record_completeness_bilingual_v1/LIVE_RESULT.md',
    'reports/record_completeness_bilingual_v1/observations.json',
    'data/audit/s95_case_category_report.json', 'data/examples/triage_020_trace.json',
    'data/examples/finer_triage_contrasts.json',
    'data/proposals/prospective_action_observation_v1.json',
    'data/audit/accepted_review_v1_closeout.json', 'data/audit/canonical_medsafe025_closeout.json',
    'data/audit/exposure_observation_closeout.json',
    'data/audit/four_text_reviews_closeout.json',
    'data/audit/fresh_calibration_activation_stop.json',
    'data/audit/calibration_corrected_closeout.json',
    'data/audit/partner_beta_calibration_baseline_v1.json',
    'data/proposals/fresh_interpretation_calibration.json',
    submission.SCOPE, submission.CONTRACT,
    'tests/__init__.py', 'tests/test_beta_workflow.py', 'tests/test_evidence_report.py',
    'tests/test_submission_preview.py', 'tests/test_offline_bundle.py', 'tests/test_category_comparisons.py',
    'tests/test_paired_ceilings.py',
    'tests/test_model_report.py',
    'tests/test_interpretation_calibration.py',
    'tests/test_offline_scoring_examples.py',
    'tests/test_submission_details.py',
    'tests/test_submission_report.py',
    'tests/test_submission_comparison.py',
    'tests/test_submission_coverage.py', 'data/audit/coverage_policy_v1_verified.json',
    'config/finer_anchor_criteria_v1.json', 'data/audit/finer_anchor_pilot_v1_manifest.json',
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def safe_name(name):
    require(type(name) is str and name and '\\' not in name, 'Unsafe bundle member name')
    path = PurePosixPath(name)
    require(not path.is_absolute() and '..' not in path.parts and str(path) == name, 'Unsafe bundle member path')
    require(not any(part.startswith('.env') or part in ('.git', '__pycache__', 'purchasedAssets') for part in path.parts)
            and path.parts[0] != 'work', 'Private/runtime material is not allowed in the offline bundle')
    return name


def members():
    """Expand only the source-bound public-synthetic scope, never filesystem globs."""
    catalog = submission.catalog()
    sources = set(CODE) | set(MATERIAL) | set(submission.SOURCES)
    for entry in catalog.values():
        sources.update(entry['binding'][k] for k in ('case_path', 'anchor_path', 'provenance_path'))
    result = {safe_name(name): name for name in sorted(sources)}
    result['README.md'] = 'docs/BETA_BUNDLE_README.md'
    require(MANIFEST_NAME not in result, 'Manifest name reserved')
    return result


def _read_source(name):
    path = ROOT / safe_name(name)
    require(path.absolute() == path.resolve() and path.is_file(), 'Missing or linked bundle source: ' + name)
    before = path.stat()
    require(before.st_nlink == 1 and before.st_size <= MAX_FILE_BYTES, 'Linked/oversized bundle source: ' + name)
    raw = path.read_bytes(); after = path.stat()
    require((before.st_ino, before.st_size, before.st_mtime_ns) ==
            (after.st_ino, after.st_size, after.st_mtime_ns), 'Source changed during read: ' + name)
    require(not SECRET.search(raw), 'Potential credential pattern in bundle source: ' + name)
    return raw


def collect():
    mapping = members()
    cache = {name: _read_source(name) for name in sorted(set(mapping.values()))}
    require(sum(len(cache[source]) for source in mapping.values()) <= MAX_TOTAL_BYTES, 'Bundle size limit exceeded')
    # Validate saved evidence with its existing readers; this does not regrade it.
    from scripts import beta
    beta.checked(beta.EXAMPLE, beta.EXAMPLE_SHA)
    beta.checked(beta.FIDELITY_EXAMPLE, beta.FIDELITY_EXAMPLE_SHA)
    beta.checked(beta.CLOSEOUT, beta.CLOSEOUT_SHA)
    beta.checked(beta.CANONICAL_CLOSEOUT, beta.CANONICAL_CLOSEOUT_SHA)
    beta.scores.build(); beta.evidence_report.build()
    from benchmark.partner_beta import submission_report
    submission_report.sources()
    submission_report.coverage.sources()
    for name, raw in cache.items():
        require(sha((ROOT / name).read_bytes()) == sha(raw), 'Source changed while collecting: ' + name)
    blobs = {member: cache[source] for member, source in mapping.items()}
    manifest = {'format': 'clinreason-offline-beta-bundle', 'python': '3.11.13 tested; standard library only',
        'members': {member: {'sha256': sha(raw), 'bytes': len(raw), 'source_path': mapping[member]}
                    for member, raw in sorted(blobs.items())},
        'scope_sha256': submission.SCOPE_SHA, 'source_bytes_preserved': True,
        'local_only': True, 'publication_performed': False, 'redistribution_cleared': False,
        'provider_provenance_authenticated_by_manifest': False, 'live_admission': False,
        'new_paid_calls': 0, 'credentials_included': False, 'financial_ledgers_included': False,
        'raw_run_journals_included': False, 'purchased_assets_included': False,
        'clinical_validation': False, 'unsupported_historical_links_require_native_repository': True}
    blobs[MANIFEST_NAME] = (json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + '\n').encode()
    return blobs


def verify(archive):
    """Inspect only. Hashes detect corruption, not a trusted signer or approval."""
    with zipfile.ZipFile(archive) as z:
        rows = z.infolist(); names = [r.filename for r in rows]
        require(len(names) == len(set(names)) and MANIFEST_NAME in names, 'Duplicate or missing manifest')
        for row in rows:
            safe_name(row.filename)
            require(not row.is_dir() and stat.S_ISREG(row.external_attr >> 16), 'Non-regular bundle member')
            require(row.file_size <= MAX_FILE_BYTES, 'Oversized bundle member')
        require(sum(r.file_size for r in rows) <= MAX_TOTAL_BYTES, 'Bundle expansion exceeds limit')
        manifest = json.loads(z.read(MANIFEST_NAME))
        require(manifest['format'] == 'clinreason-offline-beta-bundle'
                and manifest['local_only'] is True and manifest['live_admission'] is False,
                'Not an offline-only bundle')
        require(set(names) == set(manifest['members']) | {MANIFEST_NAME}, 'Bundle inventory differs')
        for name, item in manifest['members'].items():
            raw = z.read(name)
            require(len(raw) == item['bytes'] and sha(raw) == item['sha256'], 'Bundle integrity mismatch: ' + name)
            require(not SECRET.search(raw), 'Potential credential pattern in archive')
    return {'files': len(manifest['members']), 'uncompressed_bytes': sum(r.file_size for r in rows),
            'manifest': manifest}


def build(destination):
    path = Path(destination)
    require(not path.exists(), 'Bundle destination already exists; choose a new directory')
    require(path.absolute() == path.resolve(), 'Linked bundle destination denied')
    blobs = collect()
    path.mkdir(parents=True, exist_ok=False)
    archive = path / ARCHIVE_NAME
    with zipfile.ZipFile(archive, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name, raw in sorted(blobs.items()):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3; info.external_attr = (stat.S_IFREG | 0o644) << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, raw, compresslevel=9)
    result = verify(archive)
    return {'archive': str(archive.resolve()), 'archive_sha256': sha(archive.read_bytes()),
            'archive_bytes': archive.stat().st_size, 'payload_files': result['files'],
            'uncompressed_bytes': result['uncompressed_bytes'], 'verified_integrity': True,
            'local_only': True, 'published': False, 'new_paid_calls': 0,
            'provenance_authenticated_by_manifest': False, 'redistribution_cleared': False}
