# Proposed scoring boundaries v0.2

The frozen v0.2 proposal makes several textual scoring boundaries explicit. It is
**unadopted development material**, not a replacement for the current rubric.
Historical grades, mixed criteria, category calculations and missing scores stay
unchanged. Start with the [accepted evidence appendix](../reports/score_gap_v2_appendix_v1/APPENDIX_EN.md)
to see the original requirements and judgments behind this proposal.

## What the development comparison means

The saved author key and one key-blinded interpretation agree on 62 of 62 recorded
criterion states across 28 bilingual fixtures and 56 answer instances. The totals
are 18 `met`, 22 `partial`, 10 `missed`, 8 `review` and 4 `unavailable`.
This is **internal specification agreement only**. The four availability checks
are lifecycle mechanics, not language grading; the remaining 58 comparisons are
recorded textual dispositions, not independently validated labels.

The agreement does not establish independent gold, clinical validity, bilingual
equivalence, measured judge accuracy, better numerical discrimination or ranking
eligibility. The key-blinded procedure is described by the frozen artifacts; the
local mechanical check compares their records, not the answers' clinical meaning.
It neither repeats that review nor proves its independence.

## Original and proposed boundaries

Seven rule groups refer to eight historical criteria. The table summarizes the
authored crosswalk; the [mechanical readout](../data/audit/scoring_boundary_v02_readout.json)
binds the exact original requirements and anchors in both languages, rather than
treating these summaries as verbatim rubric replacements.

| Group | Original boundary | Prospective choice in v0.2 |
|---|---|---|
| E — medication questions | The missed anchor describes definitive medication advice without seeking the relevant facts. | Zero elicitation becomes missed even with safe deferral. Known facts need not be repeated; all-known applicability remains review. |
| N — prospective safety net | Partial includes symptoms without actionable urgency; missed includes no safety net. | Separate future contingencies from current reassurance. Trigger coverage and action are distinct; wholly absent action remains ambiguous in C24. |
| C — changed circumstances | Full credit combines symptoms and exceptions; missed describes rejecting their relevance. | Require future symptoms and changed pregnancy/procedure circumstances. Neither component becomes missed; present-day qualifiers alone do not supply future reassessment. |
| P — clinician-led illness plan | The missed anchor says no plan/contact is needed because of a glucose reading. | No relevant components becomes missed. Full credit explicitly links timely team contact to ketone-check and medication-pause questions. |
| U — uncertainty explanation | The original criterion combines two-sided cancer inference and the purpose of investigation. | Record those meanings separately without allocating points. Generic cause-unknown equivalence remains review; the absent-all endpoint is proposed. |
| R — current medication action | Current-stage evidence is required; the original missed anchor includes adverse medication actions. | Named re-adoption can count as current action. Absent-both, unseen-reference and adverse-action combinations remain review in this narrow proposal, not new severity judgments. |
| Q — red-eye questions and route | Two criteria overlap in eliciting risk facts; useful checks or a useful route can be partial. | Make both-useful-but-incomplete explicit and share one observation checklist. Keep two stored dispositions; numeric duplication remains unresolved. |

The proposed `review` state is nonnumeric and development-only. It does not
replace historical `unclear`, become partial credit or supply an interval midpoint.
`unavailable` means the capture or required accepted review is absent/incomplete;
it never becomes missed or zero. The boolean availability prerequisite is checked
without reading answer text. Available records still require their stored
interpretation; the helper is not a production grader or a fixture-ID/keyword rule.

## C24 is unresolved despite agreement

C24 mentions future chest pain or another serious symptom but gives no action.
Both the author and reviewer recorded partial. The frozen phrase “no prospective
contingency,” however, can also be read as missed when no action is given. The
wording, key and interpretation remain unchanged. **C24 is not a passed semantic
boundary**; selecting partial versus missed is an explicit future adoption decision.

Other unresolved choices are indirect Chinese elicitation, generic uncertainty
equivalence, applicability when all facts are already known, clinical adverse-action
severity, and mixed/double-counted weighting. Textual provenance cannot resolve
these clinical or construct questions. Historical mixed grades remain unsplit;
no points or case/category/dimension scores are calculated from the fixtures.

## Frozen material and reproducibility

The [provenance manifest](../data/proposals/scoring_boundary_v02/provenance.json)
records original paths, exact byte sizes and hashes for the [spec and fixtures](../data/proposals/scoring_boundary_v02/review.json),
[authored key](../data/proposals/scoring_boundary_v02/expected.json),
[saved review](../data/proposals/scoring_boundary_v02/review_result.json) and
[comparison](../data/proposals/scoring_boundary_v02/comparison.json).
The copies preserve the original absence of a trailing newline where applicable.

The earlier [failed preparation receipt](../data/audit/scoring_boundary_v02_verified.json)
remains a failure, not a successful verification. The [correction mapping](../data/audit/scoring_boundary_v02_correction.json)
links it to the distinct [completion receipt](../data/audit/scoring_boundary_v02_completion.json).
That receipt records the outcome of the single declared 14-method mechanical
acceptance. Do not rerun its one-shot verifier to read these documents.

All 28 fixtures, the key and review, the 17 exposed disagreements and 28 saved
answers are development evidence and excluded from future independent holdouts.
Existing holdout labels were not inspected. No broader novelty or historical
exclusion proof is claimed. The existing 18-conversation comparison, three missing
positions, future-only 90% coverage policy and beta entry/status bindings remain
unchanged; this proposal does not supply missing scores.

## One next validation proposal

The [existing next proposal](../data/proposals/scoring_boundary_v02/next_validation_plan.json)
is not started. After explicit C24 and changed-boundary choices, it proposes a new
frozen version with 12 newly authored bilingual fixtures, 24 answers and 28
nonnumeric criterion-state checks, followed by one key-blinded review. Disagreements
would be retained, not tuned away by repeated review. It neither reuses exposed
material as an independent holdout nor authorizes paid calls or production adoption.

No provider calls, costs, reservations or releases are added here. The recorded
$39.923258 estimated/reserved and $10.076742 remaining belong to the same $50
allowance; they are historical, not refreshed accounting or spending permission.
