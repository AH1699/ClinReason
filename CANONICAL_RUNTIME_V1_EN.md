# Canonical local beta workflow — verified offline milestone

November 9, 2026. Native task turn: `01a1bfc3-cf09-7b60-92d6-cf9c45556fe0`.

The local workflow now joins registration, execution, saved evidence, scoring,
bilingual reports and compatible comparison. **All 18 acceptance checks passed
once**, in 449.638 seconds. The four declared lifecycles produced 550 inert request
entries and **zero provider calls**. This is an engineering acceptance milestone,
not measured model performance, completed clinical calibration or live API access.

## Read the delivered results

From `/Users/guanyunhe/Documents/ChatGPT/ClinReason`:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.canonical_runtime_v1 report --name canonical-a --language en
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.canonical_runtime_v1 report --name canonical-a --language zh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.canonical_runtime_v1 report --name canonical-b --language json
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.canonical_runtime_v1 compare --left canonical-a --right canonical-b
```

These commands reopen saved evidence without execution, enrollment or provider
access. They accept a registered local run ID—not an arbitrary archive path,
supplied receipt hash or `verified` flag. Do not rerun the one-shot verifier or
reuse the consumed run names. The producer entry point is `run-inert`; creating
any further run is a separate operation, not an automatic continuation here.

Saved reports:

- [Complete run, English](data/fixtures/canonical_runtime_v1/results/canonical-a/ANALYSIS_EN.md)
  · [中文](data/fixtures/canonical_runtime_v1/results/canonical-a/ANALYSIS_ZH.md)
- [Interval run, English](data/fixtures/canonical_runtime_v1/results/canonical-b/ANALYSIS_EN.md)
  · [中文](data/fixtures/canonical_runtime_v1/results/canonical-b/ANALYSIS_ZH.md)
- [Closed partial run, English](data/fixtures/canonical_runtime_v1/results/canonical-unknown/ANALYSIS_EN.md)
  · [中文](data/fixtures/canonical_runtime_v1/results/canonical-unknown/ANALYSIS_ZH.md)
- [Full acceptance readout, including comparisons](data/audit/canonical_runtime_v1_readout.json)

## What actually ran

| New local run | Inert request entries | Complete / original conversations | Result |
|---|---:|---:|---|
| `canonical-a` | 272 | 68 / 68 | Overall and all three category scores: 50 |
| `canonical-b` | 272 | 68 / 68 | First conversation interval 45–55; overall interval 3895/78–3905/78 |
| `canonical-unknown` | 6 | 1 / 68 | Five accepted requests, one unknown; all category and overall scores withheld |
| `canonical-interrupted` | 0 | Not closed | Interrupted after a private fictional claim; no final score/report allowed |

The 50-point values come from deliberately mechanical partial-credit responses.
They say nothing about a real model's ability or the desired score distribution.
The interval run has no point estimate: its overall bounds are approximately
49.9359–50.0641. Missing observations are not zero and bounds are not midpoints.

The two complete runs have 68 common complete conversations. Their comparison
passes strict fictional-model compatibility checks and preserves the score
difference as the interval **−5/78 to +5/78**, not a winner or global ranking.
Comparing the complete run with the partial run retains the original 68-case
denominator and withholds the overall difference at 1/68 common coverage.

## One operator path, retained local origin

1. Read and bind the current actual project-budget/history snapshot without
   writing a real ledger. Keep fictional local accounting explicitly separate.
2. Use the proven generic/atomic operator to construct the full original plan.
   Before any private execution claim, retain exact source, candidate/judge
   settings, stage identities, scoring protocol and adopted coverage binding.
3. Run through the replaceable send/receive boundary. Version 1 admits only its
   concrete inert transport; the existing capture, codec, journal and scorer
   paths remain unchanged. No live transport implementation is installed.
4. Observe concrete private closure, preserve journal/capture/stored-score
   evidence, and publish closure while the exact private runtime still exists.
5. Clean up private runtime capabilities. Reopen the saved report by resolving
   the fixed local registration, replaying the immutable archived journal and
   checking stored scores and both report languages against that replay.
6. Compare distinct compatible registered results over common complete cases,
   applying the original per-group coverage floors.

The fixed application-controlled origin is under
`data/fixtures/canonical_runtime_v1/registrations/`; packages are separately under
`data/fixtures/canonical_runtime_v1/results/`. An imported copy does not enroll
itself. A new interpreter successfully reopened the complete report with all
execution callbacks denied and no private runtime left active.

This assumes a **trusted local application and host**. It is not signing,
remote attestation or protection against coherent malicious rewriting of code,
registration and results. No credential, privilege or external trust service was
created. The negative tampered copy is only a test artifact, not a registered run.

## Coverage and safety rules

Every run retained 34 families, 68 conversations and 272 candidate/judge stage
rows. No shortened panel or relaxed membership check was used.

| Category | Original count per language | Minimum complete per language |
|---|---:|---:|
| Triage | 7 | 7 |
| Medication safety | 13 | 12 |
| Clinical reasoning | 14 | 13 |

Floors are `ceil(9 × N / 10)` within each original category/language. A category
needs both languages; the overall needs all six groups. Arithmetic averages the
observed complete cases within language, then weights languages and categories
equally. Existing stage weights, critical-error rules and stored score intervals
are unchanged. Criterion diagnostics are not newly adopted quality-dimension
scores, and missing safety evidence is not evidence of safety.

The boundary checks used copied full-plan score records and were explicitly
labelled **pure mechanics, not executed results**. They verified that one missing
triage conversation withholds its category/overall, one missing medication or
reasoning conversation can meet its floor, and two in the same language cannot.

## Acceptance evidence and preservation

- [Test log](data/audit/canonical_runtime_v1_tests.txt): 18 passed; no failed or
  skipped methods and no repair/rerun.
- [Evidence](data/audit/canonical_runtime_v1_evidence.json) and
  [verification receipt](data/audit/canonical_runtime_v1_verified.json).
- Receipt SHA256: `ac5146111a6918485fe37fe34d1933dca62ea6f89e457d7bcb28ea7e658c26ab`.

Checks covered actual lifecycle persistence and cleanup; independent-process
reopening; bilingual CLI output; compatible and insufficient-common-case
comparison; unknown requests versus unknown closure; interruption; duplicate
identity refusal before enrollment; source/settings/protocol mismatches;
tampering; and concurrent access rejection. All eight real-operation guard
counters and all 17 independent-reader forbidden callback counters were zero.

All 1,530 protected files, the original 24 actual ledgers, the 1,659-file candidate
tree and recovered 13-file package remained intact. The successful portable
correction receipt and both stopped implementations remain unchanged and
unaccepted; neither stopped implementation was imported or executed.

New financial action: **$0**. Existing estimated/reserved exposure is
**$39.923258**, leaving **$10.076742** from the same $50 authorization. The original
$5 and all holds remain counted once. These are conservative estimates, not an
invoice. No schedule was changed and no successor run was started.

## Remaining live boundary

There is no blocker to using the delivered saved offline reports. A partner-ready
live run still needs a genuinely admitted production runtime, an authorized live
transport and secure credential/account binding using this same workflow. This
milestone did not enable those paths or establish real-model compatibility.
The current audit baseline is intentionally pinned; subsequent real budget
changes need a reviewed baseline refresh without rewriting old admission records.
Historical measured results retain their old sources, policies and scores.

Implementation: [runtime](benchmark/partner_beta/canonical_runtime_v1.py),
[read-only budget/history anchor](benchmark/partner_beta/canonical_runtime_audit_v1.py),
[CLI](scripts/canonical_runtime_v1.py), [acceptance tests](tests/test_canonical_runtime_v1.py).
