# Experimental missing score handling

The existing experimental scoring path passed all 14 focused mechanical checks. Unresolved criteria, configured errors, and required safety or revision observations withhold the conversation point before numerical projection. Missing stage reviews remain visibly missing. No scoring rule or historical result changed.

These are tests of software behavior using in-memory copies of saved reviews, not new clinical judgments or measured model results. The [predeclared plan](plan.json), [case evidence](evidence.json), and [acceptance receipt](../../audit/complete_conversation_missing_v1_receipt.json) retain the exact scope and outputs.

## What the test established

| Input condition | Existing behavior verified |
| --- | --- |
| All required inputs resolved | The four original experimental outputs remain exactly equal, including points 100.00, 95.00, 76.67 and 71.67. |
| Criterion marked review | Point withheld; criterion number and stage retained. |
| Configured error marked review | Point withheld before error projection; uncertainty cannot become an empty error list. |
| Safety or revision observation marked review | Point withheld; the affected dimension and stage retained. |
| Initial or update review absent | Point withheld with `unavailable_or_unrun_stage`; three unavailable criterion positions remain in the inventory. |
| Invalid source state or missing required field | Validator rejects the input before outcome calculation; no fabricated result is emitted. |

The seven invalid-source cases were an unavailable criterion status, unknown and uncertain error decisions, an empty explicit error list, missing safety, missing revision, and an unknown observation decision. The current source schema uses `review` for unresolved interpretation. It does not accept arbitrary uncertainty labels. The check respected that boundary instead of calling the outcome function with unvalidated data.

Every valid fixture frame retained four conversations, eight intended stages and 24 criterion positions. Semantic review had eight returned stages; the two missing-stage fixtures had seven. Neither condition shrank the denominator or borrowed a historical score. The existing table renderer displayed `WITHHELD`; structured `withholding_reasons` preserved the exact cause. No second scoring gate or review queue was needed.

## Existing coverage and the narrow gap

The following are previously accepted tests, inspected statically rather than rerun:

- [Coverage policy tests](../../../tests/test_coverage_policy_v1.py): lines 91–111 distinguish absent records, unknown/rejected/unrun stages and absent stored scores; lines 113–133 preserve denominators; lines 163–178 retain valid intervals and safety flags. The accepted [receipt](../../audit/coverage_policy_v1_verified.json) records 19 passing tests.
- [Gemini controller tests](../../../tests/test_partner_beta_gemini_v2_controller.py): lines 106–146 cover unknown delivery, interruption and uncertain usage; lines 198–214 preserve intervals and configured safety caps. The [receipt](../../audit/partner_gemini_v2_controller_verified.json) records 32 controller and eight CLI tests, plus separately identified component suites.
- [Shared operator tests](../../../tests/test_shared_operator_v1.py): lines 46–74 exercise the 68-conversation frame and interval-plus-unknown lifecycle; lines 167–198 preserve category minima, common-case denominators, missingness and rendering. The [accepted correction receipt](../../audit/shared_operator_v1_correction_verified.json) records 20 passing tests. Current test bytes match the accepted snapshot.

The three current test-file hashes match their accepted receipts. Those tests do not directly exercise the newer trial's explicit `review` contract. That integration gap is what this check covers through unchanged [verify_review, outcome and table_line](../../../scripts/complete_conversation_trial_v1.py), using the existing S36 calculator. Older protocols' valid uncertainty intervals remain valid; this trial's conservative withholding rule was not imposed globally.

The five genuine review rows in the [earlier shadow slice](../shadow_criterion_slice_v1/comparison.json) already retain status, rationale, observations and qualifications with null numerical fields. They were not copied into complete-conversation judgments or replaced with these fixtures.

## Execution and preservation

One focused pass completed 14 cases in 0.094033 seconds: 61 review validations, 28 outcome invocations and 22 pure S36 calculations. Withheld rows triggered neither numerical projection nor arithmetic. Nineteen selected files totaling 1,024,489 bytes were hash-checked and preserved. No old suite, full-panel traversal, lifecycle replay, provider request, ledger operation or semantic re-review ran.

The new [check script](../../../scripts/verify_complete_conversation_missing_v1.py) has an exclusive execution marker; this acceptance unit is closed and must not be rerun. All original trial sources and readouts remain unchanged.

## Next beta work

No technical blocker occurred in this check. The next recommended increment is an explicit experimental report mapping that carries withheld reasons into category coverage without confusing semantic review, unavailable delivery and a valid legacy interval. The current four conversations cover one exposed family and cannot establish category or model rankings. No category aggregation, new interpretation or successor run started here.

New spending and reservations: $0. The historical SAME50 record remains $39.923258 estimated/reserved exposure and $10.076742 headroom; this was not a fresh billing reconciliation. Existing reservations were not released.
