# Additive broader-next reporting

`build(panel, closeouts)` and `render(report)` are pure functions. They open no
files, ledger or provider connection and modify no inputs. They call the locked
`companions.evidence_review_v5.coverage.build` without changing its policy or
arithmetic. They always retain all 360 planned review slots.

Bare original-schema closeout dictionaries are accepted, including
`build(panel, [one_closeout])` for a unit readout. These produce explicitly
partial/unverified diagnostics, not official comparisons. No missing outcome
becomes an absent critical predicate or a numeric zero. Rejected proposed grades
stay diagnostic metadata.

For source-verified final collection, pass five bundles:

```python
{
    "batch": 1,
    "closeout": decoded_closeout,
    "closeout_bytes": exact_original_closeout_file_bytes,
    "verification": decoded_saved_verification,
    "source_refs": {"closeout": ".../CLOSEOUT.json", "verification": ".../VERIFICATION.json"},
    "request_sources": {
        review_slot_id: {"request_path": "...", "request_sha256": "...",
                         "capture_path": "...", "capture_sha256": "..."}
    }
}
```

The caller loads these only after safe saved-data verification. The builder
checks exact byte/object/hash equality and required closed verification flags;
it does not rerun the verifier or establish file authenticity itself. All five
batch closeouts must be source-verified before `official_models` is populated.
Stopped-but-verified batches retain their missing slots and may still fail the
locked coverage threshold. `official_comparison_available` additionally requires
all six matched category thresholds; safety can still withhold eligible overall.

Rows retain full accepted assessments, outcome/validation metadata, request and
answer identities, raw-review hashes, source pointers and optional capture refs.
Absent source references are not invented. The supplied verification object and
content hashes remain in the result. Critical definitions and domains are copied
from the panel. `reporting_domain_overrides` may label existing predicates only;
it cannot create predicates or replace an already declared different domain.
Unknown domain labels remain visible and classified `unspecified` rather than
silently becoming clinical safety.

Per-batch accounting snapshots are preserved separately. Rendering uses the
latest supplied fixed-order batch's incremental retained/available amounts and
its supplied `current_allowance_retained_micro` and cap; it never sums cumulative
holds or adds the prior $356.92 again. This is not a ledger or invoice check.

The coverage engine's generic safety counts are answer/language cells. Additional
domain counts are predicate/answer/language cells; present/unresolved/unassessed
can overlap across judges. All planned cells, including numerically excluded
families, remain in both inventories. Do not add these denominators together.

Run focused tests with:

`PYTHONDONTWRITEBYTECODE=1 python3.11 -m unittest companions.broader_next_reporting_v1.test_report`
