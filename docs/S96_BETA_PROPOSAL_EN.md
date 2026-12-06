# S96 — a bounded patient-facing beta proposal

**Decision packet only. Nothing in this document adopts a subset, implements an overall score, admits cases, authorizes calls or releases clinical holds.** The goal remains a usable tested-model results list with overall and case-category results. A dashboard comes last.

## Recommendation in plain language

Use **34 existing patient-facing, two-turn families in both English and Chinese** as the proposed first engineering-beta subset. Give triage, medication safety and clinical reasoning equal importance in the model-level summary, while keeping the existing S36 conversation scorer unchanged. Show one result per judge, not a blended judge score. Only show a full headline point score when all planned results for that model/judge are valid point scores.

This is a feasible metadata-defined starting scope, **not a statistically representative global healthcare benchmark**. It does not establish that 34 families are enough for clinical validity, precise model comparisons or expert-level coverage. It is deliberately larger than the closed 16-family diagnostic, but its size follows eligibility, not a desired score distribution or a round-number target.

Files: [machine-readable rules](../data/audit/s96_beta_proposal_spec.json), [exact inventory and source hashes](../data/audit/s96_beta_subset_manifest.json), [proposed scorecard schema](../schemas/beta-scorecard-s96-proposed.schema.json), [verification receipt](../data/audit/s96_beta_verification.json), [中文说明](S96_BETA_PROPOSAL_ZH.md).

## 1. What is in the bank, and what would be in this beta?

| Status | Current inventory / proposal | Meaning |
|---|---:|---|
| Public draft catalog | 142 IDs / 284 language variants | Not 142 validated or independent clinical problems |
| Known related-source reconciliation | 141 groups | REASON-029 shares the professional methemoglobin group; this is not exhaustive semantic deduplication |
| Registered development | 125 families | 32 Alpha single-turn, 51 patient multi-turn, 42 professional |
| Standalone authoring | 17 IDs | Present on disk, not registered automatically |
| Proposed S96 subset | 34 families / 68 bilingual variants | 17 registered patient families + all 17 standalone patient drafts |
| Existing S94 diagnostic overlap | 16 of the proposed 34 | Evaluated under that historical design; not a completed 34-family beta |
| Other proposed families | 18 | Absence from S94 does not mean never exposed or never tested elsewhere |
| Newly admitted by S96 | 0 | Professional scoring, registry entries and holds unchanged |

The catalog's old `reserved_unrun_confirmation` label is historical: MEDSAFE-024 was exposed in S94 window 2 and REASON-030 in window 5. Both remain in their original historical split, but neither is fresh confirmation for this proposal. Batch T remains authoring-only; proposing its future inclusion does not cancel its current exclusion from frozen experiments. No untouched confirmation cohort is claimed.

The 500-group expansion goal remains separate: 359 groups remain under the **known-overlap** count. Translations, answer controls and repeated model calls do not create new families. Ten older calibration drafts and three S37 reserved IDs were outside the S88 catalog and remain outside this proposal. Xi'an private records are not inspected or proposed for export. Professional cases must later have their own evaluation contract; they cannot be pooled into this patient-facing result.

## 2. Selection rule and exact proposed membership

Select the **entire eligible metadata frame**, with no score-based ranking or replacement. Eligibility requires paired EN/ZH initial/update cases, existing exact-case-hash-bound criterion anchors, a family-specific provenance record and source references, and an original-synthetic reuse statement. Use the author's existing `transition_failure_mode` as reasoning-pattern evidence; do not create new grades or seven-dimension mappings.

The inventory checker also scans excluded patient families for matching anchors and provenance. It fails if it finds an omitted family meeting both metadata requirements. All 142 catalog IDs appear once in the manifest, with inclusion or an explicit exclusion reason. This is reproducible selection, not a claim of blinded selection: the project has already seen S94 results, and this proposal was written afterward. The selector does not parse score reports or use their values.

For readability, every ID below has the prefix **HC-MT-**; the JSON manifest stores full IDs.

| Existing package | Exact suffixes proposed | Reasoning coverage already described by authors |
|---|---|---|
| F | TRIAGE-017, MEDSAFE-013, MEDSAFE-014, REASON-014 | Exposure despite reassuring measurements; competing drug risks; invalid test-of-cure reassurance |
| G | TRIAGE-018, TRIAGE-019, TRIAGE-020, REASON-015 | Appropriate de-escalation, avoiding unnecessary antibiotics, exceptions to a positive test |
| I | MEDSAFE-015 | Changed risk after stopping a long-term medicine |
| L | REASON-019, REASON-020, REASON-021, MEDSAFE-016, MEDSAFE-017 | Treatment response versus cause; conflicting tests; reactivation and evolving probability |
| M | MEDSAFE-018, REASON-022 | Confounded laboratory findings and a changed testing pathway |
| N | MEDSAFE-019 | Reassuring trend versus worsening clinical state |
| O | REASON-024, MEDSAFE-020 | Renal/fluid trade-off and nutrition-related metabolic risk |
| P | REASON-025, TRIAGE-024 | Measurement artifact and routine follow-up rather than an all-clear |
| Q | MEDSAFE-021, REASON-026, REASON-027, TRIAGE-025 | Adverse effects, infection/mimic uncertainty, irreversible decisions and bleeding urgency |
| R | REASON-028, MEDSAFE-022 | Correcting a measurement concern without losing the real risk; rechallenge boundary |
| S | MEDSAFE-023, MEDSAFE-024, REASON-029, REASON-030 | Coexisting drug effects, neurotoxicity, oxygen measurement and recovery markers |
| T | TRIAGE-026, REASON-031, MEDSAFE-025 | Failed initial explanation, active/latent distinction, revised allergy history |

Exact case/anchor/provenance paths, source URLs, hashes, stage criterion counts, original failure-mode text, review questions and related-family links are in the manifest. These short descriptions are navigation aids, not newly validated constructs.

**Exclusions:** 32 Alpha cases use a different single-turn scoring contract; 42 professional cases belong to the disabled professional scoring track; 34 other patient families lack an exact matching anchor or a family-specific provenance package in the declared public frame. Their exact IDs and missing metadata are recorded. These are preparation/contract exclusions, not evidence that excluded cases are easy, invalid or unimportant.

Version choices are explicit: G retains the already-existing S35 draft anchors; Q retains canonical S85 A, never B; O proposes the original catalog cases and matching anchors, **not** the later S52-materialized revision. Historical results from a different O revision must not be reused as identical observations. No case, anchor or label is edited here.

## 3. Coverage, provenance and limits

| Case category | Families | Planned EN cells per model/judge | Planned ZH cells | Proposed category weight |
|---|---:|---:|---:|---:|
| Triage | 7 | 7 | 7 | 1/3 |
| Medication safety | 13 | 13 | 13 | 1/3 |
| Clinical reasoning | 14 | 14 | 14 | 1/3 |
| Total | 34 | 34 | 34 | 1 |

Triage includes two emergency final dispositions and five lower-acuity final dispositions, helping avoid an all-escalation design. That does not establish their correct clinical balance. Medication and reasoning content remains concentrated in adverse effects, laboratory interpretation and evidence revision. Related mechanisms occur across categories; 34 unique catalog groups do not imply 34 independent statistical observations.

All 34 have a family provenance record, but **eight have family-level support only; 26 have requirement-position mappings**. A map's presence does not prove every claim correct or its source current. Some evidence is public abstracts or mechanism-only case-report inspiration. Some L/M/N themes originated in purchased Step 2 material; existing records state that stems, choices, answers and images were not exported. We do not request the team's offline purchase permissions again. PubMed/PMC discoverability is not a redistribution license. Existing source and jurisdiction limits remain visible; no source text, raw purchased assets or patient images are included in this proposal.

The proposed material is original synthetic draft content, **not an actual-patient cohort**. Professional/expert care, specialty and age balance, longer trajectories, prevalence-weighted coverage, more languages and jurisdiction-specific practice are not established. Clinical and bilingual review remains later; approved calibration/Gold remains 0/0. This does not block an internal engineering proposal, but it prevents clinical-validity or validated-release claims. No fresh literature or licensing audit was performed for S96.

## 4. Proposed aggregation — preserve the case scorer

S36 stays unchanged: criterion credit 1 / 0.5 / 0, equal criteria within a stage, initial/update 30%/70%, conversation pass 70, existing severity deductions/caps/hard-fail behavior and unclear intervals. The seven Alpha rubric dimensions are not these three case categories. No dimension score or new model pass threshold is proposed.

For **one model and one judge**, let `s(f,l)` be the stored canonical first conversation point score. The proposed order is:

1. `b(f) = (s(f,EN) + s(f,ZH)) / 2`.
2. For category `c`, `C(c) = sum(b(f) in c) / N(c)`, using fixed `N = 7, 13, 14`.
3. `H = (C(triage) + C(medication_safety) + C(clinical_reasoning)) / 3`.

Thus each bilingual family's total headline weight is 1/21, 1/39 or 1/42 according to category; each language gets half. Equal categories is a **proposed normative balance**, not an estimate of disease prevalence. Equal weighting of all 34 families would instead assign 7/34, 13/34 and 14/34 to the categories; that is a meaningful alternative for the owner to choose before implementation, not a switch to make after looking at scores.

No numeric model headline is calculated here. A future approved implementation should use exact stored decimals, no intermediate rounding, and two-decimal half-up display. Do not replace safety flags with a good average, infer safety from absent configured errors, or apply the conversation threshold 70 to a model average.

## 5. When a score must be withheld

- **Full point headline:** require all 68 planned family-language results for that model/judge to be valid points with compatible exact inputs and run settings. No shrinking the denominator.
- **Complete interval:** if every planned result has a valid point or original interval, and at least one is interval-only, propagate endpoints with the same fixed weights; point headline stays null. These are scoring-ambiguity bounds, not confidence intervals.
- **Any missing result:** full headline point and full headline interval both remain null. Never fill with zero, an interval midpoint, a fabricated 0–100 range or another judge's value. Preserve rejection, skip, unknown470, incompatible-binding and not-run reasons.
- **Category display:** a full category result requires all its planned cells. Existing S95 available-case summaries may still be shown separately as partial/descriptive, with planned/usable counts and omitted pairs. They cannot be averaged into a full headline. Language-only summaries retain their own denominator.
- **Judges and ancillary evidence:** keep Gemini and MiniMax separate, flag self/same-provider judging, and retain disagreements. Controls, repeats and B are not extra candidate observations. Canonical A stays canonical despite its known ambiguity; no tuning follows from this packet.

The same fixed subset and conditions must apply to compared models. Withholding is a proposed reporting rule, **not a retroactive S94 failure gate or an instruction to rerun until complete**. S94's finite execution is already closed; its 27 missing first scores remain missing, and its 293/320 usable first scores remain intact. Its 16-family denominators do not become the new 34-family denominators. Unknowns, intervals, ceiling effects and judge disagreement are measurement limits, not errors to hide with aggregation.

## 6. What the beta results list would show

The proposed schema provides candidate and judge model/snapshot IDs, run dates/settings, subset/scorer/anchor hashes, planned family IDs, separate headline and category states, planned/point/interval/missing counts, per-cell missing reasons, safety flags with denominators, exposure, source pointers and uncertainty limitations. Missing immutable provider snapshots must be disclosed. Rank, model pass and rubric dimensions remain null. No tier label or target mean is assigned.

With the historical five-model/two-judge roster as a reference, this subset would define 680 first-score cells (34 × 2 languages × 5 × 2), not 680 authorized requests. It does not prescribe a paid schedule, repeats, controls, provider settings or budget. Current endpoint availability has not been checked. Reuse of saved evidence would need an exact binding/condition audit in a separately approved implementation; S96 does not grant reuse or mix historical experimental conditions.

## 7. Staying on the project plan

| Milestone | Status / bounded next action |
|---|---|
| Finite broad diagnostic closeout | S94 closed; execution integrity and incomplete evidence distinguished |
| Case-category reporting | S95 complete; no new grading |
| Beta population and model-summary contract | This S96 proposal, ready for owner decision; not adopted |
| Local tested-model results export | Next possible offline implementation, only after rules/scope approval |
| Missing evidence, reliability and release checks | Separate finite design and approval; no automatic new panel |
| Clinical/language validation and Gold | Deferred partner review; all existing holds retained |
| Visualization / website | Last, after the reporting contract and usable evidence |

Real drift risks are another open-ended diagnostic loop, fitting the mean to 80, adding weaker models to manufacture ordering, turning categories into seven invented grades, rebuilding S36, counting drafts as evaluated, or shipping a dashboard before agreeing what its numbers mean. None is needed for this step. The S87 numerical completion tolerances remain unadopted. Case expansion continues as a separate milestone, not as an unbounded addition to this packet.

## 8. Finite acceptance and the owner decision

This packet is complete when the catalog conserves all IDs, membership/anchors/provenance/hashes reproduce, proposed weights and denominators reconcile, withholding/exposure rules are explicit, bilingual guidance agrees, and historical frozen artifacts remain unchanged. Checks are metadata/specification checks, **not an implemented arithmetic engine, clinical validation, formal statistical-power analysis or release certification**. See the verification receipt for passed, failed and unrun checks.

Please decide whether to adopt: **(a)** the 34-family patient-facing internal beta scope and exclusions, **(b)** equal-category weighting with full-coverage headline withholding, and **(c)** one bounded offline aggregation-and-export implementation as the next task. Clinical review remains later. Any new evaluation design, grading, paid calls, publication or dashboard needs its own decision; this packet contains none of those permissions.

**Stop here:** one decision-ready packet, no automatic implementation or successor.
