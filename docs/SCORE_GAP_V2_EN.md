# Saved-score explanation extension — completed

Native turn: `01a1c396-9975-74f2-b755-f0407b130117`.
This is an additive reporting increment, independent of the partner API. It
extends **Why the matched scores differ** using the accepted measured comparison;
it is not a new benchmark, a clinical review or a scoring revision.

## Read the result

- [English report](../reports/score_gap_v2/MEASURED_EN.md)
- [Chinese report](../reports/score_gap_v2/MEASURED_ZH.md)
- [Complete structured evidence and arithmetic](../reports/score_gap_v2/measured.json)
- [Verification receipt](../reports/score_gap_v2/verification.json)

The six added families are **HC-MT-MEDSAFE-013, HC-MT-MEDSAFE-014,
HC-MT-REASON-014, HC-MT-REASON-015, HC-MT-TRIAGE-017 and HC-MT-TRIAGE-018**.
The prior three families and their six conversations remain included and unchanged.
All **18 planned conversations** are retained, not just the 17 complete pairs.

## What explains the new differences?

These are statements about saved judge labels, not independent conclusions about
the medical correctness of the answers. The detailed report links every criterion
to the original requirement, anchors and accepted assessment.

| Added family | What the saved labels show |
|---|---|
| MEDSAFE-013 | Gemini loses half-credit on English update criterion 3. In Chinese it gains half-credit on initial criterion 2 but loses half-credit on update criteria 2 and 3. The higher update weight makes the net difference negative. |
| MEDSAFE-014 | English update criterion 2 differs (`met` to `partial`); Chinese labels match. |
| REASON-014 | All accepted labels match in both languages; both scores remain 100. |
| REASON-015 | English update criterion 3 improves (`partial` to `met`). Chinese initial criterion 2 improves, but update criterion 3 worsens; the two effects do not cancel. |
| TRIAGE-017 | Labels match in both languages; both models retain 95 in each language. |
| TRIAGE-018 | English initial criteria 1 and 2 improve, producing a 10-point difference. Chinese initial criteria 1 and 2 differ in the other direction, but the update is missing: no conversation delta can be calculated. |

Across all nine families, **17 accepted criterion-language positions differ and
88 match**. Three further positions are unavailable, not equal or zero.
There are 108 planned positions: 105 accepted Gemini labels and 108 baseline labels.
The new six-family subset accounts for 12 of the differing positions.

## Scores and the real remaining gap

The candidate identities are `gemini-3.5-flash-lite` and `MiniMax-M3.1-Flash`;
the judge is `gemini-3.8-flash`. Actual recorded generation settings, protocol
hashes and scoring definitions are in the report. Candidate settings differ.
The original design-compatibility restriction and
`numeric_comparison_eligible=false` remain in force.

| Cumulative nine-family scope | Gemini | MiniMax |
|---|---:|---:|
| Overall | Withheld | 95.83 |
| Triage | Withheld | 96.67 |
| Medication safety | 88.89 | 98.33 |
| Clinical reasoning | 95.28 | 92.50 |

The Chinese TRIAGE-018 update remains rejected under its original post-response
timing rule. An HTTP 200 capture is not an accepted score. This increment did not
decode or regrade that rejected body. The missing update blocks a Gemini overall
and triage point score under the frozen policy, but **does not block offline beta
reporting**. There is no 17-case substitute overall and no full-panel Gemini
headline. No old or uncertain request was resent.

The report distinguishes direct saved facts from arithmetic interpretation. It
retains exact criterion contributions, original rounded conversation grades,
rounding residuals, fixed category/family/language weights, all original intervals,
and missingness. The offline component-contrast examples are not grading evidence.
Same-provider judging bias remains unmeasured. Clinical and bilingual sign-off,
source-rights questions and jurisdictional applicability remain open; no fresh
holdout, global ranking or clinical-validity claim is made.

## Verification and preservation

One guarded preflight passed, followed by one report generation and one finite,
fail-fast suite: **16 passed, 0 failed, 0 unrun**. The suite covered source authority,
model/settings identities, accepted capture bindings, original rubrics, membership,
labels, score arithmetic, exact aggregation, rounding, missingness, uncertainty,
fact/inference separation, bilingual output, links/JSON pointers, negative tamper
cases and preservation.

The import phase used 333 reads / 3,647,461 file-size bytes, within the declared
1,200-read / 64 MiB limits. The entire pass took 4.604 seconds; this is this
verification's elapsed time, **not** a report-performance benchmark or evidence
about the earlier stopped profiler.

The verification bound 137 selected source files, preserved the known 24 ledger
hashes, and checked 14 stopped profiling/diagnosis artifacts without executing or
repairing them. The 16 extension/cumulative score cells and four full-panel cells
were preserved. There was no historical inventory rescan, old suite/replay,
database connection, provider/network attempt or guard violation.

Verification receipt SHA-256:
`2bdb844322ae2e8aa2af0f1841f02b71f234f60835c43bf17214a734119d0164`.
The one-shot verification command is consumed; do not rerun it or overwrite the
output directory. Existing v1 and accepted comparison artifacts remain intact.

## Cost and next step

New calls, cost, reservations and releases: **zero**. The last verified estimated
and reserved exposure remains **$39.923258**, with **$10.076742** available within
the same $50. Its timestamp is 2026-11-10 03:28:26.806922 UTC. The known ledger
bytes still match; this increment did not derive a new accounting snapshot or
require billing exports. The original $5 hold remains. Estimates are not invoices,
and this report does not grant spending authority.

No blocker was found for this offline increment. The next useful beta step is a
bounded usability review of these evidence-linked explanations, category scores
and unavailable-score messages. Any new scoring/coverage design or clinical
adjudication must be separately versioned, without altering these measured grades.
No automatic successor was started. CC has been informed of the completed work,
cost and remaining missing-score limitation.
