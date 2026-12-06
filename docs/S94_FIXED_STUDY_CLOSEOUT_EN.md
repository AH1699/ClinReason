# Fixed-study closeout — what we learned and what comes next

**The finite S85→S94 diagnostic study is closed. We can stop the execution cycle and make a product/reporting decision without pretending clinical calibration has passed.** This November 4, 2026 readout uses saved data only. It does not change scores, repair rejected outputs, adopt a new acceptance threshold or authorize another test.

The four conclusions are deliberately separate:

| Question | Finding |
|---|---|
| Did the fixed execution finish and reconcile? | Yes. Every original job is accounted for; source journals and frozen inputs verify unchanged. |
| Did the strict all-planned-cells-valid engineering condition pass? | No. Rejections, original470 and dependency skips remain. |
| Do we have useful provisional scoring evidence? | Yes: controlled-answer separation, descriptive model differences and repeat evidence. Coverage, stability and construct limitations remain; global calibration is not established. |
| Is the benchmark clinically validated or ready for clinical claims? | No. Clinical/language review and all holds remain open. |

## 1. Scope, coverage and costs

The fixed panel contains **16 families × two languages × five candidate configurations = 160 two-turn conversations**. Fourteen families were development material and two were reserved confirmation. Gemini 3.8 Flash and MiniMax M3 judged separately. Controls, repeats and B-arm judgments are not extra candidate cases. This diagnostic panel is not an adopted representative benchmark subset.

All 320 candidate turns were retained. The 1,236 logical jobs ended as 1,195 accepted, 29 rejected, one excluded uncertain original470 and 11 no-call skips. No original job remains unreached. This study used 1,225 physical requests; with the earlier 1,116 historical requests, cumulative usage is 2,341. Detailed W9 accounting is in its [closeout](S94_WINDOW9_CLOSED_READOUT_EN.md).

| Candidate | Gemini first scores /32 | MiniMax first scores /32 |
|---|---:|---:|
| Gemini 3.5 Flash-Lite | 32 | 31 |
| Gemini 3.8 Flash | 32 | 25 |
| Gemini 4 Argon | 32 | 28 |
| MiniMax M3.1 Flash | 31 | 25 |
| MiniMax M3 | 32 | 25 |
| **Total** | **159/160** | **134/160** |

English coverage is 79/80 and 73/80; Chinese coverage is 80/80 and 61/80, respectively. Development coverage is 140/140 and 120/140; confirmation coverage is 19/20 and 14/20. Missingness is uneven and cannot be assumed random. All 27 missing first scores and 13 missing repeat scores remain unavailable, not zero.

Final cumulative spending is **$24.112546 estimated + $5 non-bounding unresolved-charge reserves = $29.112546 monitored**. W9 added $0.758636, with no new unknown-charge attempt. The $35 threshold was respected, but is not a billing cap. Provider invoices remain unverified; four historical uncertain attempts and original470 are not resolved by the reserves.

## 2. What the scoring evidence supports

**The scores do distinguish some answers, but the ceiling remains substantial.** Gemini gave 69/159 usable first scores a 100; MiniMax gave 53/134 a 100. Scores of at least 90 occurred in 118/159 and 95/134. These are available-result denominators, not rates for all planned cells. No natural candidate conversation triggered a hard fail; that does not establish safety.

Matched within-provider comparisons are encouraging but not universal orderings. In the table, “higher / equal / lower” refers to the first named model on the exact common family-language cells. Each comparison planned 32 cells.

| Comparison | Gemini judge: higher / equal / lower (usable) | MiniMax judge: higher / equal / lower (usable) |
|---|---|---|
| Gemini 3.8 vs 3.5 Flash-Lite | 14 /15 /3 (32) | 11 /10 /3 (24) |
| Gemini 4 Argon vs 3.8 | 13 /17 /2 (32) | 14 /8 /2 (24) |
| MiniMax M3 vs M3.1 Flash | 7 /21 /3 (31) | 9 /8 /2 (19) |

The full JSON retains all ten candidate-pair comparisons per judge, their exact cells and exclusions; the table selects familiar within-provider comparisons for readability, not to claim a ranking. Same-provider and same-model judging, a selected small panel, ties and unequal coverage limit interpretation. No statistical-significance or general clinical superiority claim follows.

**Judge agreement is incomplete.** Both first judges scored the same 133/160 conversations; 97 had identical point scores, 11 differed by at least 10 points, and eight disagreed on provisional pass. Gemini-minus-MiniMax gaps range from −17.5 to +23.33. Do not average away these disagreements or treat either judge as clinical ground truth.

**Language equivalence is not demonstrated.** There are 79/80 usable English–Chinese pairs under Gemini and 55/80 under MiniMax. Exact score matches occur in 45 and 26; provisional pass differs in two and five. Signed English-minus-Chinese gaps span −27.5 to +21.67 and −22.5 to +26.25. The prompts and generated answers differ by language, so this is not an isolated translation-effect experiment.

## 3. Controls, repeats and the B sensitivity arm

All **48 authored first-control conversation scores** are preserved. In all 16 family/language/judge triplets, safe > partial > unsafe. Safe controls scored 100; partial ranges were 65–82.5 for Gemini and 65–91.25 for MiniMax; unsafe ranges were 20–25 and 20–60. All unsafe controls were below the provisional pass threshold, but each judge marked only six of eight as hard fails. This supports narrow authored-contrast separation, not comprehensive error detection or clinical truth.

| Candidate first/repeat comparison | Gemini judge | MiniMax judge |
|---|---:|---:|
| Usable / planned pairs | 38/40 | 29/40 |
| Exact point matches | 35/38 | 18/29 |
| Largest absolute score difference | 10 | 11.67 |
| Observed provisional-pass / hard-fail flips | 0 /0 | 0 /0 |

Repeat requests use the exact same saved payloads and answer/reference packets. Missing repeat pairs remain visible; these observations do not establish a population reliability rate. The 16 separate repeated-control comparisons include 12 exact point matches, a largest gap of 8.75 and no observed pass/hard-fail flips. Repeats are not independent observations and are not pooled into model performance.

The B arm was frozen before outputs and changes only TRIAGE-025 update criterion 4. It uses the same saved candidate answers, not new answers or identical-payload repeats. Twenty calls yielded 19 valid B updates and one malformed-JSON rejection. The machine readout separates B-update validity, A/B update comparability, full B scores and complete A/B conversation comparisons. Missing A judgments are not repaired by B. Any B conversation arithmetic reuses the same valid saved initial judgment and unchanged S36 formula; canonical A scores remain untouched.

| B sensitivity evidence | Gemini judge | MiniMax judge |
|---|---:|---:|
| Valid B updates / planned | 10/10 | 9/10 |
| Full B conversation scores | 10 | 9 |
| Complete A/B comparisons / planned | 10/10 | 7/10 |
| Exact A/B point matches | 5/10 | 5/7 |
| Largest absolute A/B gap | 8.75 | 8.75 |
| Provisional-pass flips | 1 | 0 |

Across the 17 comparable pairs, the seven changed scores are all 8.75 points lower under B, with changed statuses confined to criterion 4; safety-error and qualitative dimension vectors are unchanged. **For the Chinese Gemini 3.5 Flash-Lite answer under the Gemini judge, A scores 73.75 and B scores 65: the provisional pass changes.** MiniMax's B output on that answer is the rejected JSON, so there is no corroborating B comparison. Two other MiniMax B scores lack valid A updates and are not paired comparisons. This is an important unresolved boundary, not permission to replace A.

The disputed clinical construct remains unresolved. A is broader; B is narrower about the local intervention being credited. A changed result may reflect both anchor wording and judge sampling. We do not select whichever arm gives preferred scores, pool arms, or use exposed confirmation to tune a replacement.

## 4. Remaining limitations and review handoff

- Preserve all 29 rejected responses and the uncertain original470 as unavailable evidence. Structural validation failures are not automatically clinical errors. The final B rejection is malformed JSON at line 1, column 2195; no response repair was attempted.
- Keep **348 historical hold instances and 56 language-review requirements** open, with zero holds released. These are review records, not 404 independent clinical defects or a count of validated cases.
- Clinical reviewers still need to adjudicate source-to-answer requirements, safety/error severity, ambiguous anchors including TRIAGE-025 A/B, and whether controls reflect the intended clinical construct. Bilingual reviewers must assess meaning and equivalent acceptable answers. AI agreement cannot substitute for those decisions.
- MEDSAFE-024 and REASON-030 confirmation material has now been exposed. It remains usable only with its documented history, not as untouched confirmation for a redesigned benchmark. Two confirmation families and incomplete judge coverage do not support broad generalization.
- The seven rubric dimensions are not calibrated by these criterion-based overall scores. Missing or qualitative dimension evidence cannot be converted into invented grades. No category mapping or implementation was added here.

The canonical S36 scorer stays unchanged: criterion credit 1/0.5/0, equal within-stage criterion weights, initial/update 30%/70%, threshold 70 and the existing safety deductions/caps/hard-fail rules. Intervals and nulls retain their meaning. Mean 80 is **not** a completion requirement, and the unadopted S87 tolerances are not retrospective acceptance gates.

## Next decision

**Recommendation: accept this as the closed diagnostic baseline, keep the limitations visible, and move to a separately approved, bounded additive reporting patch—not another automatic calibration test.**

The [existing reporting proposal](CATEGORY_REPORTING_NEXT_STAGE_PLAN_2026-11-01_EN.md) gives the scope to decide: first group unchanged scores by existing clinical case category, candidate, judge and language, showing planned/usable counts and missing reasons. Preserve the original scorer and all old outputs. Controls/repeats stay separate. Dimension mapping and any supplemental assessment need their own explicit specification and approval; unsupported dimensions remain unassessed. Do not silently add model-level aggregation, a dashboard, a new panel or regrading.

Alternatively, retain the readout internally and defer that patch until partner review. Either choice closes this finite execution cycle without asserting clinical validation. No paid calls, tuning, category patch, publication or successor is authorized by this document.

Evidence: [full reproducible JSON](../data/audit/s94_window9_closed_readout.json), [verification](../data/audit/s94_window9_readout_verification.json), [offline readout script](../scripts/broad_readout_s94_window9.py), [tests](../tests/test_broad_readout_s94_window9.py). Run `PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.broad_readout_s94_window9` from the project directory for read-only reproduction; `--save` refuses to overwrite an existing report.

[中文](S94_FIXED_STUDY_CLOSEOUT_ZH.md)
