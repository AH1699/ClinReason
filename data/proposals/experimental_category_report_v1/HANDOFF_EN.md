# Offline beta handoff

Use this guide as the entry to a local saved-results demonstration. [中文导览](HANDOFF_ZH.md). No partner API connection or new benchmark run is involved.

## What to show

1. Open [Beta start here](../../../BETA_START_HERE.md), then its English measured report. The saved comparison retains 18 planned conversations: 17 complete for Gemini and 18 for MiniMax. Of 108 criterion-language positions, Gemini has 105 accepted and three unavailable. The Chinese TRIAGE-018 update was timing-rejected, so Gemini overall and triage remain withheld; its full-68 headline is also unavailable. Use only the saved category values, without substituting the four experimental points or recalculating on the remaining 17.
2. Follow a reported difference into [stored criterion reasons and evidence](../../../reports/score_gap_v2_appendix_v1/APPENDIX_EN.md), then [complete accepted answers and context](../../../reports/score_gap_v2_appendix_v1/COMPLETE_ANSWERS.md). The appendix connects **17 differing criterion-language positions to 28 complete accepted stage answers and their visible context**, not all transcripts of the 18 planned conversations. Read the requirement, each stored judge assessment and rationale, then follow its full-answer link. For the first pair, jump to [MiniMax answer-001](../../../reports/score_gap_v2_appendix_v1/COMPLETE_ANSWERS.md#answer-001) and [Gemini answer-002](../../../reports/score_gap_v2_appendix_v1/COMPLETE_ANSWERS.md#answer-002). Each answer includes its saved source, JSON pointer and hash. A short quote or a judge's omission claim is not independent proof of clinical correctness.
3. Only then open [Experimental points and category coverage](README_EN.md). This separate, unadopted trial has two conversations per candidate from one exposed TRIAGE-024 family. The points remain 100.00, 95.00, 76.67 and 71.67. All category and overall scores remain unavailable: a fully scored example is not a fully covered category. Medication safety and clinical reasoning have zero planned examples here, not failed requests.

Candidate generation settings differ, compatibility is design-only and `numeric_comparison_eligible=false`; this is not a fair ranking. Same-provider judge bias is unmeasured. Clinical review is deferred for the beta, not completed; clinical validation and bilingual sign-off remain pending. This is an offline saved-results demo, not a verified live partner benchmark.

Use the mechanical examples to explain the reporting states, not model performance:

- **Scored zero:** a valid numerical result, retained as available.
- **Point:** a complete conversation result under its original protocol.
- **Review:** a criterion, configured error or required observation remains unresolved; the reason is retained and the trial point withheld.
- **Unavailable:** a stage or record is missing. Unknown delivery is separately identified, not inferred to be unsent or converted to review.
- **Legacy interval:** valid scoring bounds remain bounds, without a midpoint or invented point.

## What changed and what was checked

The existing legacy inventory cannot represent the trial's review reasons: accepted stages with no stored score become `absent_stored_score`. The new additive mapping preserves the trial's reason objects in both conversation rows and category coverage, with exact source, protocol, domain and original-plan bindings. It neither changes that legacy schema nor adopts a new scoring policy.

One predeclared acceptance passed **15 methods, with zero failed and zero unrun**, in 0.030269 seconds. Initial and update absence were two variants within one method. Separate six-unit legacy fixtures verified zero eligibility, interval preservation, unknown and absent records, equal-language/equal-topic arithmetic, and fixed common-case denominators. Incompatible protocol, source, domain, plan shrink and invalid reason references were refused. No conversation scoring or semantic review ran.

[Structured mapping](mapping.json) · [Exact checks](verification.json) · [Receipt](../../audit/experimental_category_report_v1_receipt.json).

The coordinator's separate read-only verification confirmed the receipt and counts but stopped on an incorrect relative-path lookup. Its comprehensive artifact verification is incomplete; this is not a failed native test or a detected source mismatch. No repair or retest followed.

Twenty selected files totaling 1,716,963 bytes retained their hashes, including the original trial, prior missing-check evidence, shadow-review evidence, adopted coverage mechanics, measured results and start/status documents. No historical or canonical report was rewritten. This one-shot acceptance is closed; do not rerun it.

## What still prevents live execution

The preserved [beta entry](../../../BETA_START_HERE.md) documents production activation as closed. Its prerequisites remain:

1. Verify the actual provider/model/version, endpoint or proxy, ordinary request/response format, account and secure credential-supplier binding. A new partner is a separate disclosure boundary; Google/MiniMax authority does not identify that partner.
2. Authenticate relevant history and completed or uncertain request exclusions. The current production design requires complete real-project history; a new name or account is not proof that a request is new.
3. Complete reviewed application-owned installation and transport integration with durable bindings, atomic claims and bounded single-attempt capture. A synthetic fixture, saved report or caller flag cannot activate it.
4. Make a fresh conservative financial admission using applicable public prices within the existing $50, retaining unresolved charges and holds. Billing exports are not a prerequisite.

These are the existing documented prerequisites, not a new provider/account verification. They do not block the offline walkthrough. No installation, supplier integration, activation or successor run began here.

There was no blocker for this reporting increment. Clinical and bilingual validation, experimental-rule adoption and general model-discrimination claims remain outside what these four examples establish.

New calls, costs and reservations are **zero**. Historical recorded exposure remains $39.923258 with $10.076742 headroom in the same $50 allowance; this is not refreshed accounting. No hold was released.
