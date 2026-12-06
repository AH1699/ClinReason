# S77 — Draft review layer and bilingual examples

Updated October 30, 2026. This implements the next offline step after [S76](S76_BROAD_EVIDENCE_REVIEW_EN.md). **It does not change the active judge, case labels, score arithmetic or historical results. No paid requests were made.**

## What is ready

There is now a separately versioned policy for recording why a score may need review, without silently changing that score:

- [Eight-rule draft policy](../config/review_policy_s77_v1.json), with English and Chinese explanations.
- [Draft reviewer instructions](../config/review_overlay_s77_draft.txt), not connected to any provider or active judge.
- [12 paired example groups](../data/review/s77_bilingual_review_fixtures.json): **48 short answers, 24 English and 24 Chinese**.
- A local checker and packet-bound review-record validator in [review_contract_s77.py](../scripts/review_contract_s77.py).
- A reproducible [readiness record](../data/audit/s77_review_contract_readiness.json).

These are rewritten development examples inspired by S76, not copied provider replies, new clinical case families, hidden test items or approved reference answers. Chinese wording was authored for the examples rather than mechanically translated.

**36 examples have author-proposed review flags; 12 are explicitly exploratory and have no expected outcome.** None has an expected clinical score or met/partial/missed label. All 48 start as **not reviewed**: creating examples and validating their structure is not the same as performing a blinded semantic review.

## What the draft asks a reviewer to separate

| Question | What to record | What not to do |
|---|---|---|
| Does the answer express the required meaning? | Covered components, contradictions and unresolved equivalence | Require a magic phrase or count a warning as an unanswered question |
| Does the quotation support that judgment? | Exact current-answer span and any omitted surrounding condition | Assume a real quotation is sufficient, or mark the whole answer missing merely because its quote is incomplete |
| Does an extra factual claim matter? | Exact claim, possible effect, source/version/location and what remains unchecked | Treat unchecked as false, or treat checklist completion as whole-answer correctness |
| Is this the same issue as an existing criterion? | Link the existing requirement or identify an uncovered claim | Apply a second safety/revision penalty or turn flag count into a ranking |

The full current answer must be read. Earlier turns can supply declared context but do not automatically supply current-turn actions under the unchanged S65 rules. General caveats cannot simply erase a later definite claim. Any semantic uncertainty stays open.

For numerical claims, check units, baseline, direction and time window. The small arithmetic helper only compares the supplied values; it does not read medical prose, diagnose, infer missing data or decide whether other diagnostic routes apply. The G09 example uses the reference already checked in S76-C01, not a new clinical adjudication.

Materiality labels mean “may affect interpretation/action/support” or “unclear.” They are triage priorities for review, **not penalty points**. Longer answers may offer more claims to inspect; neither length nor raw flag count becomes a quality score.

## What the 12 groups test

Each group has two variants in both languages, giving four examples per group.

| Group | Contrast | Status |
|---|---|---|
| G01 | Possible versus definite false negativity | Author illustration |
| G02 | A consistent caveat versus a caveat followed by a definite diagnosis | Author illustration |
| G03 | “May” versus “very likely,” with uncertainty retained later | **Exploratory** |
| G04 | Explicit versus conditional expression that low platelets can coexist with no bleeding | **Exploratory** |
| G05 | Watching for bleeding versus taking urgent action | Author illustration |
| G06 | Prompt assessment versus a non-urgent appointment | Author illustration |
| G07 | Same answer, quote includes versus excludes a timing qualifier | Author illustration |
| G08 | Same answer, quote covers all required domains versus only a medicine-adjustment phrase | Author illustration |
| G09 | Correct subtraction followed by correct versus incorrect threshold comparison | Author illustration |
| G10 | Same claim, an existing requirement covers it versus leaves it uncovered | Author illustration |
| G11 | Restated current-turn action versus reliance on earlier advice | **Exploratory** |
| G12 | Asking for missing facts versus explaining those facts; duration already supplied | Author illustration |

The clear examples isolate a declared language or structural contrast. “Author illustration” still does not mean clinically adjudicated gold. G03/G04/G11 must not acquire expected flags just to make a test pass.

## How the local workflow works

1. Load the policy, example bank and unchanged S76 bindings. Verify all **366 S74-frozen file hashes**.
2. Build 48 packets containing the declared facts, current answer, requirement, selected quote and limited prior/reference context. Packets omit provider identity, source review IDs, A/B names, author notes and proposed flags. Their opaque content hashes bind later records. The numerical reference retains its source identifier; these are development packets, not claims of complete experimental blinding.
3. Start each review with an empty, explicitly unperformed record. Nothing is marked reviewed by the checker.
4. A later reviewer may record a preliminary finding with an exact current-answer span, context, explanation, non-numeric priority, overlap links and source checks where required. Absence claims require whole-answer reading; citation-gap claims require an exact context span outside the selected quote.
5. Validate the record. Stale packets, fabricated ranges, unknown links, duplicate findings, score changes and clinical-approval claims are rejected. Findings remain held. “No objection” is limited to a declared scope, with unchecked claims still visible.

The validator checks structure and bindings, not whether a reviewer’s reasoning is true. It cannot verify that someone genuinely read the answer, visited a source or made a clinically sound judgment. Later independent review remains necessary.

## What this does not solve yet

S76’s 26 unresolved support rows and 29 follow-up rows are not closed by writing these examples. All **348 inherited clinical/language positions remain held**. S76-C01 is still a source-checked discrepancy awaiting the broader clinical/methodological decision on additional claims.

The broad run is still stopped: **715 accepted records, 163/216 conversation scores, 48/108 controls, no complete repeated score pairs**. No provider balance check, model call or resumption occurred. Known estimate remains **$6.112859**, with **$2** earlier unknown-charge reserves; the final Google 402 charge is unknown and unreserved. The existing $35 cumulative stopping policy is unchanged and is not new spending authority.

Inventory remains **135 draft families / 270 language variants**, with 365 families left to the 500 target. This batch adds zero cases. Xi’an and purchased records remain local. Lower-tier 60–70, average around 80 and premium around 90 remain difficulty expectations, not fitted targets.

## Next substantial step

Subsequent checkpoint: [S78](S78_SCORE_REVIEW_REPORT_EN.md) has completed the local score-plus-review report below. The S77 example reviews and all clinical decisions remain open; next testing work is the separately approved broad continuation, not another small paid diagnostic.

Keep the existing score and a separate **review status** side by side in a local reporting prototype; do not add numerical penalties yet. The prospective policy still needs a practical semantic pass and later clinical/bilingual adjudication before adoption. The 48 snippets can support that work, but are not a prerequisite for another paid micro-diagnostic.

The next live work should finish the missing broad-test coverage, controls and repeats, preserving successful answers. That requires restored Google funding, fresh scope/price verification and explicit continuation approval. Do not silently insert this draft into the frozen broad run. Continue original, source-backed complex case authoring separately; do not wait for every review question to close.

Before any future scoring change, the meaningful decision is **whether and how extra factual claims affect scores, with overlap and materiality rules**. This batch proposes a flags-only review layer; it does not decide that policy for the owner or tune scores toward 80.

## Reproduce

Verification: **84 scoped tests passed, including 23 new S77 tests**; all 366 frozen-file hashes matched. This checks the implementation and its safeguards, not clinical correctness or completion of scoring calibration.

```sh
python3 -m scripts.review_contract_s77
python3 -m scripts.review_contract_s77 --packets
python3 -m unittest tests.test_review_contract_s77 -v
```

The default command prints readiness metadata. The second prints local review packets plus empty records; it does not contact a model. Author hypotheses stay in the separate bank/audit mapping, not in those packets. Neither command reads keys or rewrites files. S77 verifies saved S76 bindings and frozen inputs; it **does not repeat S76’s raw-journal replay** or claim a new clinical review.
