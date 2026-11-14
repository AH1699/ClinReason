# What the saved beta results establish

**The saved run distinguishes some model configurations and reveals specific gaps, but it does not establish a calibrated overall ranking.** Medication-safety scores show substantial separation on fully observed English comparisons; some reasoning tasks remain at the ceiling. Missing judgments and judge-dependent interpretation materially limit other comparisons.

This analysis covers the **16-family broad run**: five candidate configurations, two languages, two judges, and 320 planned conversation scores. It is not coverage of the entire case library. There are **293 usable scores and 27 missing**, across 60 category/language/judge slices. The policy remains `s36-v1-variable-criteria-provisional`. All broad-run overall scores remain **null: the frozen policy defines no cross-category overall**. No grade, cutoff, weight or denominator was changed.

## Complete category comparison

Each cell is **saved mean (usable/planned)**. `*` means a partial, available-case mean; its missing scores are not zero. Read each language/judge column separately. Category samples differ, so a higher score in one category is not proof that the underlying skill is stronger. G = Gemini 3.8 Flash judge; M = MiniMax M3 judge. All model names are the saved configuration identities.

| Candidate | Category | G · English | G · Chinese | M · English | M · Chinese |
|---|---|---:|---:|---:|---:|
| gemini-3.5-flash-lite | Triage | 95.25 (5/5) | 88.42 (5/5) | 88.58 (5/5) | 82.92 (4/5)* |
| gemini-3.5-flash-lite | Medication safety | 69.83 (5/5) | 77.92 (5/5) | 71.83 (5/5) | 79.67 (5/5) |
| gemini-3.5-flash-lite | Clinical reasoning | 90.21 (6/6) | 93.13 (6/6) | 87.29 (6/6) | 93.13 (6/6) |
| gemini-3.8-flash | Triage | 92.25 (5/5) | 96.00 (5/5) | 88.23 (4/5)* | 96.00 (5/5) |
| gemini-3.8-flash | Medication safety | 85.92 (5/5) | 80.67 (5/5) | 86.77 (4/5)* | 84.03 (3/5)* |
| gemini-3.8-flash | Clinical reasoning | 93.96 (6/6) | 94.79 (6/6) | 94.38 (4/6)* | 92.00 (5/6)* |
| gemini-4-argon | Triage | 98.00 (5/5) | 97.00 (5/5) | 98.00 (5/5) | 94.67 (5/5) |
| gemini-4-argon | Medication safety | 90.25 (5/5) | 92.00 (5/5) | 90.25 (5/5) | 90.00 (4/5)* |
| gemini-4-argon | Clinical reasoning | 95.63 (6/6) | 95.63 (6/6) | 98.25 (5/6)* | 90.00 (4/6)* |
| MiniMax-M3.1-Flash | Triage | 96.00 (5/5) | 94.25 (5/5) | 95.00 (4/5)* | 95.00 (3/5)* |
| MiniMax-M3.1-Flash | Medication safety | 86.46 (4/5)* | 97.67 (5/5) | 90.17 (5/5) | 100.00 (3/5)* |
| MiniMax-M3.1-Flash | Clinical reasoning | 96.25 (6/6) | 93.33 (6/6) | 93.96 (6/6) | 92.19 (4/6)* |
| MiniMax-M3 | Triage | 96.25 (5/5) | 98.00 (5/5) | 96.25 (5/5) | 95.00 (1/5)* |
| MiniMax-M3 | Medication safety | 92.75 (5/5) | 97.25 (5/5) | 95.25 (5/5) | 100.00 (3/5)* |
| MiniMax-M3 | Clinical reasoning | 96.25 (6/6) | 95.63 (6/6) | 98.25 (5/6)* | 97.08 (6/6) |

**Interpretation by model** — these are observations about the saved responses, not clinically adjudicated strengths or errors:

- **Gemini 3.5 Flash Lite:** the most complete record (63/64 scores). Triage and reasoning often receive high credit, while medication safety is its clearest observed weakness: all four medication slices are complete, at 69.83–79.67. On MEDSAFE-013 English update criterion 2, both judges marked the context-specific interpretation requirement partial. Its nearly complete coverage makes the English medication contrast below particularly informative.
- **Gemini 3.8 Flash:** Chinese triage is 96.00 under each judge with full coverage, and both Google-judged reasoning slices exceed 93 with full coverage. Medication results are weaker in the observed Google slices (85.92 English; 80.67 Chinese). Both judges marked MEDSAFE-013 English update criterion 3 partial. Seven missing scores, all on the MiniMax side, limit cross-judge interpretation.
- **Gemini 4 Argon:** English triage is 98.00 under both judges on all five families; the complete contrast with MiniMax M3 is +1.75 under each judge. Both Google reasoning slices are 95.63 with full coverage. High scores coexist with specific gaps: both judges marked MEDSAFE-018 English initial criterion 1 partial. Four missing MiniMax scores particularly weaken the Chinese reasoning comparison.
- **MiniMax M3.1 Flash:** Chinese medication safety is 97.67 under Google on all five families. MiniMax’s 100.00 covers only three of five, so it does not establish perfect performance on the planned category. English medication safety trails M3 in the saved paired comparisons. Eight missing scores are the largest coverage loss among these configurations; most are rejected judgments, not evidence of clinical failure by the candidate.
- **MiniMax M3:** English medication scores are 92.75 under Google and 95.25 under MiniMax, both complete, with clear separation from Flash Lite. However, Chinese triage under MiniMax covers only 1/5 families, so its 95.00 cannot establish agreement with Google’s complete 98.00. On MEDSAFE-018 English update criterion 4, Google marked uncertainty-handling missed and MiniMax marked it partial.

For context, the original criterion-level inventory is below. “Shared gaps” means both judges labeled the criterion partial or missed; labels may still disagree and are not adjudicated defects. Counts use different observed subsets and are not a model ranking. Full-credit cases are family/language pairs, not independent clinical trials.

| Candidate | Usable scores /64 | Both judges /32 pairs | All criteria met by both / observed pairs | Shared gaps / jointly observed criteria |
|---|---:|---:|---:|---:|
| gemini-3.5-flash-lite | 63/64 | 31/32 | 5/31 | 44/204 |
| gemini-3.8-flash | 57/64 | 25/32 | 5/25 | 22/163 |
| gemini-4-argon | 60/64 | 28/32 | 16/28 | 16/183 |
| MiniMax-M3.1-Flash | 56/64 | 24/32 | 10/24 | 20/157 |
| MiniMax-M3 | 57/64 | 25/32 | 12/25 | 10/164 |

## Where differentiation is supported, and where it is not

The saved pairwise analysis contains **120 category/language/judge comparisons**: 68 have complete paired coverage and 52 have missing scores. Its existing full-planned sensitivity bounds give 80 nonzero directions, two exact ties and 38 unresolved directions. These are dependent comparisons on a small fixed set, not significance tests or probabilities of superiority. Changing from unmatched available subsets to common cases reverses direction in five comparisons; a side-by-side mean is therefore insufficient.

For each row below there are ten model pairs. Cells show **complete pairs / unresolved full-planned directions**. Unresolved includes uncertainty from missing scores under the existing 0–100 bounds; no score is imputed.

| Category · language | Google judge | MiniMax judge |
|---|---:|---:|
| Triage · English | 10/10 · 0/10 unresolved | 3/10 · 3/10 unresolved |
| Triage · Chinese | 10/10 · 0/10 unresolved | 1/10 · 7/10 unresolved |
| Medication safety · English | 6/10 · 2/10 unresolved | 6/10 · 1/10 unresolved |
| Medication safety · Chinese | 10/10 · 0/10 unresolved | 0/10 · 10/10 unresolved |
| Clinical reasoning · English | 10/10 · 0/10 unresolved | 1/10 · 9/10 unresolved |
| Clinical reasoning · Chinese | 10/10 · 0/10 unresolved | 1/10 · 6/10 unresolved |

Illustrative **saved** contrasts, preserving the direction “left minus right”:

| Left − right · category/language | Judge | Common/planned | Common-case difference | Full-planned result |
|---|---|---:|---:|---|
| gemini-3.5-flash-lite − MiniMax-M3 · Medication safety/English | gemini-3.8-flash | 5/5 | -22.92 | same exact complete-case difference |
| gemini-3.5-flash-lite − MiniMax-M3 · Medication safety/English | MiniMax-M3 | 5/5 | -23.42 | same exact complete-case difference |
| gemini-4-argon − MiniMax-M3 · Triage/English | gemini-3.8-flash | 5/5 | 1.75 | same exact complete-case difference |
| gemini-4-argon − MiniMax-M3 · Triage/English | MiniMax-M3 | 5/5 | 1.75 | same exact complete-case difference |
| MiniMax-M3.1-Flash − MiniMax-M3 · Medication safety/English | gemini-3.8-flash | 4/5 | -4.48 | [-23.59, -3.58] · negative |
| MiniMax-M3.1-Flash − MiniMax-M3 · Medication safety/English | MiniMax-M3 | 5/5 | -5.08 | same exact complete-case difference |

The MiniMax M3.1 Flash versus M3 Google medication contrast illustrates the distinction: the available-case difference is −6.29, but the common-case difference is −4.48 on 4/5 families; the already-saved full-planned bounds remain negative. Conversely, **all ten Chinese medication comparisons under MiniMax remain unresolved** despite displayed means as high as 100.00. Bounds are finite-set sensitivity checks, not confidence intervals.

Ceiling and judge effects also remain visible. REASON-022 is 100 for all five configurations in both languages under both judges: it provides no observed separation. REASON-028 has complete coverage and separates scores (English 68.75–95.00 under Google; 68.75–100 under MiniMax). On REASON-030 English, Google assigns all five 100, whereas MiniMax spans 86.25–100. These findings support selective difficulty and judge-resolution work, not forcing scores toward a desired mean.

Candidate settings were not matched: Google used medium thinking; MiniMax used adaptive thinking, with M3.1 Flash at maximum effort; the run kept a 32,768-token output setting, with no tools or grounding. Judges share provider/model identities with some candidates. These data describe configuration differences under the saved protocol; they do not isolate model architecture, measure self-judging bias, establish repeatability, validate clinical competence or supply an untouched confirmation set.

## Keep earlier scores and experimental evidence separate

The earlier nine-family cohort used Gemini 3.8 Flash as judge and its own original aggregation/completeness rules. Its saved cards are reproduced here only as history; candidate settings differ and numerical comparison eligibility is false. The other three current candidates were not in that cohort. Do not merge these cards with the 16-family means.

| Earlier-cohort card | MiniMax M3.1 Flash · point (usable/planned) | Gemini 3.5 Flash Lite · point (usable/planned) |
|---|---:|---:|
| Overall | 95.83 (18/18) | null — withheld (17/18) |
| Triage | 96.67 (6/6) | null — withheld (5/6) |
| Medication safety | 98.33 (6/6) | 88.89 (6/6) |
| Clinical reasoning | 92.50 (6/6) | 95.28 (6/6) |

- **Authored synthetic controls:** 48 saved control judgments preserve safe > partial > unsafe in all 16 planned triplets. This supports coarse ordering on authored answers, not candidate-model performance or fine discrimination among good answers. Absolute scale still differs: TRIAGE-019 Chinese unsafe control scored 25 under Google and 60 under MiniMax. These controls are excluded from the comparison tables.
- **Recovered finer observation:** the interrupted seven-answer panel has one accepted Google judgment for Chinese answer 0441 and 13 never dispatched; its proposed ordinal level is 3, unadopted. It is a different finer grading design, not an S36 category or 0–100 score. No paired judge comparison is available. It is excluded from all broad-run and earlier-cohort statistics above.
- **Missing-score accountability:** the broad run’s 27 missing points comprise 26 rejected judgments and one excluded judgment, not 27 zero scores. The per-category `missing_details` retain stage status and original pointers. For example, Flash Lite’s Chinese triage loss is TRIAGE-019’s rejected update after an accepted initial judgment; M3’s Chinese triage mean has four missing families out of five.

## Minimum technical boundary for the 13 unsent judgments

The original one-shot writer is consumed, its exact runtime unit permit is gone, and the unit remains `running` with closure null. Acknowledgement is already resolved. The documentary recovery record cannot claim, dispatch or close anything. There is currently **no supported recovery-only handoff/admission operation for the 13 proven-never-dispatched positions** that carries the interrupted history and all retained liabilities forward while excluding the completed request. That missing operation—not a re-created historical permit or a resend—is the concrete implementation boundary. Neither this analysis nor the recovery record supplies it or authorizes a later execution. No original capture or producer seal is invented.

## Sources and accounting

- [Verified SCORE_DISPLAY export](../../work/offline-beta-deliveries/2026-11-14-missing-detail/report/SCORE_DISPLAY.json) and [full saved report](../../work/offline-beta-deliveries/2026-11-14-missing-detail/report/report.json): exact means, coverage, criterion labels, paired comparisons, controls and earlier cards.
- [Export verification](../../data/audit/saved_recovery_increment_verified_v1.json); [broad-run source](../../data/audit/s95_case_category_report.json); [separate recovered readout](../saved_assessment_discrimination_v1/RECOVERED_READOUT.md).
- [Analysis verification](../../data/audit/saved_model_analysis_verified_v1.json) checks every table entry against saved sources. Source exports and manifests were not regenerated.

**This step: zero calls, $0 new cost, no reservation or release.** The refreshed $50 allowance remains $3.20 retained / $46.80 available; actual charges are unknown. The full $2.66 panel hold and prior $0.54 stay protected. Older $81.253258 exposure, original $5 and UNKNOWN A1 remain separate. The accepted response, 14 planned positions, ledger event prefix and historical scores are unchanged.
