# Find every nonperfect saved case

The new appendix lists all **26 nonperfect conversations** in the authenticated
reference. It makes the lowest supported scores easy to locate without changing
any judgment or the original **34-family, 68-conversation, 446-criterion-language**
denominators. The other 42 conversations remain in the complete inventory.

Start with the [English appendix](../reports/attention_v1/MEASURED_EN.md), or run
this read-only command from the project root:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.case_attention_v1 --language en
```

Use `zh` for Chinese or `json` for the complete structured appendix. The command
authenticates the existing measured report and saved scorecard. It does not call
providers, read credentials, open ledger connections or write run records.

## What you can inspect

The first three entries are MEDSAFE-018 English **73.75**, MEDSAFE-019 English
**77.50** and REASON-029 English **82.50**. The full list contains 6 medication
safety, 16 clinical reasoning and 4 triage conversations; 14 are English and 12
are Chinese. These selected counts are not replacement category or language
denominators and do not establish a comparison between languages.

Each entry shows its exact family ID, language, topic, original displayed score,
reconstructed exact value and initial/update contributions. Family ID plus
language identifies the existing measurement cell. The composed `case_id` is not
a new case or separately authenticated native source variant ID; the sanitized
source supplies no separate native variant ID.

The 26 entries contain 32 non-met criterion observations: 31 `partial` and one
`missed`. No configured critical error was recorded for these entries. The
appendix links every non-met criterion and original score to its saved file and
JSON Pointer. Its JSON retains all criterion statuses and contributions for the
selected cases, plus all 68 original case identities, scores and source locators.
It does not reproduce prompts, answers, captures or hidden judge rationale.

## How ordering works

Initial criteria share 30 points and update criteria share 70. Within a stage,
`met` earns 1, `partial` earns 1/2 and `missed` earns 0. An `unclear` result keeps
its [0,1] credit bounds. The appendix reconstructs these contributions with exact
fractions, applies the existing deductions/caps and floors the result at zero.

The exact fractions are diagnostic reconstructions, **not separately saved
grades**. For example, a saved score of 83.33 reconstructs to 250/3, not 8333/100.
All 68 original bounds and point scores match the existing S26 float calculation
order and final two-decimal rounding. Exact-rational half-even rounding also
matches this particular reference, but is not adopted as a replacement policy.

Point results sort by exact value; family ID and language break only true exact
ties. Equal displayed decimals alone do not establish a tie. Intervals and
incomplete results stay in separate unranked sections, without midpoint, zero
imputation or an asserted ordering of overlapping intervals. This reference has
no interval or incomplete conversations. There is no top-N cutoff.

## Scores and cost stay unchanged

Overall **96.65**, triage **98.21**, medication safety **96.96** and clinical
reasoning **94.79** remain the original scores. A nonperfect grade is not an
independent clinical error finding. This appendix does not regrade, fit scores,
rank models or resolve the ceiling/calibration concern.

New calls, cost and reservations are **zero**. The same cumulative $50 budget
retains **$35.923258 estimated/reserved exposure**, leaving **$14.076742**.
All $23 historical holds, including the original $5, and the full $7.10 latest
unit envelope remain. Estimates are not invoices; no billing export is required.

All 24 focused test methods passed in 25.917 seconds, not a full repository suite.
The checks cover completeness, exact arithmetic and legacy rounding,
true/display-only ties, source pointers and hashes, error rules, missing and
interval behavior, sensitive-text exclusion and unchanged historical outputs.
They do not constitute clinical or bilingual expert review. This finite display
increment ends at evaluation; it starts no successor unit.

- [Structured appendix](../data/audit/case_attention_v1_readout.json)
- [Focused test log](../data/audit/case_attention_v1_tests.txt)
- [Verification and preservation receipt](../data/audit/case_attention_v1_verified.json)
- [Original measured report](../reports/analysis_v1/MEASURED_EN.md)
