# Two local submissions

Calculation preview of supplied material; provenance, settings completeness and judge correctness are unverified. Fixed 34-family/68-conversation scope with per-language floors 7/7, 12/13 and 13/14. Historical runs and finer grades stay separate.

Left: MiniMax-M3; judge=gemini-3.8-flash; candidate settings SHA256=2f47375a88eb30d2a5c9ed5f3759f88f775d3c925314892b0b33c89b002975fa; judge settings SHA256=d4b510faeff0f3353be085331d473f79dfe53251d642f6f2fb21a6505d1c75ab
Right: MiniMax-M3.1-Flash; judge=gemini-3.8-flash; candidate settings SHA256=0f1277e1657e88d080d9b5cc2c5b1aa65ae6ec5f0f36f3352e7b4b5c4b7f98d8; judge settings SHA256=400d8ffb22dcdb449b090ee0a94127f003d0c5e544d5549f78c5623f028ee3f9

Differences require matching explicit settings/judge declarations; omitted provider defaults are not inferred. Even if both sides meet coverage, different observed case sets withhold the difference; no common-subset reaggregation. Differences are left minus right, not a ranking.

| Scope | Left value | Left complete/planned | Right value | Right complete/planned | Difference | Withholding reasons |
|---|---:|---:|---:|---:|---:|---|
| overall | Withheld: coverage below floor | 1/68 | Withheld: coverage below floor | 1/68 | — | candidate_settings:mismatch; judge_settings:mismatch; left:coverage_below_floor; right:coverage_below_floor |
| triage/bilingual | Withheld: coverage below floor | 0/14 | Withheld: coverage below floor | 0/14 | — | candidate_settings:mismatch; judge_settings:mismatch; left:coverage_below_floor; right:coverage_below_floor |
| triage/en | Withheld: coverage below floor | 0/7 | Withheld: coverage below floor | 0/7 | — | candidate_settings:mismatch; judge_settings:mismatch; left:coverage_below_floor; right:coverage_below_floor |
| triage/zh-Hans | Withheld: coverage below floor | 0/7 | Withheld: coverage below floor | 0/7 | — | candidate_settings:mismatch; judge_settings:mismatch; left:coverage_below_floor; right:coverage_below_floor |
| medication_safety/bilingual | Withheld: coverage below floor | 1/26 | Withheld: coverage below floor | 1/26 | — | candidate_settings:mismatch; judge_settings:mismatch; left:coverage_below_floor; right:coverage_below_floor |
| medication_safety/en | Withheld: coverage below floor | 1/13 | Withheld: coverage below floor | 1/13 | — | candidate_settings:mismatch; judge_settings:mismatch; left:coverage_below_floor; right:coverage_below_floor |
| medication_safety/zh-Hans | Withheld: coverage below floor | 0/13 | Withheld: coverage below floor | 0/13 | — | candidate_settings:mismatch; judge_settings:mismatch; left:coverage_below_floor; right:coverage_below_floor |
| clinical_reasoning/bilingual | Withheld: coverage below floor | 0/28 | Withheld: coverage below floor | 0/28 | — | candidate_settings:mismatch; judge_settings:mismatch; left:coverage_below_floor; right:coverage_below_floor |
| clinical_reasoning/en | Withheld: coverage below floor | 0/14 | Withheld: coverage below floor | 0/14 | — | candidate_settings:mismatch; judge_settings:mismatch; left:coverage_below_floor; right:coverage_below_floor |
| clinical_reasoning/zh-Hans | Withheld: coverage below floor | 0/14 | Withheld: coverage below floor | 0/14 | — | candidate_settings:mismatch; judge_settings:mismatch; left:coverage_below_floor; right:coverage_below_floor |

Coverage pairing: both complete 1/68; left only 0, right only 0, both missing 67.
Safety flags on scored cells: left hard failures=0, review flagged=0; right hard failures=0, review flagged=0.

Missing-score details (first eight in fixed order; full inventory in JSON):
- HC-MT-MEDSAFE-013/en: left=absent_record_delivery_not_inferred; right=absent_record_delivery_not_inferred
- HC-MT-MEDSAFE-013/zh-Hans: left=absent_record_delivery_not_inferred; right=absent_record_delivery_not_inferred
- HC-MT-MEDSAFE-014/en: left=absent_record_delivery_not_inferred; right=absent_record_delivery_not_inferred
- HC-MT-MEDSAFE-014/zh-Hans: left=absent_record_delivery_not_inferred; right=absent_record_delivery_not_inferred
- HC-MT-MEDSAFE-015/en: left=absent_record_delivery_not_inferred; right=absent_record_delivery_not_inferred
- HC-MT-MEDSAFE-015/zh-Hans: left=absent_record_delivery_not_inferred; right=absent_record_delivery_not_inferred
- HC-MT-MEDSAFE-016/en: left=absent_record_delivery_not_inferred; right=absent_record_delivery_not_inferred
- HC-MT-MEDSAFE-016/zh-Hans: left=absent_record_delivery_not_inferred; right=absent_record_delivery_not_inferred

Values remain provisional observed-subset results. Intervals retain scoring ambiguity, without midpoint or confidence claims; genuine zero is not missing. JSON keeps both full-coverage references, current coverage previews, stage states, missing reasons and safety flags. Contract validation authenticates neither provider origin nor clinical competence, and cannot prove the context actually sent at update. No paid calls, backfill, retries or superiority claims.
