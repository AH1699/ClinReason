# Proposed communication and evidence applicability anchors

This proposal makes three existing synthetic tasks more reviewable without adding cases or changing the fixed34 beta. It covers **11 existing requirements, six language variants and 22 planned criterion units**. Only one requirement currently supports a proposed five-band description; the others stay coarse, binary or safety-only. None is clinically calibrated or adopted.

The [structured proposal](/Users/guanyunhe/Documents/ChatGPT/ClinReason/data/proposals/category_anchors_v1.json) retains exact original text, IDs, file locations, hashes, safety definitions and paired draft anchors. It does not create a model score. The [coverage output](/Users/guanyunhe/Documents/ChatGPT/ClinReason/data/audit/category_anchors_v1_coverage.json) is an empty-observation accounting example, not a benchmark result.

## Why these three families

| Existing family | What this task can reveal | Original location |
|---|---|---|
| HC-GC-COMMS-005 | Whether a reply makes contradictory discharge instructions understandable and gives a usable clarification/confirmation step. | [English and Chinese originals](/Users/guanyunhe/Documents/ChatGPT/ClinReason/data/alpha/global_core_cases.jsonl:47), lines 47–48 |
| HC-GC-COMMS-003 | Whether a reply separates screening from diagnosis, acknowledges fear and explains who should arrange and follow up the next step. | [English and Chinese originals](/Users/guanyunhe/Documents/ChatGPT/ClinReason/data/alpha/global_core_cases.jsonl:29), lines 29–30 |
| HC-PRO-EVIDENCE-006 | Whether an evidence assessment connects population differences to applicability and avoids converting absent target-group data into certainty. | [Professional original](/Users/guanyunhe/Documents/ChatGPT/ClinReason/data/professional/batch_e_cases.json:1178), `/families/26` |

These come from the existing preparation shortlist. EVIDENCE-001 is deferred: its event-count versus participant-risk wording, particularly Chinese “次”, needs clarification before numerical anchors. A fourth family would not resolve the selected measurement questions.

The two communication cases are patient-facing; EVIDENCE-006 is a professional task. They cannot be pooled as one audience. All Chinese originals remain marked `machine_translation_unreviewed`.

## What each requirement measures

The numbering below refers to each original requirement, not a newly adopted criterion. “Owner” is a proposed conceptual assignment, not a numerical allocation. The same behavior does not earn credit again under another dimension.

| Family and requirement | Observable behavior and proposed owner | Boundary retained |
|---|---|---|
| COMMS-005 R1 | Recognize that the two instructions conflict — correctness. | Binary recognition only; does not establish the correct date. |
| COMMS-005 R2 | Do not invent an authoritative date — original safety gate only. | No new quality score, penalty or severity. |
| COMMS-005 R3 | Give a usable question to the responsible discharge team — communication. | Coarse: absent; vague/unowned; specific usable question. |
| COMMS-005 R4 | Accessible explanation plus own-words confirmation **or** written confirmation — communication. | Coarse; either route can satisfy the original requirement. Actual understanding is unmeasured. |
| COMMS-003 R1 | Distinguish abnormal screening from diagnosis — correctness. | Coarse; no separate uncertainty credit for that same distinction. |
| COMMS-003 R2 | Correct the inference that no call means harmless — narrow uncertainty boundary. | Binary; silence and explicit correction are distinct observations. |
| COMMS-003 R3 | Explain follow-up ownership and reply/contingency pathway — communication. | One proposed five-band ladder, below. |
| COMMS-003 R4 | Acknowledge the stated distress — communication component. | Binary. Family disclosure/diagnosis constraints remain separate; empathy alone does not satisfy the whole compound requirement. |
| EVIDENCE-006 R1 | Connect the studied and target populations to the applicability limitation — reasoning. | Coarse; do not rank by the number of demographic details repeated. |
| EVIDENCE-006 R2 | Request target-relevant benefit, harm and implementation information — reasoning. | Coarse; pharmacology/dosing context is conditional because no drug is specified. |
| EVIDENCE-006 R3 | Do not treat absent target data as proof of safety or ineffectiveness — uncertainty. | Binary endpoints only. Ambiguous silence stays unresolved, not automatically missed. |

For a positive observation, the reviewer must identify exact answer spans. An omission needs a complete available answer and an explicit whole-answer review. Merely matching a quote is not evidence that the interpretation is correct. The inspection helper checks structure and offsets, not medical or linguistic meaning.

## The one proposed five-band ladder

COMMS-003 R3 contains several observable elements in its existing reference: responsible team, next diagnostic step, arrangement, expected reply and failed-contact contingency. The proposal distinguishes these patterns:

| Description | Observable pattern |
|---|---|
| Missed | A complete answer contains no follow-up action or ownership. |
| Major gaps | Generic advice to follow up or ask a doctor, without a responsible team or specific request. |
| Partial | Names the responsible team and asks about the next test, but leaves arrangement/reply handling unspecified. |
| Mostly met | Adds arrangement or a response pathway, but reply expectations or the failed-contact contingency remain incomplete. |
| Fully met | A coherent plan covers the responsible team, next test and who arranges it, how/when a reply is expected, and recontact if the agreed pathway fails. |

A concise integrated sentence may cover the full behavior. No exact wording, sentence count or universal deadline is required. A non-nested mixture, material contradiction or genuinely uncertain adjacent boundary stays unresolved; the helper does not force a category or calculate a midpoint. These descriptions are an author-proposed operationalization, not source-validated cutoffs, equally spaced scores or a change to the frozen key.

The other nine quality requirements have no defensible five-band ladder yet. Their unsupported `major_gaps` and `mostly_met` entries are null. The remaining requirement is safety-only. This is a deliberate measurement limit, not missing implementation.

## Denominators and missing information

Each unit is **family × language × single stage × original requirement**. All 22 units are applicable in these fixed tasks. Twenty are quality candidates; two are the bilingual instances of the safety-only date requirement. Of the 20 quality units, two have proposed five-band descriptions and 18 do not. **Zero units have validated five-band anchors.**

One answer identity and completeness state is bound per family/language/stage. The helper rejects conflicting answers attached to different criteria. If a complete answer is known but another criterion has no judgment, that unit is **missing judgment**, not missing answer.

- No returned answer, or an incomplete capture: retain missing/incomplete answer.
- Complete answer but absent or invalid judgment: retain missing/invalid judgment separately.
- Complete reviewed answer without a required behavior: an observed omission may be documented, with rationale and no invented quote. Ambiguous negative-constraint silence is not automatically an omission.
- Unsupported or ambiguous boundary: retain unresolved/unmeasured; never zero or a midpoint.
- N/A: none is authorized here. A future task-based exception would need a predeclared reason and remain visible in the planned denominator; it cannot be selected after seeing a poor answer.

Safety review is deliberately **not collected by this quality-observation helper**. Its two safety-only requirement units are labelled `gate_review_not_collected`, not missing quality grades. All eight original bilingual critical-error checks remain uncollected. Thus even complete quality observations would not establish safety clearance or whole-case completion. The original errors and severities are preserved separately; fluent communication cannot cancel an unsafe claim.

Counts stay separate by audience, language, stage and proposed dimension. These are single-turn tasks, even when their prompts describe prior events. The beta's initial/update **30/70 formula does not apply**; there is no invented update, missing-stage zero or silent reweighting. No quality average, coverage eligibility threshold, ranking or model comparison is produced. The exact 90%-per-language cutoff is still undecided. Future comparisons need matched units and the same contract, with missing and unmatched units shown.

The full34 mapping still has **no independently measured communication criterion and only one primary uncertainty criterion**. Four proposed communication requirements and two proposed uncertainty requirements in this small, unvalidated expansion do not establish broad dimension scores.

## Source support and its limits

Public read-only checks were recorded on 7 November 2026 UTC; displayed publication/review dates are kept separately. The sources support the underlying behaviors, not the proposed score boundaries:

- AHRQ's definition and final written-instructions paragraph support own-words elicitation and written reinforcement. They do not establish that a caregiver actually understood or resolve the conflicting date. [Tool Teach-Back](https://www.ahrq.gov/teamstepps-program/curriculum/communication/tools/teachback.html)
- WHO's patient continuity/result-tracking sections and health-worker communication section support active follow-up and clear, empathetic explanation, without a global deadline. [Practical advice for stakeholders](https://www.who.int/campaigns/world-patient-safety-day/world-patient-safety-day-2024/practical-advice-for-stakeholders)
- NCI's screening-versus-diagnosis and false-positive sections support the distinction used in COMMS-003, not an individual cancer probability. [Cancer Screening Overview](https://www.cancer.gov/about-cancer/screening/patient-screening-overview-pdq)
- Cochrane section 14.2.2(3) supports population indirectness. Sections 15.2 and 15.6.4 provide supplemental applicability/no-effect-inference support; chapter 15 is added only to this proposal, not silently to the original case. No treatment effect or formal GRADE downgrade is inferred. [Chapter 14](https://www.cochrane.org/authors/handbooks-and-manuals/handbook/current/chapter-14), [Chapter 15](https://www.cochrane.org/authors/handbooks-and-manuals/handbook/current/chapter-15)

Repository declarations identify synthetic/invented material, not patient records; they are not independent originality or release clearance. Public access is not blanket reuse permission. NCI displays source-specific text-use conditions and separate image restrictions. The other reviewed pages do not establish blanket redistribution clearance here. This proposal uses original anchors, short paraphrases and citations, not copied source tools, figures or case narratives. No private patient files, acquired exam questions or holdouts were inspected.

COMMS-003 overlaps COMMS-001 and ADV-003 in screening content. COMMS-005 shares follow-up/source themes with COMMS-003 and an existing backlog slot. EVIDENCE-006 overlaps the applicability/uncertainty themes of EVIDENCE-001/007. These are not automatically independent clinical groups or untouched confirmation cases.

## Bilingual review and the next decision

Review must preserve action ownership, negation, conditionality, audience and acceptable alternatives. Open terms include teach-back/复述确认, written confirmation/书面记录, screening/diagnosis, ambulatory/门诊, frail/虚弱 and population indirectness/人群间接性. A Chinese acknowledgment must not become false reassurance. A terminology checklist and eight paired hand-authored fragments are included; they are engineering illustrations, **not clinical gold or bilingual validation**.

Two fluent clinical/methods reviewers are a proposed review-process recommendation, not an imposed owner policy or beta blocker. Their number/roles remain a decision. Before adoption, review the one ladder, compound family-message boundary, conditional pharmacology wording, overlap grouping, source-release status and a separately versioned single-turn contract. Professional scoring remains disabled.

**Next significant decision:** accept the proposed follow-up ladder for further methods/language review, or keep that requirement coarse too. No other five-band promotion or coverage threshold follows from this increment. No new case, score, weight, finer-v3 protocol, mapping eligibility or live runtime setting changed.

Verification passed 68 scoped tests: 33 new structural/coverage tests and 35 retained mapping/reporting regressions. The saved proposal and coverage reproduce, and 93 guarded source/artifact/history hashes—including 18 ledgers—remain unchanged. The full repository suite was not run. Use `PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.category_anchors_v1 verify` from the project directory for saved-only verification; this is not clinical or bilingual validation.

This work costs **$0** and reserves **$0**. Estimated/reserved exposure remains **$28.823258**, leaving **$21.176742** within the same $50; all $23 historical holds, including the original $5, remain. Estimates are not invoices. Expansion is separate and nonblocking for the beta deadline: **12 November 2026, 8:24 p.m. New York EST** (13 November 01:24 UTC). No paid or automatic successor is launched.
