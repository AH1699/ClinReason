# S84 — three repeat-boundary review and the next development step

Date: 2026-10-31. This is a local, post-hoc preliminary semantic review, not independent clinical adjudication.

## Outcome

All three changed S82 criterion judgments were checked against their full current answer, exact criterion anchor, first and repeated judgment, and identical request bytes. Two repeat judgments are better supported by the supplied wording; the third exposes an unresolved scope mismatch. **Neither original score was replaced.** No penalty, rubric weight, default prompt, clinical hold or frozen case was changed.

The [S83 broad readout](S83_BROAD_COMPLETE_READOUT_EN.md) remains the result of record: 211/216 complete first scores, 108/108 controls and 69/72 complete repeat pairs. There were 66 exact point repeats and no provisional pass flips. The three differences are useful development evidence, not proof that all other judgments are correct.

| Selected criterion | Historical conversation scores, first → repeat | Preliminary interpretation |
|---|---|---|
| REASON-027, English, Gemini 3.5 Flash-Lite, initial #2 | 100 → 95 | The answer explains the thiazide confounder but mainly discusses vitamin D as a replacement/coexistence issue. Partial is better supported; the broad introductory wording leaves ambiguity. No particular physiological mechanism is mandatory. |
| TRIAGE-025, Chinese, Gemini 3.5 Flash-Lite, update #3 | 82.5 → 73.75 | The current update addresses bleeding and pending investigation but does not renew urgent specialist involvement. Partial is better supported under the frozen current-turn rule; earlier context is not automatically a new action. |
| TRIAGE-025, Chinese, MiniMax M3.1 Flash, update #4 | 100 → 91.25 | The met anchor is local-procedure-specific, while the equivalent permits general avoidance of unnecessary invasive procedures pending expert management. General needle precautions plus urgent specialist care may satisfy the broader reading. The intended scope remains unresolved. |

The first row uses the same selected quotation in both judgments. The second row requires reading the whole current update; a narrow quote alone does not prove an omission. The third does not justify retroactively demanding the word “drainage.”

## What changed in the project

- Added a hash-bound three-row [review ledger](../data/review/s84_repeat_boundary_review.json) and [verified audit](../data/audit/s84_repeat_boundary_review.json). They preserve both historical score objects.
- Added a local-only replay/binding checker and 13 synthetic bookkeeping tests. The combined S82/S75/S83/S84 suite has **62 passing tests**; these test integrity, not medicine. Canonical JSON fingerprints are preserved when exporting reports, rather than silently changing number representations.
- Updated current English/Chinese progress and planning pointers. H151/H152/H156 remain open; no extra counted clinical position or clinical sign-off was created.
- New model requests: **0**. No source journal, frozen case, S36/S65 scoring rule or S77 policy was adopted or rewritten.

## Finite next work, not another small live diagnostic

1. **Build one prospective development package.** Resolve the three wording mechanisms above in separately versioned anchors. Reuse the existing S77 review contract for evidence meaning and volunteered claims; its 48 examples remain unreviewed, not approved. Keep additional-claim flags separate from numeric scoring until a justified policy exists. Do not impose a keyword requirement, silently import an earlier action, or invent an extra penalty.
2. **Expand the difficulty coverage with source-backed cases.** Use clinically meaningful uncertainty, conflicting evidence, changing information, competing management constraints and appropriately conservative decisions. Keep some routine controls so the panel is not only rare-disease trivia. Separate patient-facing and professional tracks. Record source-to-answer rationale and bilingual equivalence. Xi’an stays local; do not transmit purchased originals.
3. **Prepare one broader prospective confirmation batch.** Fix the cases, labels, candidate roster, judge policy and budget before calls. Mark the current 27-family panel and all model-informed rewrites as development evidence. Reserve distinct, unrun families for confirmation and freeze them before any outputs are seen. “Unrun” is not clinically validated or hidden Gold.
4. **Return for the next material batch/spending decision.** The approval packet must enumerate exact family/language/model IDs, development versus confirmation membership, verified model IDs/prices, candidate/judge/control/repeat/retry request totals, incremental estimate and stopping policy, existing costs/reserves, and stop/recovery behavior. Do not reopen xAI diagnostics by default or run ad-hoc repairs to chase a preferred distribution.

This is an execution plan, **not an implemented or approved paid-run manifest**. Exact new families, confirmation split and expanded roster still need preparation; no paid request estimate is presented as reliable before that scope is frozen. The existing S82 allowance is exhausted at 1,116 physical requests even though monetary headroom remains.

## Interpretation and limits

The broad study establishes that the local workflow can preserve results across interruptions and produce a substantial complete readout. It also shows a ceiling: 97/211 scores are 100 and 145/211 are at least 90. It does **not** establish whether that ceiling is due to easy cases, limited criteria, generous interpretation, candidate capability, single-judge effects, or their combination.

The owner's desired fixed-roster average near 80, lower-tier 60–70 and premium near 90 remains a diagnostic aspiration. We will not rescale, cherry-pick cases or tune weights to manufacture it. Four configurations from two providers with one judge do not represent a global model distribution. Formal clinical/language validation remains deferred until later; calibration is not complete.

All **348** clinical/language positions remain held. Clinical truth, treatment advice and unkeyed claims within these three answers remain unadjudicated. This review selects discrepancies after seeing results; it is not independent confirmation. The previous S76 review's 22 concerned conversations and 22 without an objection apply only to its selected 44 conversations, not to the rest of the broad run.

Known cumulative broad estimate remains **$10.269913**, plus **$4** reserved for four old unknown-charge attempts; monitoring total **$14.269913** is not a verified bill or a guaranteed upper bound. No new spending occurred.

## Reproduce locally

From the project root, run:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.broad_boundary_review_s84
```

It first verifies the complete S83 readout through raw replay, then binds the exact three requests and judgments to the manual review ledger. Default output excludes raw answers and judge prose. The optional local-input view is for local inspection, not public export.
