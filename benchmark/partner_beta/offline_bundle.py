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
# The explicit public-synthetic allowlist is now just over 16 MiB. Keep a
# finite payload ceiling with room for maintained documentation; do not widen
# the member allowlist, per-file ceiling, or credential checks.
MAX_TOTAL_BYTES = 20 * 1024 * 1024
# Keep the payload ceiling; bound manifest overhead separately in both lanes.
MAX_MANIFEST_BYTES = 256 * 1024
SECRET = re.compile(rb'(?<![A-Za-z0-9])(?:sk-[A-Za-z0-9_-]{24,}|AIza[A-Za-z0-9_-]{30,}|xai-[A-Za-z0-9_-]{30,})')

# Explicit runtime closure of the supported CLI, not a recursive repository copy.
# Legacy provider symbols are imported by S36; their API functions are never used
# by the supported offline commands. No live runner/admission registry is shipped.
CODE = (
    'benchmark/partner_beta/grading_resolution_v1.py',
    'benchmark/partner_beta/prospective_evidence_catalog_v1.py',
    'tests/test_grading_resolution.py',
    'benchmark/partner_beta/reliability_v2.py',
    'tests/test_reliability_report.py',
    'benchmark/partner_beta/unified_evidence_tasks_v1.py',
    'benchmark/partner_beta/unified_source_fidelity_v2.py',
    'benchmark/partner_beta/unified_draft_continuation_reporting_v2.py',
    'benchmark/partner_beta/unified_draft_review_reporting_v1.py',
    'benchmark/partner_beta/unified_anchor_lab_v1.py',
    'benchmark/partner_beta/unified_nonce_reporting_v1.py',
    'benchmark/partner_beta/unified_natural_closeout_v1.py',
    'benchmark/partner_beta/unified_natural_reporting_v1.py',
    'benchmark/partner_beta/unified_five_level_reporting_v1.py',
    'benchmark/partner_beta/unified_five_level_panel_v1.py',
    'benchmark/partner_beta/unified_provider_bridge_v1.py',
    'benchmark/partner_beta/unified_collector_v1.py',
    'benchmark/partner_beta/unified_material_readiness_v1.py',
    'benchmark/partner_beta/unified_scoring_v1.py',
    'benchmark/partner_beta/beta_readiness_reporting_v1.py',
    'benchmark/partner_beta/budget_refresh_reporting_v1.py',
    'benchmark/partner_beta/unified_scoring_design_v1.py',
    'benchmark/partner_beta/unified_reconciliation_v1.py',
    'benchmark/partner_beta/unified_saved_compatibility_v1.py',
    'benchmark/partner_beta/symptom_check_v5.py',
    'benchmark/partner_beta/readiness_finer_v1.py',
    'benchmark/partner_beta/readiness_category_v1.py',
    'benchmark/partner_beta/beta_readiness_panel_v1.py',
    'benchmark/partner_beta/beta_readiness_analysis_v1.py',
    'benchmark/partner_beta/evidence_semantics_proposal_v1.py',

    'benchmark/partner_beta/new_category_pilot_v1.py',
    'benchmark/partner_beta/new_category_analysis_v1.py',
    'benchmark/partner_beta/new_category_reporting_v1.py',
    'benchmark/partner_beta/action_premise_contract_v1.py',
    'benchmark/partner_beta/new_category_readiness_v1.py',
    'benchmark/partner_beta/symptom_semantic_review_v1.py',
    'benchmark/partner_beta/symptom_check_v4.py',
    'benchmark/partner_beta/symptom_check_panel_v4.py',
    'benchmark/partner_beta/symptom_panel_analysis_v1.py',
    'benchmark/partner_beta/contract_boundary_v1.py',
    'benchmark/partner_beta/contract_boundary_analysis_v1.py',
    'benchmark/partner_beta/category_span_review_v1.py',
    'benchmark/partner_beta/mixed_finer_v1.py',
    'benchmark/partner_beta/mixed_finer_analysis_v1.py',
    'benchmark/partner_beta/finer_unsent_analysis_v1.py',
    'benchmark/partner_beta/category_contract_prototype.py',
    'benchmark/partner_beta/measured_category_v2.py',
    'benchmark/partner_beta/measured_category_analysis_v2.py',
    'benchmark/partner_beta/finer_clarification_v3.py',
    'benchmark/partner_beta/finer_clarification_panel_v3.py',
    'benchmark/partner_beta/finer_clarification_analysis_v3.py',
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
    'benchmark/partner_beta/workflow_views.py',
    'benchmark/partner_beta/remaining_analysis.py',
    'benchmark/partner_beta/balanced_controls.py',
    'benchmark/partner_beta/balanced_controls_analysis.py',
    'benchmark/partner_beta/category_fixture_import.py',
    'benchmark/partner_beta/broader_preparation.py',
    'benchmark/partner_beta/broader_response.py',
    'benchmark/partner_beta/semantic_quote_provider_v3.py',
    'benchmark/partner_beta/category_workflow.py',
    'benchmark/partner_beta/case_import_report.py',
    'benchmark/partner_beta/category_compatibility.py',
    'benchmark/partner_beta/category_score_bridge.py',
    'benchmark/partner_beta/generalization.py',
    'benchmark/partner_beta/generalization_analysis.py',
    'benchmark/partner_beta/category_observations.py',
    'benchmark/partner_beta/medsafe_trace.py',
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
    'config/unified_evidence_tasks_v1.json',
    'docs/UNIFIED_EVIDENCE_TASKS_V1.md',
    'tests/test_unified_evidence_tasks_v1.py',
    'config/unified_source_fidelity_v2.json',
    'docs/UNIFIED_SOURCE_FIDELITY_V2.md',
    'tests/test_unified_source_fidelity_v2.py',
    'data/projections/unified_draft_continuation_v2.json',
    'tests/test_unified_draft_continuation_reporting_v2.py',
    'data/projections/unified_draft_review_v1.json',
    'tests/test_unified_draft_review_reporting_v1.py',
    'config/unified_anchor_lab_v1.json',
    'tests/test_unified_anchor_lab_v1.py',
    'data/projections/unified_nonce_native_v1.json',
    'tests/test_unified_nonce_reporting_v1.py',
    'data/projections/unified_natural_native_v1.json',
    'tests/test_unified_natural_closeout_v1.py',
    'data/projections/unified_natural_inventory_v1.json',
    'tests/test_unified_natural_reporting_v1.py',
    'data/projections/unified_five_level_native_v1.json',
    'tests/test_unified_five_level_reporting_v1.py',
    'tests/test_unified_five_level_panel_v1.py',
    'data/proposals/unified_five_level_panel_v1.json',
    'tests/test_unified_provider_bridge_v1.py',
    'tests/test_unified_collector_v1.py',
    'tests/test_unified_material_readiness_v1.py',
    'tests/test_unified_collector_reporting_v1.py',
    'docs/UNIFIED_COLLECTOR_V1.md',
    'config/unified_beta_scoring_v1.json',
    'tests/test_unified_scoring_v1.py',
    'data/alpha/global_core_cases.jsonl',
    'data/proposals/category_anchors_v1.json',
    'data/projections/beta_readiness_v1_closeout.json',
    'data/projections/budget_refresh_v1.json',
    'docs/BETA_READINESS_V1.md',
    'docs/UNIFIED_BENCHMARK_V1_PROPOSAL.md',
    'tests/test_beta_readiness_reporting_v1.py',
    'tests/test_unified_scoring_design_v1.py',
    'tests/test_unified_reconciliation_v1.py',
    'tests/test_unified_saved_compatibility_v1.py',
    'data/proposals/new_category_pilot_v1.json',
    'data/proposals/beta_readiness_panel_v1.json',
    'data/proposals/readiness_category_v1.json',
    'tests/test_beta_readiness_v1.py',
    'tests/test_evidence_semantics_proposal_v1.py',
    'tests/test_new_category_pilot_v1.py',
    'tests/test_new_category_reporting_v1.py',
    'data/projections/new_category_pilot_v1_closeout.json',
    'docs/NEW_CATEGORY_PILOT_V1_READOUT.md',
    'data/proposals/action_premise_contract_v1.json',
    'data/proposals/new_category_readiness_v1.json',
    'docs/ACTION_PREMISE_CATEGORY_V1.md',
    'tests/test_action_premise_category_v1.py',
    'data/projections/symptom_semantic_review_v1.json',
    'docs/SEMANTIC_REVIEW_V1.md',
    'tests/test_symptom_semantic_review_v1.py',
    'data/proposals/symptom_check_panel_v4.json',
    'data/projections/symptom_check_v4_closeout.json',
    'data/projections/symptom_check_v4_interpretation.json',
    'docs/SYMPTOM_CHECK_V4_READOUT.md',
    'tests/test_symptom_check_v4.py',
    'tests/test_symptom_check_reporting_v4.py',
    'data/proposals/contract_boundary_v1.json',
    'data/projections/contract_boundary_v1_closeout.json',
    'docs/CONTRACT_BOUNDARY_READOUT.md',
    'tests/test_contract_boundary_reporting_v1.py',
    'tests/test_contract_boundary_v1.py',
    'data/proposals/mixed_finer_v1.json',
    'data/projections/mixed_finer_v1_closeout.json',
    'docs/MIXED_FINER_INTERPRETATION.md',
    'tests/test_category_span_review_v1.py',
    'tests/test_mixed_finer_v1.py',
    'tests/test_mixed_finer_reporting_v1.py',
    'data/projections/finer_unsent_v1_closeout.json',
    'data/proposals/finer_unsent_v1.json',
    'tests/test_finer_unsent_v1.py',
    'tests/test_finer_unsent_reporting_v1.py',
    'docs/CATEGORY_FINER_READOUT.md',
    'data/projections/measured_category_v2_closeout.json',
    'data/projections/finer_clarification_v3_closeout.json',
    'data/proposals/measured_category_v2.json',
    'data/proposals/finer_clarification_v3.json',
    'tests/test_measured_category_v2.py',
    'tests/test_finer_clarification_v3.py',
    'tests/test_category_finer_reporting.py',
    'tests/test_category_contract_prototype.py',
    'docs/GENERALIZATION_READOUT_V1.md',
    'data/projections/generalization_closeout_v1.json',
    'tests/test_generalization_reporting.py',
    'data/proposals/generalization_v1.json',
    'tests/test_generalization.py',
    'tests/test_category_score_bridge.py',
    'data/proposals/balanced_controls_v1.json',
    'data/projections/balanced_controls_closeout_v1.json',
    'tests/test_balanced_controls.py',
    'tests/test_balanced_controls_analysis.py',
    'tests/test_balanced_controls_reporting.py',
    'tests/test_category_fixture_import.py',
    'data/projections/broader_remaining_closeout_v1.json',
    'tests/test_remaining_analysis.py',
    'data/projections/category_numeric_compatibility_v1.json',
    'tests/test_category_compatibility.py',
    'data/projections/broader_unsent_closeout_v1.json',
    'tests/test_broader_unsent_reporting.py',
    'data/projections/broader_live_closeout_v1.json',
    'tests/test_broader_live_reporting.py',
    'tests/test_broader_response.py',
    'data/projections/broader_launch_readiness_v1.json',
    'tests/test_broader_preparation.py',
    'data/projections/broader_development_panel_v1.json',
    'data/projections/category_contrasts_view_v1.json',
    'tests/test_category_workflow.py',
    'tests/test_case_import_report.py',
    'data/projections/category_panel_view_v1.json',
    'data/projections/compact_assessment_view_v1.json',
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
    require(len(blobs[MANIFEST_NAME]) <= MAX_MANIFEST_BYTES, 'Bundle manifest exceeds limit')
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
        require(sum(r.file_size for r in rows if r.filename != MANIFEST_NAME) <= MAX_TOTAL_BYTES,
                'Bundle expansion exceeds payload limit')
        require(z.getinfo(MANIFEST_NAME).file_size <= MAX_MANIFEST_BYTES, 'Bundle manifest exceeds limit')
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
