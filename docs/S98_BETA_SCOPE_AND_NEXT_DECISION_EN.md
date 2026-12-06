# S98 — 34-family scope adopted; one reporting-contract decision next

**The owner has adopted the exact S96 34-family manifest as the next internal beta's design scope.** This adopts the cases, not the other proposed rules. S94–S97A history remains unchanged; S96 still correctly records what was a proposal at that time.

[Exact scope decision](../data/audit/s98_beta_scope_decision_v1.json) · [Current readiness](../data/audit/s98_beta_readiness_v1.json) · [Next bundled proposal](../data/audit/s98_next_contract_proposal_v1.json) · [Verification](../data/audit/s98_scope_verification_v1.json) · [中文](S98_BETA_SCOPE_AND_NEXT_DECISION_ZH.md).

## What is now decided

The adopted set is the precise manifest whose SHA-256 starts **087249a783ee**, not any future contents of a similarly named file. The decision artifact records every full family ID, EN/ZH case hash, case/anchor/provenance file hash, exact family-anchor hash and original manifest pointer.

| Adopted design scope | Families | English/Chinese variants |
|---|---:|---:|
| Triage | 7 | 14 |
| Medication safety | 13 | 26 |
| Clinical reasoning | 14 | 28 |
| Total | **34** | **68** |

Both initial and update stages are retained. Batch O uses the original catalog versions, not S52 revisions; Q uses canonical S85 A, not B. All 108 exclusions remain unchanged. The 17 standalone drafts do not become registered or admitted merely because their future design inclusion is adopted. Professional cases and private Xi'an records remain outside this scope.

The authority record preserves the relayed direct reply “yes ok with the broader set,” its source chat and both message IDs. Its scope-only meaning follows the question it answered. The reply timestamp was not supplied and is not invented; the recording timestamp is separate.

## What can already be used

The [English model list](S97_TESTED_MODELS_EN.md) and [Chinese list](S97_TESTED_MODELS_ZH.md) remain usable internal descriptive evidence: historical **16-family scope, 293 usable /320 planned first scores**, category/language/judge identities and missing reasons. They are not relabelled as a completed 34-family beta.

S97A completed the bounded old-history checks. Its 241 positions with historical engineering bindings resolved and 153 with additional unproven execution-provenance bindings remain diagnostic counts. They are **not** 241 approved reusable beta scores or a request count. The reference grid still has 16 positions with only known-incompatible evidence and 270 without a usable first score in the named histories. No new audit, grading or gap filling took place here.

**The 34-family overall remains unavailable.** The former “scope not adopted” reason is resolved. Remaining reasons are: aggregation/missingness rules are not approved or implemented; request/settings and evidence-reuse rules are not approved; and evidence has not been admitted under that future contract, with missingness and version/provenance limits intact. Clinical review stays deferred, not a newly invented obstacle to internal descriptive reporting.

## Recommended single bundled next decision

Approve **one internal-beta reporting contract and one finite offline implementation**, covering the following interdependent choices together. They are recommendations now, not adopted settings or executable authority.

| Choice in the bundle | Concrete recommendation |
|---|---|
| Per-conversation scoring | Preserve S36 exactly, including initial/update 30/70, original intervals, safety deductions/caps, hard-fail and provisional pass. No regrading. |
| Model-level aggregation | Equal weight for the three clinical case categories; equal fixed families within category; EN/ZH half each within family. Keep the two judges separate. No ranking, model pass line, tier label or target mean. |
| Missingness and uncertainty | Display descriptive category evidence immediately with planned/usable counts. Full headline point only with all 68 compatible point results for that model/judge. A full interval needs all planned original point/interval results and no missing cell. Otherwise full headline stays unavailable. Never substitute zero, fabricated bounds, midpoint or a shrinking denominator. |
| Comparison conditions | Use the S94/S85 request-construction and generation-settings baseline: 32,768 output ceiling, Gemini medium thinking, MiniMax adaptive and M3.1 Flash maximum effort, stage-visible text, no tools/grounding, canonical A. Keep the five historical candidate names and two judge names as a reporting reference roster, not verified current endpoints. |
| Evidence reuse | Only exact eligible case/anchor/scorer/source/history/judge/settings/first-result bindings. Preserve run identity. S94 first records have priority; never replace an S94 rejection, missing result or unknown470 with an older score. Outside S94's historical panel only, compatible S83 evidence may be considered. S63's different ceiling/evidence contract stays a separate historical series. |
| Provenance and identity | Prior Git existence is not execution binding. Such unbound records remain useful historical descriptions, not full-beta headline inputs. Mark unavailable immutable model snapshots honestly; do not call historical aliases the latest model version. |
| Finite implementation | One local aggregation/report export with fixtures and a single compatibility classification of the already-audited saved histories against the approved rules, then bilingual verification/handoff. No new histories, model calls, scoring changes or automatic successor. |

The detailed proposal binds the existing S96 arithmetic specification and historical request-construction references. It does not silently inherit S85's paid schedule, dispatch rules or historical prohibition on prior-answer reuse; reuse is a separate proposed rule above. No actual model-level arithmetic is implemented in S98.

## Trade-offs and what approval would mean

Equal-category weighting stops the larger reasoning category from dominating solely through its case count, but it is a design choice, not a finding about clinical importance. Strict reuse avoids silently merging different experiments, at the cost of leaving some useful old results out of the full headline. Complete-input headline withholding may keep the overall unavailable, but **does not block category display or oblige paid testing until complete**.

The alternative is to keep category-only historical reporting and show the adopted scope without implementing an overall layer yet. That is simpler but postpones the overall-score goal. I recommend the bundled contract because it settles the measurement definition once and permits a useful, bounded implementation without another paid diagnostic.

If approved, normal coding, fixture tests, preservation checks and documentation would be part of that one implementation—not separate owner gates. A subsequent paid evaluation, new endpoint/model choice, changed case/anchor, release or clinical-validity claim would still require its own applicable decision. No paid plan or budget is proposed here.

## Verification and stopping condition

    PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.beta_scope_s98 --check
    PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_beta_scope_s98 tests.test_coverage_history_s97a tests.test_coverage_results_s97 tests.test_case_category_report_s95 tests.test_beta_proposal_s96 -q

The recorder checks exact manifest membership, all variant/anchor/source bindings, exclusions, owner-scope boundaries, deterministic output and preservation. Explicit --save refuses to overwrite existing artifacts. The receipt separates passed, failed and unrun checks; the full repository suite and future arithmetic implementation are not implied.

All historical scores, S36 flags, canonical A/separate B, controls/repeats, unknown470, failures, missingness, clinical/bilingual holds and exposed-confirmation restrictions persist. The historical monitoring record remains $29.112546 including $5 non-bounding reserves; it is not new spending authority. No provider/credential access, new experiment, overall calculation, ranking, publication or visualization occurred.

**Stop now at the bundled reporting-contract decision.** Scope recording and ordinary consistency/readiness work are complete. Nothing in this document adopts the next contract or authorizes its implementation.
