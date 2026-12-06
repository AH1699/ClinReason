# Partner beta roadmap amendment

November 6, 2026. **The forward plan now includes a coverage-based provisional reporting framework; its exact threshold and arithmetic are still a decision proposal.** This additive amendment preserves the [original plan](PARTNER_BETA_PLAN_EN.md), original case-expansion roadmap, frozen histories and completed-run results. It changes the planning direction, not executable scoring policy.

## Completed and preserved

The [Gemini primary v2 result](GEMINI_PRIMARY_V2_RESULT_EN.md) is complete: 236 accepted calls, 68/68 scored conversations, no recoveries or missing scores. Its original complete-case headline is 96.65. The [delivery verification](../data/audit/gemini_primary_v2_delivery_verified.json) froze this result before this amendment. No new coverage rule is applied to it.

The pipeline can produce overall and three category scores, but the high scores raise a ceiling/discrimination concern. Calibration across model tiers, independent clinical validity and a real partner comparison remain unestablished. Do not lower scores to fit an expected distribution or alter exposed confirmation data. Existing safety flags, interval semantics, A/B interpretation and judge separation persist.

## Next work in order

1. **Decide one reporting bundle.** Review the [exact eligibility proposal](COVERAGE_ELIGIBILITY_PROPOSAL_V1_EN.md). Recommended: per-category, per-language 90% with ceiling counts; observed means within language; equal language and category weights; original intervals; matched-case comparisons. The owner approved the framework, not these exact details.
2. **Implement only the adopted future contract.** After that decision, version the reporting layer separately and verify its missing-stage, language imbalance, interval, safety and comparison behavior offline. Until adoption, the current complete-case implementation remains authoritative. No live scorer or runtime config changes are part of this amendment.
3. **Integrate a real partner when access arrives.** Keep the existing November 10, 5 p.m. New York access target and November 12, 8:24 p.m. engineering-beta handoff target. The missing external input is the partner endpoint/model/API contract, securely configured credentials and usable pricing/usage/limits. Without these, label compatibility as mock-tested rather than live-tested.
4. **Run a useful bounded comparison only under its own frozen scope and valid authority.** Fix future populations, judge/protocol, thresholds, settings, budgets and finite technical-recovery rules before outputs. Compare common cases; do not fill historic gaps, silently replace failures or turn this planning document into an automatic successor.

Clinical and bilingual review remains later, not waived. The longer-term 500-family authoring direction remains separate; this amendment adds no cases, histories or category/dimension redesign. A polished UI and publication are not prerequisites for this internal beta.

## Budget policy and current balance

The same additional $50 allowance has $28.708905 estimated/reserved exposure and $21.291095 remaining. Historical $23 holds, including the original $5 reservation, stay retained. This offline amendment spends nothing and grants no new paid authority.

The owner's newer practical-accounting instruction supersedes older planning language that would make a billing export or invoice-proven maximum a prerequisite. Use published prices, actual usage, conservative fees/uncertainty allowances and durable pre-send reservations. Keep estimated plus reserved exposure within $50; stop if uncertainty threatens that limit. Estimates are not invoices. Do not release an unresolved hold merely to create headroom or reset the cap for a new unit.

## Decision record

Framework approval: authenticated owner message `Sentinel_9f158aed113c8191be25f4befdd3bab8`, November 6 UTC, exact timestamp unavailable. CC coordination grant: `01a1b203-989b-7821-a990-d52b9f431a29`. The [unchanged quoted explanation and reply](proposals/coverage_eligibility_v1.json) distinguish approval of the framework from approval of an illustrative cutoff. Counts are reproducible through `python3 -m scripts.coverage_proposal_counts_v1`; this reads planned metadata and checks arithmetic, not scores.

[中文路线调整](PARTNER_BETA_ROADMAP_AMENDMENT_V1_ZH.md)
