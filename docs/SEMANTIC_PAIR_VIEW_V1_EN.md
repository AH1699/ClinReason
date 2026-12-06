# Offline beta update: see what two reviewers actually observed

November 10, 2026. No paid calls, credential reads, new reservations or historical score changes.

## What is usable now

The new read-only comparison shows two supplied reviews of the **same answer, case context, rubric and review protocol**. It displays the original annotations, text citations, reviewer identities and unresolved questions. A mismatched answer or protocol is rejected, rather than quietly compared.

This complements the existing overall/category scorecards; it does not replace their scorer. The comparison separately reports:

- Agreement or disagreement on a definite observation.
- Identical, overlapping or disjoint sets of uncertain alternatives. None means the question has been adjudicated.
- Conflicting evidence, incomplete context review, a missing component review, or a wholly missing reviewer.
- Criterion components versus qualifications already present in the original anchor. Qualifications do not earn extra credit.

There are always two planned review positions. Missing evidence is not zero. A genuine observed ordinal zero remains zero. No average, consensus grade, new category score, ranking or clinical-validity claim is produced.

## Try the small example

From the project directory:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.semantic_pair_view_v1 demo --language en
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.semantic_pair_view_v1 demo --language zh-Hans
```

These commands print JSON and do not write files. The English and Chinese examples use the existing exposed MEDSAFE-019 assessment criterion, with **authored answers and authored annotations**, not Google/MiniMax outputs or clinical gold. The provider-shaped position names identify future roles only.

| Authored example | Observable components | Proposed ordinal observations |
| --- | --- | --- |
| Matching annotations | 5 agree | 3 and 3; no combined grade |
| One uncertain observation | 4 agree, 1 unresolved | 3 and possible levels 3–4; no midpoint |
| Second review missing | All 5 comparisons unavailable | 3 and null; still 2 planned reviews |

Three qualifier observations remain separate. The uncertain example deliberately supplies an unresolved interpretation of vague wording; it does **not** establish that the vague wording meets the clinical requirement. The program preserves the uncertainty rather than deciding it by keyword or majority vote.

For supplied saved reviews, `python3 -m scripts.semantic_pair_view_v1 compare --input /absolute/path/pair.json` accepts the common `item`, `planned_reviewers`, and two `slots`. Each accepted slot must include its full original `item` and matching `protocol`; a missing/rejected/unknown slot carries null item/protocol. The demo exposes the exact structure. Only the common answer without its review is shared; both complete original reviewed inputs remain visible in the result. These are validated supplied inputs, not independently authenticated provider records.

Implementation: [pair view](../benchmark/partner_beta/semantic_pair_view_v1.py), [CLI](../scripts/semantic_pair_view_v1.py), [tests](../tests/test_semantic_pair_view_v1.py).

## What was checked

43 focused tests passed in 12.045 seconds: 11 pair-view tests, 5 scoped-supplier tests, 3 read-only preparation tests, and 24 existing category/missing-score mechanics tests. Pair tests cover all five current proposed criteria in both languages, input/protocol/quote tampering, a missing reviewer, incomplete capture, disagreement, uncertain-set relations, true zero, and qualifier separation. Two additional saved-scorecard checks passed. This was not a full repository or sealed broad-suite rerun.

All 32 files bound by the previous integration receipt still match. The original beta entry page, closed-probe ledger and history remain unchanged. The saved measured view still has 18/18 MiniMax conversations and 17/18 Gemini conversations, with 105/108 Gemini criterion positions accepted and 3 missing. Gemini overall and triage remain withheld. Different candidate settings still preclude a ranking claim. No prospective coverage policy was retroactively applied.

Verification: [current receipt](../data/audit/semantic_pair_view_v1_verified.json). Earlier maintained-runner extension: [integration guide](SEMANTIC_UNIT_INTEGRATION_V1_EN.md).

## Prospective preparation, not a launch

The frozen next task is one new English MEDSAFE-019/initial/3 answer from MiniMax M3.1 Flash, then separate Gemini 3.8 Flash and MiniMax M3 feature reviews. The candidate receives no reference rubric; reviewers receive the same new answer, not the other review or historical grade. This is an exposed development case, and candidate/reviewer MiniMax correlation is disclosed. It cannot establish general judge reliability or clinical validation.

The source-specific supplier implementation passed five negative/inert tests. It leaves the old Google supplier unchanged, does not cache a key, and refuses use without an exact admitted pre-send claim. These tests do **not** constitute an installed real supplier or a live account check.

The [read-only preflight](../data/audit/semantic_development_preflight_v1_readout.json) read the same actual ledger and verified its equality with the known closed copy. Its 8,177 saved request representations include 3,483 canonical payload hashes; the new candidate hash matches none of those. Counts are representations, not unique paid calls. A hash nonmatch is **not** a complete finite history proof. Review payloads cannot be finalized until a new answer exists; sentinel template hashes are deliberately not presented as real review request hashes.

The finite producer-to-request mapping for the new candidate and dynamic review family remains unfinished. The production supplier/transport installation also remains absent. No history-clearance flag was asserted, no unit admitted, and no attempt was made to resume the old unknown request. These are remaining internal preparation tasks—not a requirement for a partner API, unrelated private records, billing exports, new keys or repeated routine consent. This continuation stays offline as requested.

## Cost and next work

The fresh saved-data check records **$41.923258 estimated/reserved exposure and $8.076742 remaining** under the existing additional $50 cap. New cost, new reserves and released holds are all $0. The old $0.469206 uncertain child remains inside its retained $2 envelope, not added twice; the original $5 hold is retained.

Using the saved current [Google](https://aistudio.google.com/docs/pricing#gemini-3.8-flash) and [MiniMax](https://platform.minimax.io/docs/pricing/overview) public price evidence with the frozen token scenarios, 30% allowance and $0.10 request reserve, the three-call planning scenario is $0.959582. A possible $2 outer hold would leave $6.076742 headroom; **no such new hold exists**. These are conservative planning estimates, not invoices or hard billing caps. Price evidence expires November 11 at 22:03:21 UTC and must still be applicable at any later admission.

Next: finish the exact finite producer mapping and the actual source-bound installation rehearsal offline; then use this comparison view for any legitimately produced review pair, without changing historical scores or filling old missing slots. No external blocker prevents the offline beta work, and no action is needed from the user now.
