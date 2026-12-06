# Category reporting — minimal next-stage patch proposal

**Planning only; not adopted or implemented.** This follows the [owner direction](OWNER_DIRECTION_2026-11-01_EN.md). No new grader, mapping, experiment, tests or paid calls are authorized by this document.

## 1. Finish the current finite study first

The target is a closed, auditable **S36 diagnostic study under the existing S85/S94 rules**, not a mean of 80 and not seven-dimensional or clinical validation.

The verified window-2 baseline had **402 conditionally eligible original jobs plus four blocked repeats**. The frozen remaining sequence is:

| Window(s) | Original fixed scope | Authority now |
|---|---|---|
| 3 | 60: 18 candidate stages, 40 first judgments, 2 first controls | Approved, independently running |
| 4–5 | 120: remaining candidate stages, first judgments and first controls | Not approved |
| 6–8 | 180: remaining first judgments, candidate repeats and repeated controls | Not approved |
| 9 | 42: 22 candidate-repeat judgments, 20 anchor-B judgments | Not approved |

These are post-window-2 planned counts, not live remaining counts or guaranteed successful calls. Dependency skips are not refilled. Each later window needs fresh authority and valid evidence under existing rules; price expiry, money/time stops or interruption cannot be silently bypassed.

One finite closeout path:

1. Preserve window 3. If further windows are approved, traverse only the remaining eligible original sequence in order; otherwise stop with an explicit accounted-for incomplete study. An early stop returns to the owner, not an automatic recovery or new panel.
2. After final execution stops, verify all closed journals, inherited results, request counts, known estimated costs and non-bounding unresolved-charge reserves. Account for **every original scheduled row** as accepted, rejected, excluded, dependency-blocked or unreached. Original 470 and the 17 historical rejections remain unchanged.
3. Produce one consolidated readout: first-score coverage; paired judge/EN–ZH differences; observed model discrimination with per-judge denominators; planned repeat consistency; first/repeated control behavior; anchor-A/B sensitivity; confirmation exposure and limitations. Analyze only available evidence, preserving unclear intervals and missingness. Same-provider judging and ceiling effects remain explicit; no new significance claim or fitted model order.
4. Assign execution integrity, coverage and each analytical conclusion separately. Existing S85 strict all-cells-valid engineering pass cannot be recovered after historical failures. Even all-valid remaining work gives at most **160/142 complete first scores and 40/36 repeat pairs** (Gemini/MiniMax). A finite diagnostic study can be closed with relevant conclusions **inconclusive**.
5. Present that closeout and residual issues to the owner. Only then decide whether to implement the bounded reporting patch. No automatic successor study or retest loop.

No additional numeric completion tolerances are adopted here. Any new operational tolerance is a proposal requiring owner decision, not a retrospective S94 pass criterion. Preserve control/anchor ambiguity, nonrandom missingness, limited confirmation and clinical/bilingual holds; do not claim global calibration complete.

## 2. Preserve the canonical result

Reuse [S36](../benchmark/scoring_s36.py) and its existing arithmetic unchanged: criterion credit 1/0.5/0; equal criterion weights within a stage; initial/update 30%/70%; threshold 70; existing critical-error deductions/caps/hard fail; unclear intervals. Keep each judge separate.

The patch is an **additional reporting layer**. Do not replace old per-case scores, invent a new seven-dimension weighted total, alter reference-model weights or write into frozen journals. Existing seven-dimension [Alpha definitions](../config/rubric.json) are vocabulary to assess, not an automatically inherited multi-turn scoring contract.

## 3. Three distinct outputs

| Output | Reuse | Boundary |
|---|---|---|
| Clinical **case-category report** | Existing `family.category` tags: triage, medication safety, clinical reasoning; original complete conversation scores | Groups existing scores, does not grade answers again |
| Rubric-**dimension diagnostic profile** | Defensible case/stage/criterion judgments, evidence and anchors | Versioned mapping required; not seven independent grades and need not sum to overall |
| Supplemental dimension assessment | Compatible saved answers and provenance | Separate future proposal, reliability checks and paid approval; no grading now |

**Proposed category aggregation, to approve before implementation:** report each candidate, judge, category and language separately; equal family weight within each slice. Publish the sum of original usable point scores and its usable-family denominator, alongside the fixed planned denominator and each missing reason. Controls and repeats are not extra candidate observations. For an optional bilingual category summary, first average EN/ZH within families having both usable scores, then average those paired families equally; show omitted/unpaired families and planned coverage. Do not silently rebalance across missing languages or present an available-case mean as the full benchmark. No cross-category headline replacement. Comparisons use an explicitly listed common family/language set; no unsupported ranking or arbitrary minimum sample threshold.

**Proposed dimension mapping:** each entry would bind mapping version, family/case and answer hashes, language, stage, criterion identity, original judgment/evidence pointer, intended construct, applicability and rationale. Distinguish not applicable, applicable-but-unassessed, invalid/missing evidence and valid measured evidence. A multi-construct criterion stays marked mixed: do not split its 0.5 credit into invented sub-scores or double-count it in a composite. If a clean numeric summary is not defensible, show evidence/status counts or no score. No automatic met→4 conversion, seven invented numbers, perfect safety from no configured error, or communication quality from an absent assessment. Qualitative safety/revision observations stay qualitative.

**Supplemental assessment:** communication, uncertainty or other uncovered constructs may require fresh judgments of saved answers. Reuse exact compatible answer/transcript/case bindings; preserve stage visibility and known exposure. Before any grading, separately approve constructs, applicability, schema, finite sample, expected cost/disclosure, reliability checks and stop conditions. Current repeats/controls validate only the unchanged scorer—not newly added dimensions. Keep supplemental scores in a separate versioned series; never call exposed answers untouched confirmation. No candidate regeneration unless changed inputs actually require it and a separate decision authorizes it.

## 4. Bounded future acceptance and decision gates

After study closeout, the owner may approve one small reporting patch, not a new framework. Its proposed acceptance checklist is finite:

- Old per-case, per-judge and canonical overall outputs remain identical on the existing frozen fixtures, including intervals, missingness, pass flags and safety gates.
- Each category/mapping result is reproducible from versioned aggregation/mapping rules and linked source evidence, with explicit numerators, denominators, applicability and exclusions.
- Unsupported or mixed coverage stays visible; absent evidence never produces credit. Profiles need not sum to overall.
- Any separately approved supplementary grades are visibly distinct from the original calibrated series and have their own reliability evidence.
- Deliver the additive report/export and documentation; keep original artifacts untouched. Do not add a framework, dashboard, new cohort or automatic regrading loop.

**Gates:** (1) current study finite closeout and owner disposition; (2) explicit approval of the reporting aggregation/mapping specification and implementation scope; (3) separate approval for any supplemental assessment and cost. None of gates 2–3 is satisfied by this plan. Clinical review remains a later, separate requirement.

## 5. Future beta requirements — documentation only

**Case bank is not the same as an evaluation run.** A larger database can support a fixed, versioned representative subset instead of requiring every stored family in every test. Before a future comparable run, propose and obtain approval for its exact subset, size, category/language coverage, selection method, exposure handling and aggregation weights. Use the same versioned subset and conditions for compared models; do not select or replace cases after looking at their scores. The current 16-family diagnostic establishes neither the final sample size nor representativeness. No final subset or new evaluation panel is adopted here.

**Provisional-beta results list:** one identifiable tested model/version per entry, showing the canonical overall result and clinical case-category reports, with judge identity, run date, planned/usable counts, missing reasons, coverage and uncertainty, safety flags, scoring version and subset version. Preserve the current per-conversation scorer; any model-level overall aggregation must be explicitly specified and approved before implementation/comparison, not silently replaced by the mean of new dimension grades or category means. Keep judge-specific evidence and disagreement visible. If evidence cannot support a requested overall/category result, show unavailable or clearly bounded partial coverage, never a fabricated score or zero for missing data. Clinical case categories remain distinct from seven rubric dimensions; unsupported dimensions stay absent/unassessed. Demo labels must say provisional and clinically unvalidated, without implying a general clinical ranking.

**Priority and review gate:** whole finite-study closeout → owner review and explicit next-stage decision → approved additive reporting work → reliability/release checks → visualization last. The intended final presentation is a clear tested-model list and readable category/coverage comparisons, but no chart, dashboard or UI is implemented or selected by this addendum. Request the owner's attention before starting the category patch; the end of window 3 alone does not open that gate.

This is a bounded future-beta direction, not an expansion, new experiment, publication permission or clinical-validation claim. No new model calls, tests, paid allowance or implementation follows from it. Frozen exposed confirmation cannot be tuned or repurposed as untouched confirmation for a new design; windows 4–9 remain separately approval-gated. The existing writer and completion monitor are unaffected.
