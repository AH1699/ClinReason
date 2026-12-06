# Current beta analysis report

The current local report presents the full MiniMax baseline and the smaller,
accepted measured Gemini comparison separately. It preserves the original
scoring arithmetic, coverage, safety observations and evidence identities.

## Open or reproduce the report

Open the [English report](../reports/analysis_v2/MEASURED_EN.md) or
[Chinese report](../reports/analysis_v2/MEASURED_ZH.md). From the project root:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.analysis_report_v2 --language en
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.analysis_report_v2 --language zh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.analysis_report_v2 --language json
```

These commands print to stdout only. They authenticate fixed local receipts and
captures, load the existing full baseline and invoke the existing closed-unit
replay in an isolated local interpreter. No model call, credential read,
enrollment, ledger write, simulation, upload or publication occurs. This is not
a generic importer for arbitrary partner output.

## Read the two scopes correctly

The full baseline is MiniMax M3.1 Flash: 34 families, 68 conversations and 446
criterion-language instances. Its original overall remains 96.65; medication
safety 96.96, reasoning 94.79 and triage 98.21.

The measured comparison is only MEDSAFE-015, REASON-019 and TRIAGE-024, each in
English and Simplified Chinese: three families and six conversations, one family
per category. Its MiniMax baseline is 95.28, compared with Gemini 3.5 Flash-Lite
at 88.89. Do not compare 96.65 directly with 88.89 as though coverage matched.
The Gemini full-panel score remains unavailable, not zero.

Gemini 3.8 Flash judges both candidates. Same-provider judging of the Gemini
candidate is a possible bias/limitation, not measured bias or evidence of an
advantage. Model-specific candidate settings and common judge/scorer identities
are displayed. Clinical and bilingual sign-off remain pending, without blocking
the engineering beta. No global ranking or calibration-complete claim is made.

Historical S99 results, fixtures, finer pilots and incomplete outcomes are not
merged into the measured comparison. Exact fractions and original conversation
scores remain in JSON. Missingness, score intervals, safety and independent
review observations remain distinct; partial aggregation, coverage cutoffs and
formal ability scores remain unadopted.

## Current finances and fail-closed behavior

At this verified snapshot, estimated/reserved exposure is $37.923258, available
$12.076742 within the same $50. All $23 historical holds, prior $7.10 envelope
and new $2 envelope remain counted once. The $0.747003 cushioned child estimate
is inside the $2. Report generation adds zero calls, cost or reservations.
Estimates are not invoices; billing exports are not a prerequisite.

Stale or mismatched receipts, settings, source/capture hashes, incomplete slice
evidence and a changed ledger inventory are rejected before a complete comparison
is rendered. A later financial state needs an authenticated current integration,
not silent reuse of these balances. The sealed v1 reports remain unchanged.

The focused suite is `python3 -m unittest tests.test_analysis_report_v2 -v`.
It covers the actual local replay, exact scores/coverage, EN/ZH wording, source
and settings tamper, incomplete evidence and read-only command behavior. It is
not a clinical validation or full repository suite.

[Structured integrated readout](../data/audit/analysis_report_v2_readout.json) ·
[Verification receipt](../data/audit/analysis_report_v2_verified.json) ·
[Current operator guide](../BETA_OPERATOR_GUIDE_UNBOUND_EN.md)
