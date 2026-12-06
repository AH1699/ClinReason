# S97 — existing results, explicit coverage and compatibility

**Completed:** the approved nonpaid coverage-first ledger and local tested-model list. **Not adopted:** S96's proposed population, weights or full-coverage headline rule.

Start with the [tested-model list](S97_TESTED_MODELS_EN.md). Detailed files: [results JSON](../data/audit/s97_tested_models.json), [cell ledger](../data/audit/s97_compatibility_ledger.json), [verification](../data/audit/s97_coverage_verification.json), [中文说明](S97_COVERAGE_HANDOFF_ZH.md).

## Useful evidence is available now

The list copies all **60 S95 category/language summaries and 30 paired-bilingual summaries**, without recomputing their means. Their actual scope is **16 historical families**: triage 5, medication safety 5, clinical reasoning 6. All **293 usable /320 planned first-score cells** and 27 missing reasons remain visible. A mean of 95 from 1/5 families stays visible as exactly that, not as complete-category performance.

| Candidate | Gemini judge EN /16 | Gemini judge ZH /16 | MiniMax judge EN /16 | MiniMax judge ZH /16 |
|---|---:|---:|---:|---:|
| Gemini 3.5 Flash-Lite | 16 | 16 | 16 | 15 |
| Gemini 3.8 Flash | 16 | 16 | 12 | 13 |
| Gemini 4 Argon | 16 | 16 | 15 | 13 |
| MiniMax M3.1 Flash | 15 | 16 | 15 | 10 |
| MiniMax M3 | 16 | 16 | 15 | 10 |

These are historical usable counts, **not certified future-beta coverage**. Judges and languages remain separate; fixed planned denominators, omitted bilingual pairs, safety/pass flags and same-provider/model flags are preserved. The original roster order is not a ranking. Immutable provider snapshots are unavailable.

The proposed 34-family overall is **unavailable**: its contract is unadopted, future settings/reuse conditions are unspecified, and compatible complete evidence has not been established. No model-level average, rank, new pass rule or reweighting was implemented. **Showing category evidence does not require 68/68, and completeness is not an instruction to retest or spend.**

The first-pass request period was October 31, 2026, 16:08:34 UTC through November 2, 19:50:54 UTC. Later repeat/B stages completed the fixed study; its saved final readout was verified November 4.

## Compatibility is a component check, not a new clinical grade

The ledger checks case, source, anchor, scorer, answer history, judge, settings and first-judgment provenance. These are not rubric dimensions.

- Compatible: the explicitly checked component or historical-integrity requirement matches, not future admission.
- Incompatible: a checked exact component differs.
- Unaudited: the future comparator is unspecified/unadopted, or that binding was not checked here.
- Missing: no usable first score in the named audited source; other experiments are not asserted absent.

The proposed reference grid has **680 cells**, not an adopted evaluation or future paid-request count. It links 600 overlapping records from three histories, which must not be summed as independent coverage.

| Audited history | First-score records | Usable scores | Record-level disposition |
|---|---:|---:|---|
| S94 fixed study | 320 | 293 | 293 unaudited against a complete future contract; 27 missing |
| S83 earlier 27-family run | 216 | 211 | 179 unaudited; 32 incompatible; 5 missing |
| S63 earlier eight-family pilot | 64 | 39 | 24 unaudited; 15 incompatible; 25 missing |

Across that grid, **394 cells** have evidence with unresolved checks, **16** have only known-incompatible available evidence, and **270** have no usable first score in these three histories. Missingness and component mismatches are separately retained. **Zero future-beta scores are certified**; this is a count, never a score of zero. Older experiments outside these three sources remain unaudited, not nonexistent or unexposed. The 270 are not a purchase list or spending allowance.

## Exact findings

**S94:** all **320 saved candidate payloads and 640 first-judge payloads** reconstruct from the existing case/anchor/prompt constructors and saved candidate answers. No answer was generated or judged. Exact case, stage-visible history, canonical A anchors, named judges and frozen S36 bytes match the checked proposed components. The 293 complete scores remain distinct from 27 incomplete records.

Historical S85 generation/reasoning settings also reconstruct exactly and are recorded per stage. Future compatibility remains unaudited because S96 has no adopted/frozen settings comparator. Matching an old request does not authorize reuse.

Provenance-file history is narrower: **180/320 S94 checks** match frozen source bytes; **140** are unaudited because the particular family provenance file was absent from that historical freeze. Affected families: MEDSAFE-013, REASON-014, REASON-028, TRIAGE-017, TRIAGE-018, TRIAGE-019, TRIAGE-020. Current provenance exists and is hash-bound by S96; this is a historical-binding limitation, not a finding that sources are false or currently missing.

| Family | Older case comparison | Changed anchor positions |
|---|---|---|
| HC-MT-REASON-024 | S52-materialized O differs from proposed catalog original | update #3; case-hash binding also differs |
| HC-MT-MEDSAFE-020 | S52-materialized O differs from proposed catalog original | update #3; case-hash binding also differs |
| HC-MT-REASON-027 | Case hash matches | initial #2 |
| HC-MT-TRIAGE-025 | Case hash matches | update #3 and #4 versus S85 A |

These differences occur in S83 and S63. Old/proposed hashes and changed positions are recorded; no clinical wording is preferred, no A/B choice is changed and no answer is regraded.

S83's S36 bytes match; source-file checks are 136 compatible /80 unaudited. S63's inherited S60 manifest resolves nested scorer/source bindings, giving 64/64 matching checks for those components. Both older raw answer/first-judge histories remain unaudited in this bounded work. S83 had one judge/four candidates and did not add S85's adaptive MiniMax thinking/M3.1 max-effort candidate configuration. S63 used the earlier exact-quote judge contract, not S65 compact references. Case IDs and scorer names alone do not make these experiments interchangeable.

## Preservation and cost

All 320 S95 canonical records are copied field-for-field: S36 points, intervals, provisional pass, hard-fail, stage outcomes and criterion/error/observation vectors. All category/paired summaries are copied unchanged. Canonical A, B sensitivity, authored controls and repeats stay separate; repeats/B never replace rejected first judgments. Unknown470, rejection/skip history, missingness, clinical/language holds and exposed-confirmation restrictions persist.

Checks preserve **522 frozen files**, nine S94 journals, four predecessor journals, the closed S82 and S62 journal trees, and S96 artifacts. S83 is bound to its saved report hash; S63's canonical conversation projection is compared with its saved raw report without replay or scoring.

Historical accounting remains **$24.112546 known estimate + $5 non-bounding unresolved reserves = $29.112546 monitored**, with 2,341 cumulative physical requests. New calls: zero. This is not invoice reconciliation, total-project billing, a hard cap or remaining authority. Older S63 costs are not added to this chain. No future call count, price or budget was invented.

Clinical/bilingual validity, global representativeness, source/purchased-content limits, A/B ambiguity, ceiling effects and same-provider judging remain limitations. Neither aggregation nor request integrity settles them. Mean80 and unadopted S87 tolerances do not return.

## Verification and local use

    PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.coverage_results_s97 --check
    PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_coverage_results_s97 tests.test_case_category_report_s95 tests.test_beta_proposal_s96 -q

Only explicit --save creates exports, refusing if any output exists. --check is read-only. Network, credential/transport and scorer calls are blocked; the ordinary command prints metadata summaries, not answers or keys.

**56 scoped tests passed:** 18 new ledger/list, 21 category and 17 proposal tests. Deterministic JSON/EN/ZH exports, links and preservation are checked. During development the new checker was corrected for S86 byte-hash versus later canonical-JSON reservations and S62 → S61 → S60 nested bindings; historical files never changed.

Unrun: full repository suite, exhaustive older raw-history reconciliation, provider/account checks, new grading/overall arithmetic, formal clinical/language/licensing validation, statistical ranking and publication. Final outcomes are recorded in the verification receipt.

## Next significant owner decision

The local-first bilingual tested-model list is now delivered, rather than another small paid diagnostic. Keep this historical 16-family display as useful internal evidence now. The next decision is **which evaluation population, exact versions/settings and saved-evidence reuse rules the beta should adopt**, followed by any explicitly approved model-level aggregation contract. S96's 34 families and equal-category weights remain proposals.

A new common-case overall would also change the measurement and needs approval. No new panel, paid work, complete-coverage repair loop or publication is implied. Clinical expert review stays later with partners, not a blocker to this report; visualization stays last. Ordinary fixes/validation/documentation are complete, and population/rule adoption is the next significant boundary.
