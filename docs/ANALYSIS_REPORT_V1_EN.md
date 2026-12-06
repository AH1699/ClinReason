# Reading a beta benchmark report

This offline report is the current readable entry point. It authenticates the
existing measured results and uses the durable archives for two clearly separate
simulation examples. It does not execute, resume or regrade a benchmark.

## Start here

[Measured reference](../reports/analysis_v1/MEASURED_EN.md) shows the saved
MiniMax M3.1 Flash answers judged by Gemini 3.8 Flash: **96.65**, 68/68 complete
conversations, with 42/68 perfect scores. The unchanged topic scores are shown
alongside English/Chinese coverage. This is a narrow, exposed, provisional
reference—not a calibrated clinical benchmark or a model ranking. The user's
desired score distribution is not a license to force scores toward 80.

From the project directory:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.analysis_report_v1
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.analysis_report_v1 --language zh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.analysis_report_v1 measured --language json
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.analysis_report_v1 verify
```

The CLI writes only to stdout. `seal` produces verification data; it does not
write a receipt. The authenticated builders are the public entry points; the
pure text formatter alone does not authenticate arbitrary supplied objects.

## What each part means

- Overall/topic scores retain the original arithmetic. Missing is not zero;
  complete scoring intervals retain both bounds, not a midpoint or confidence
  claim. No prospective partial score or coverage cutoff has been adopted.
- Initial/update candidate and judge completeness is separate. Logical slots
  are not physical-call or billing counts. Unknown, rejected, unsent and blocked
  remain distinct; saved state is not process liveness or resend permission.
- Critical errors, hard fails and independent review are shown separately.
  Unassessed safety never means safe. No detected error is not certification.
- The proposed full-34-family mapping retains 344 primary, 102 mixed and zero
  unmapped bilingual criterion units. Mixed/secondary tags add no duplicate
  credit. Raw credit, valid/applicable/planned counts and reduced ratios are
  separate; a reduced fraction denominator is not the sample size. These are
  not formal ability subscores. Communication is unmeasured; correctness and
  uncertainty cover only six and one unique criteria respectively.

## Examples and comparisons

[Complete simulation](../reports/analysis_v1/COMPLETE_EN.md),
[interrupted simulation](../reports/analysis_v1/INTERRUPTED_EN.md), and their
[compatible comparison](../reports/analysis_v1/COMPARE_FIXTURES_EN.md) reuse
already-saved archives, with no new simulation. CLI sources are `complete`,
`interrupted`, and `compare-fixtures`. The simulation's 50.00 is not a model
result. Comparison preserves original and common denominators; differences and
ranking remain null. There is no second compatible measured model to rank.

[Structured readout](../data/audit/analysis_report_v1_readout.json) contains
source identities, hashes, case states and stage/criterion evidence pointers.
It omits prompt/answer bodies, rationales, raw captures and credentials. Text
identifiers are escaped. The two failed finer pilots retain their original
rejected/partial status. No old source or receipt is rewritten.

This increment adds zero calls, cost or reservations. Recorded estimated and
reserved exposure stays **$28.823258**, leaving **$21.176742** from the same $50;
all $23 historical holds remain. Estimates are not invoices. This report grants
no paid authority, and makes no scoring, mapping or clinical-readiness adoption.
