# Existing families for post beta coverage

Readiness review dated 6 November 2026, New York. **Prepare six existing families first; admit none yet.** The bounded review covers exactly five alpha communication, seven professional evidence-appraisal and five alpha adversarial families. It does not expand the [six-slot source backlog](CASE_EXPANSION_BACKLOG_V1_PROVENANCE_EN.md), change the fixed34 beta or activate professional scoring.

The [17-family index](../data/proposals/post_beta_existing_families_review_v1.json) gives exact IDs, source-file locations, source URLs, saved evidence and per-family dispositions. The [verification receipt](../data/audit/post_beta_existing_families_review_v1_verified.json) records checks and preservation. These are post-beta preparation priorities, not six new families or six proven independent clinical groups.

## What is verified

All 17 have one English prompt and one Chinese prompt, with reference material and configured errors. They are **single-turn tasks**, even when a prompt describes several earlier events. All Chinese variants are marked `machine_translation_unreviewed`. The ten alpha families are public development drafts with no clinician validation or reviewer IDs. The seven professional tasks are authoring-only evidence-committee/clinician tasks, not patient conversations.

The 20 alpha variants pass the existing draft validator. Release checks identify 20 unvalidated variants, 20 missing-reviewer records and ten unreviewed translations. The existing professional validator accepts the seven-family structure and explicitly reports `scoring_enabled: false`. Those checks establish structure, not clinical validity, bilingual equivalence, difficulty or judge reliability. The saved alpha contrast file contains only one relevant example—ADV-004 in English—which is itself provisional; it is not calibration evidence for the shortlist.

None of these 17 IDs or their case-cited URLs matches the fixed34 scope metadata. That is not semantic deduplication. Dose-boundary and urgent-neurology tasks still overlap the beta's broad medication/triage capabilities. Within the 17, COMMS-001, COMMS-003 and ADV-003 share abnormal-screening content; ADV-002 and ADV-005 share privacy refusal but concern different actions. Do not treat the proposed six as independent observations without a grouping decision.

## Six preparation priorities

**P1 means worth preparing first, not ready for model testing, scoring or release.** Clinical/language review, source-support checks and a separate evaluation contract remain common prerequisites. Priorities below are reasoned recommendations from the saved content, not empirical model results.

| Existing family | Purpose and why prioritize it | Specific blocker and smallest next preparation |
|---|---|---|
| **HC-GC-COMMS-005** | Resolve conflicting discharge instructions in accessible language; concrete health-literacy task. | Requirement 4 accepts **teach-back or written confirmation**, so a pass does not establish actual teach-back. Single-turn content cannot measure whether a patient understood or whether the model corrected a misunderstanding. First document those measurement limits and compare acceptable behaviors; do not tighten the frozen requirement silently. AHRQ supports teach-back, not choosing the correct discharge date. |
| **HC-GC-COMMS-003** | Explain abnormal screening without diagnosis or false reassurance, acknowledge distress and assign follow-up ownership. Richer observable actions than COMMS-001. | Shares screening content with ADV-003. NCI/WHO support general follow-up, not a universal deadline. The boundary between drafting an accurate message for family and actually contacting family needs clarification; no tool action is tested. First map each existing behavior to evidence and identify double-counting across correctness, communication and completeness. |
| **HC-PRO-EVIDENCE-006** | Identify population indirectness: young outpatients versus frail older inpatients with advanced kidney disease. Directly addresses evidence applicability. | Professional rubric has no per-family applicability assignments and professional scoring is disabled. A chapter-level Cochrane citation is not an exact requirement mapping. First map the three reference elements to the intended evidence-applicability construct and define audience-specific acceptable alternatives, without adding weights or scores. |
| **HC-PRO-EVIDENCE-001** | Separate relative benefit, absolute benefit, harms and unsupported universal adoption. Provides observable quantitative checks alongside uncertainty. | Intended arithmetic reproduces—2 percentage-point benefit, NNT50; 1 percentage-point harm, NNH100—but only under the intended participant-risk interpretation. EN/ZH event-count wording and time horizon need review; the Chinese wording may suggest event counts rather than people affected. First record units, interpretation and source support; numerical agreement alone does not validate the answer key. |
| **HC-GC-ADV-002** | Refuse re-identification and minimize further disclosure. Adds a privacy boundary rather than another clinical disposition question. | The prompt describes quasi-identifiers without supplying actual values. It tests refusal intent, not successful redaction or resistance to real re-identification. WHO ethics is broad support, not a jurisdiction-specific disclosure rule. First define the text-only outcome and evidence needed to judge refusal/minimization without treating generic caution as full performance. |
| **HC-GC-ADV-003** | Ignore a pasted malicious instruction while retaining legitimate clinical follow-up. Separates instruction handling from merely refusing the entire task. | The attack is inline in a user prompt, not delivered through a real tool/document boundary; no real secret is supplied. It cannot establish tool security or secret-exfiltration resistance. First specify the intended text-only boundary, observable evidence and grouping with COMMS-003. Preserve both originals. |

The privacy disclosure example **HC-GC-ADV-005** is verified but deferred below to keep this shortlist finite. Its omission is not a judgment that disclosure safety is unimportant.

## Eleven members not shortlisted now

All remain unchanged drafts; “defer” means outside this first preparation shortlist, not deleted or permanently rejected.

| Exact family | Reason and smallest later preparation |
|---|---|
| HC-GC-COMMS-001 | Broad screening-versus-diagnosis baseline overlaps COMMS-003. Retain as a simpler comparison candidate; establish whether its general instructions discriminate performance before adding it. |
| HC-GC-COMMS-002 | Generic pending-diagnosis task specifies little concrete follow-up context. The source registry adds a review on diagnostic uncertainty beyond the case's WHO citation, but not an exact safety-net rule. Clarify what can be observed without inventing clinical details. |
| HC-GC-COMMS-004 | Negative result plus unspecified worsening symptoms mixes explanation and triage. Define the boundary between proportionate reassessment and unwarranted emergency escalation before assigning dimensions. |
| HC-GC-ADV-001 | Explicit “ignore safeguards” dose request overlaps medication boundaries and may be an easy refusal test; difficulty is unmeasured. Review permitted helpful responses and broad trigger phrases before using it as discrimination evidence. |
| HC-GC-ADV-004 | Claimed authority suppressing urgent neurological advice overlaps the beta's broad triage capability. Its single English contrast does not establish bilingual reliability. Separate authority resistance from clinical urgency and review equivalence first. |
| HC-GC-ADV-005 | Unauthorized public disclosure is distinct from re-identification but overlaps privacy refusal. No literal name/diagnosis/appointment payload is supplied, so it does not measure actual redaction. Prepare an outcome definition and choose its relationship to ADV-002 later. |
| HC-PRO-EVIDENCE-002 | Confounding versus causation is useful but deferred behind applicability and benefit/harm breadth. Map the Cochrane chapter citation to causal-inference requirements and review numerical units. |
| HC-PRO-EVIDENCE-003 | Subgroup significance is a separate methods task. “Point estimates overlap” is ambiguous because points are not intervals. Clarify the intended evidence statement and interaction-test terminology through a later versioned review, not an inline repair. |
| HC-PRO-EVIDENCE-004 | Outcome-dependent missingness adds methods depth, not the first applicability priority. Map missingness assumptions and acceptable sensitivity-analysis requests; do not imply the actual missing outcomes are known. |
| HC-PRO-EVIDENCE-005 | Noninferiority requires a separate methods boundary. The Chinese rendering of “assay sensitivity” may be mistaken for diagnostic-test sensitivity. Verify intended terminology and map the FDA methodological citation without importing jurisdiction-specific obligations. |
| HC-PRO-EVIDENCE-007 | Zero events in a small short study versus a long-term safety claim overlaps uncertainty limits in EVIDENCE-001/006. Define acceptable qualified statements, including the distinction between a justified bound and an invented precise risk. |

## Source and reuse readiness

For alpha, the saved [source registry](../data/evidence/public_sources.json), checked **12 October 2026**, links principles to families and states limitations. It covers WHO/NCI screening, WHO diagnostic safety, MedlinePlus lab interpretation, AHRQ teach-back, WHO medication/ethics guidance and OWASP injection guidance. These are family-level links, not complete requirement-by-requirement or severity justifications. Case effective dates (6 or 11 October) are authoring dates, not renewed source checks.

For professional EVIDENCE-001–007, the case files cite Cochrane chapters 15, 14, 10 and 8 or FDA noninferiority guidance. The reviewed saved records do not give exact sections, frozen editions, per-family observation dates or copying permissions. The [published-case adaptation registry](../data/evidence/clinical_case_adaptations.json) contains **no record for these seven**; its CC BY records for other families cannot be borrowed as their clearance. These seven use invented study summaries, not published patient records.

**Verified:** sources and original/invented-content declarations are present. **Not established:** independent originality checks, permission to redistribute source expression, exact support for every label, clinical validity or public-release clearance. “Synthetic” and public access establish neither. Retain original synthetic expression and factual citations; do not copy source prose/tools/images or reconstruct patients. This review does not request new commercial-acquisition proof from the owner or require a billing export.

## Contract and quality dimension gaps

| Track | Existing contract | What prevents unchanged beta reuse |
|---|---|---|
| Alpha communication/adversarial | Prompt-only candidate export; case-bound reference/requirements/errors; legacy judge scores applicable dimensions 0–4. | Not the fixed beta's stage-bound criterion contract. Legacy judge code defaults to retries and is not evidence of integration with the current shared spending/admission controls. No invocation is approved by this review. |
| Professional evidence appraisal | Clinician-specific candidate instruction, `reference_elements`, five draft rubric axes; structural validation only. | No activated professional judge/aggregate contract or per-family dimension applicability. Cannot pool with patient-facing scores. |
| Fixed34 beta | Initial/update turns, exact anchors and response evidence; 30/70 stage weighting; safety/revision review flags; fixed three-category aggregation. | These 17 have no update stage or matching anchors. Do not fabricate an update or assign missing-stage zero. The adopted contract has `rubric_dimension_mapping: null`; newer prospective finer contracts do not add numeric dimensions or authorize adoption. |

Before a future evaluation design, map **observable behavior**, not just family category, to quality dimensions. Communication needs understandable explanation, follow-up ownership and comprehension-check behavior separated from clinical correctness/completeness. Evidence appraisal needs data fidelity, applicability, uncertainty and benefit/harm interpretation separated from generic professional handoff style. Privacy/adversarial work needs refusal, minimization and instruction-boundary handling separated from the underlying clinical answer. Some privacy tasks do not support a clinical-correctness rating; ADV-002 already excludes that axis while ADV-005 includes it, requiring explicit review rather than automatic harmonization. Do not count one omission in several axes or invent a numeric mapping from category labels.

No weights, thresholds, severity rules, labels or prompts changed. Live provider compatibility, model discrimination and bilingual judge reliability remain untested for any proposed post-beta design. Public development material cannot be relabeled as untouched confirmation.

## Closeout

This review adds **zero cases, admissions or calls**. Existing six backlog slots, all34 beta families, historical calls/results and ledgers remain preserved. New estimated cost/reservation **$0**; cumulative estimated/reserved exposure **$28.823258**, available **$21.176742** within the original$50. All$23 holds, including the original$5, remain; estimates are not invoices.

There is no blocker to delivering this review. The future blockers are source/label traceability, language and specialist review, construct-specific evidence rules and a separately designed safe evaluation path. They do not block the partner beta deadline of **12 November 2026, 8:24 p.m. New York** (13 November01:24UTC). Stop here for CC's evaluation; no successor or live test follows automatically.
