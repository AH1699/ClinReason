# Broader saved-answer comparison: scope and reading guide

Closed result: [23/24 judgments accepted; one timing exclusion](../reports/saved_extension_v1/MEASURED_EN.md).
The unit completed its permitted traversal without retries. See the result for
actual coverage and cost; the limits below describe its frozen execution rules.

This is a bounded extension of the existing real comparison, not a new scoring
system. It uses original Gemini 3.5 Flash-Lite answers and the matching MiniMax
M3.1 Flash baseline. Gemini 3.8 Flash is the judge for both. Candidate-specific
generation settings remain recorded; no answer is regenerated.

## What was selected

Before new grades were available, the rule selected the first two eligible,
unused families in catalog-ID order in each category. Both English and Chinese,
with initial and update stages, were required. Selection was not based on scores.

| Category | Additional families | Planned conversations | New judgments |
|---|---|---:|---:|
| Clinical reasoning | REASON-014, REASON-015 | 4 | 8 |
| Medication safety | MEDSAFE-013, MEDSAFE-014 | 4 | 8 |
| Triage | TRIAGE-017, TRIAGE-018 | 4 | 8 |

The extension covers 72 criterion-language positions. The previous three-family,
six-conversation comparison remains separate and unchanged. If all new judgments
are accepted, compatible combined coverage is nine families, 18 conversations,
108 criterion-language positions—not the full 34/68/446 panel.

The original answer events, captures, model settings, source bytes, stage history
and v2 judge payloads are authenticated. Older reservation records are checked
under their original schema; absent fields are not retroactively invented.

## How to read a result

Only an authenticated, closed journal may produce a measured report. The report
separates the added sample from cumulative compatible evidence. Each section
states planned, complete and paired-complete conversation counts. Accepted
judgments feed the unchanged scorer; a missing stage leaves that conversation's
score unavailable. Rejected or uncertain outcomes are never replaced with zero.

Overall and category figures describe the named sample. They do not establish a
full-panel Gemini headline, global ranking or clinical validity. Scoring intervals
represent unresolved rubric credit, not statistical confidence intervals. Possible
same-provider judging bias remains unmeasured. Expert and bilingual sign-off are
still pending, and exposed confirmation data cannot become a new untouched test.

## Execution and budget

One unit, `994c6dc0-1543-4f50-9371-29569368c0bf`, permits at most 24 sequential
judgments and $2 estimated/reserved exposure. The fixed deadline is November 7,
2026, 9:46:18 p.m. New York EST. Each dispatch needs room for the unchanged
240-second request timeout plus 180 seconds of local work. No retries, resume,
refill, fallback, replacement or automatic successor.

Starting exposure is $37.923258 of the same $50. Admission of the full $2 envelope
would make it $39.923258, leaving $10.076742. The old $23 holds and prior $7.10/$2
envelopes stay counted once, including the original $5 reservation. Child usage
is contained within its envelope, not added a second time.

Published Standard prices are $0.75 per million input tokens and $3.75 per million
output tokens including thinking. The running estimate uses actual coherent
usage, a 30% cushion and $0.05/request allowance. Uncertain charges keep their
allocation; if the next conservative allocation cannot fit, the unit stops.
These are estimates, not invoices. See [Google pricing](https://aistudio.google.com/docs/pricing)
and the frozen local evidence at `data/audit/saved_answer_extension_v1_public_evidence.json`.

The 18 offline checks passed before enrollment. Their mechanical responses are
not model results. Readiness and preflight records explicitly report zero paid
claims/calls; only subsequent journal events establish admission and dispatch.

For a closed unit only, the read-only replay command is:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m benchmark.partner_beta.saved_extension_live_v1 replay
```

For a readable report, use `python3 -m scripts.saved_extension_report_v1 --language en`
with `PYTHONDONTWRITEBYTECODE=1` (also `zh` or `json`).
This verifies saved evidence without sending requests or reading credentials.
Do not use `run` to inspect status: consumed or partial storage must never restart.
