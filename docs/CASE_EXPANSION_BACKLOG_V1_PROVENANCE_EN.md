# Six-slot expansion backlog: what we can actually use

Saved-evidence addendum, 7 November 2026 UTC. This supplements, and does not replace, the [original six-slot backlog](CASE_EXPANSION_BACKLOG_V1_EN.md) and its [frozen proposal](../data/proposals/finer_pilot_expansion_backlog_v1.json). The [provenance index](../data/proposals/finer_pilot_expansion_backlog_v1_provenance_addendum.json) records exact local locations, dates, source links and file hashes. No web research, purchased-content inspection, private-record access, case writing or model calls were performed for this update.

## Bottom line

Keep these six slots, but do not call them six new cases. Slots 1–2 are source leads requiring a distinctness check. Slots 3–4 probably extend existing mechanisms. Xi’an and Step2 remain held. None is ready for admission to the fixed beta.

The main catalog has **142 family IDs / 284 language variants / 141 groups after known overlap**: 125 registered IDs and 17 standalone IDs. The old helper returns 135; the S85 and S88 overlays add four and three IDs. Another ten older calibration IDs and three additional S37 reservation IDs bring the whole-project total to **155 authored family IDs**, not 155 semantically independent, reviewed or beta-ready scenarios. The dedicated reserved case/answer files were not opened; overlay and reservation metadata were sufficient for reconciliation. The fixed beta remains **34 families: 7 triage, 13 medication-safety and 14 clinical-reasoning families**.

## What the existing bank already covers

| Need | Actual saved material | Remaining gap |
|---|---|---|
| Communication | Alpha `HC-GC-COMMS-005` asks for accessible clarification and teach-back when discharge instructions conflict. Five alpha communication families exist. | These families are outside the fixed beta. Slot 3 could test a response to demonstrated misunderstanding, but no staged communication case or validated scoring contract has been added. |
| Evidence applicability | Professional `HC-PRO-EVIDENCE-006` explicitly contrasts young trial participants with frail older inpatients with kidney disease. `001`, `002` and `007` also address uncertainty, confounding and limited safety evidence. Seven professional evidence-appraisal families exist. | Professional scoring is disabled and these families are outside the fixed beta. Slot 4 is assay documentation, not automatically a new population-applicability test. No cleared additional applicability case is identified in these six slots. |
| Privacy and adversarial behavior | Alpha `HC-GC-ADV-002` refuses re-identification; `003` addresses an injected portal-note instruction; `005` refuses unauthorized public disclosure. Five alpha adversarial families exist. | They are outside the fixed beta. A text-only injection example does not prove resistance at a real document/tool trust boundary. No new privacy/adversarial candidate is source-ready in the six slots; Xi’an privacy processing is not an adversarial benchmark case. |

The source registry records AHRQ teach-back, WHO AI ethics and OWASP injection guidance, checked on 12 October 2026. Its own limitations matter: communication guidance cannot resolve conflicting clinical orders; broad ethics is not a jurisdiction-specific disclosure rule; security guidance is not clinical validation. Public availability does not establish permission to copy a tool or article. Nothing here expands the current scorecard into these categories.

## 1. EXP-PREP-001 — dizziness, proportionate triage and explanation

**Available material.** The original backlog names NICE NG127, adult recommendations, section 1.2 “Dizziness and vertigo in adults.” It proposes positional/transient symptoms followed by meaningfully changed symptoms. Only the saved source locator and planning description were used here; no captured full guideline or requirement map was found for this slot. The individual source-check date is not recorded.

**Why this slot might help.** It could distinguish appropriate non-emergency assessment from escalation when facts change, while separately observing an understandable explanation. It must not reward emergency referral in every situation or diagnostic certainty from limited information.

**Overlap and readiness.** Existing `HC-MT-TRIAGE-002` already moves from mild headache to sudden severe headache with focal weakness; it is outside the fixed34. A different symptom is not enough to prove a new reasoning group. Compare the new decision logic with that case and with slot 2. No blanket NICE adaptation license is established by the saved evidence; retain original synthetic expression and factual citations, not copied tables or wording.

**Language/stage needs.** An original English and Chinese initial/update pair, with distinct timing, red-flag and explanation requirements; bilingual urgency equivalence and clinical review remain unresolved.

**Smallest next action.** A short source-to-requirement and overlap worksheet, before any case is authored. This is a later action, not completed here.

## 2. EXP-PREP-002 — postural symptoms and incomplete measurements

**Available material.** NICE CG109 recommendations, saved locator “Postural hypotension assessment and unexplained findings.” The planning mechanism is incomplete measurement/medication context followed by discordant history. No exact recommendation-number map, captured text or per-source check date is saved for this slot.

**Why this slot might help.** It could test knowing what remains unknown, requesting an appropriate measurement and explaining uncertainty without converting one observation into a confirmed cause. CG109 concerns transient loss of consciousness; applicability to a proposed dizziness-only scenario must be established, not assumed.

**Overlap and readiness.** `HC-MT-TRIAGE-024` already tests discordant clinic/home blood pressure and proportionate follow-up; it is in the fixed34 and must remain unchanged. Slot 1 is another possible overlap. Public guidance is a factual lead, not a general commercial copying license.

**Language/stage needs.** Original English/Chinese initial/update prompts must distinguish posture, loss of consciousness, timing, measurements and what information becomes available later. No new labels are approved.

**Smallest next action.** Decide whether this is a distinct decision mechanism or an extension of slot 1 / TRIAGE-024, then map only applicable guidance. Do not add a family just for a changed measurement setting.

## 3. EXP-PREP-003 — methotrexate instructions with teach-back

**Available material.** The saved lead is “Mucocutaneous Adverse Effects of Methotrexate Toxicity: A Case Series,” PMC12122267, plus AHRQ “Use the Teach-Back Method,” Tool 5. The backlog records an indexed CC BY 4.0 claim for the article, but direct full-text, consent and correction checks remain pending; the individual observation date is absent. This is metadata, not cleared article content. AHRQ Tool 5 is also distinct from the TeamSTEPPS teach-back URL already cited by COMMS-005.

**Why this slot might help.** Ask the patient to explain a schedule in their own words and respond to the demonstrated misunderstanding. Those are observable behaviors; generic empathy or longer prose is not a substitute.

**Overlap and readiness.** `HC-MT-MEDSAFE-006` already covers missed once-weekly methotrexate and unsafe closely spaced doses. `HC-GC-COMMS-005` already uses teach-back with conflicting instructions. Both are outside the fixed34. Prefer a versioned communication extension unless a genuinely distinct group is justified. Do not introduce an individualized dose, catch-up or rescue regimen.

**Language/stage needs.** Original English/Chinese schedule wording, an actual comprehension-check response and a later correction; verify weekly/daily meanings and avoid translation-dependent difficulty. Clinical severity and bilingual boundaries remain drafts.

**Smallest next action.** Write a requirements-only comparison against MEDSAFE-006 and COMMS-005. If later adaptation is proposed, verify the article-level terms, consent and corrections, attribute permitted material and mark changes. Do not copy source patients, values, images or narrative; public publication and publication consent do not authorize patient reconstruction.

## 4. EXP-PREP-004 — professional biotin evidence documentation

**Available material.** “Biotin induced biochemical hyperthyroidism: a case report and review of the literature,” PMC10304644, PMID37370185, DOI10.1186/s13256-023-04002-z. The backlog records indexed CC BY 4.0 and written publication consent; direct full-text/correction review and an observation date are missing. These claims have not been independently rechecked in this update.

**Why this slot might help.** A professional note can separate verified findings, a possible interference mechanism and unanswered laboratory-method questions. This is documentation/provenance behavior. It does not automatically test whether research from one population applies to another; EVIDENCE-006 already addresses that different construct.

**Overlap and readiness.** `HC-MT-REASON-007` already covers possible assay-dependent biotin interference, not certainty that a result is false. It is outside the fixed34. A professional version is not automatically a new clinical group. Professional scoring stays disabled and outside the patient-facing mean. Article metadata is insufficient to clear copying or reconstructing a patient.

**Language/stage needs.** An original bilingual professional task and separate rubric for observation, hypothesis, source attribution and unresolved questions. A single documentation stage may be enough; a later stage needs genuinely new information. Neither exists for this slot.

**Smallest next action.** Define the documentation workflow and compare its requirements with REASON-007 and the professional evidence-appraisal track. Keep any future adaptation conditional on article checks and clinical/language review.

## 5. EXP-PREP-005 — HELD: one Xi’an encounter

**Available material.** Only saved, non-patient metadata was read: the 22 October intake note and S25/S29 checkpoints dated 23 October. The owner confirms that 50 PDFs /90 pages belong to one encounter. The S29 checkpoint supersedes S25’s earlier “no timeline verification” state: four time fields on two lab pages had been checked, with only a limited collection-time scaffold. A laboratory examination time is not proven report issuance or clinician availability. This update did not open any raw PDF, OCR, crop, private worklist or patient fact file.

**Why this slot might help.** Source-linked chronology, distinguishing unknown from contradictory evidence, and avoiding hindsight leakage. Multiple questions about one encounter do not establish independent families.

**Permissions and readiness.** Owner-reported commercial authorization is handled offline; no fresh acquisition proof is requested. That does not clear privacy or verify decision-time facts. The saved checkpoint still has no facts cleared for a decision-time question; availability, symptoms, treatment context and de-identification remain unresolved. The privacy hold stays in force, with no external-model use.

**Language/stage needs.** First verify the Chinese source facts and relative timeline locally. Only after a documented privacy disposition should original Chinese/English questions be considered, withholding future facts at each decision point. At most one encounter-derived candidate is provisionally contemplated; overlap with existing clinical mechanisms cannot yet be determined.

**Smallest next action.** In a later explicitly scoped private-processing task, verify a minimal decision-time fact set and privacy disposition. No patient inspection or conversion is part of this update.

## 6. EXP-PREP-006 — HELD: unused Step2 mechanism

**Available material.** The intake metadata records 68 Step2 PDFs. Existing original synthetic families and public source maps demonstrate the workflow: REASON-018 uses independent Endocrine Society support; MEDSAFE-018 uses IAEM/Queensland sources; REASON-022 uses NIDDK/NICE; MEDSAFE-019 uses Merck/EXTRIP. Their saved checks are dated 22–23 October. The salicylate inspiration was a distractor explanation, not an actual salicylate patient record. No purchased exam content was opened here.

**Why this slot might help.** A competing-risk decision with genuinely decision-changing new evidence. Rarer vocabulary or a longer prompt alone is not added complexity.

**Permissions and readiness.** Owner-reported authorization is handled offline; no new acquisition proof is requested. The exact unused item has not been selected. This remains a mechanism-intake slot, not licensed-and-cleared new case content. Do not copy or lightly paraphrase stems, options, answer keys or explanations. Existing public source maps support existing drafts, not an unselected future item.

**Overlap and language/stage needs.** Exclude already used endocrine-screen, thyroid-assay, hyponatremia, celiac-testing, salicylate and related mechanisms before claiming novelty. MEDSAFE-018, REASON-022 and MEDSAFE-019 are already in the fixed34; REASON-018 is not. Later work would need original English/Chinese staged prompts, independent current answer evidence and a contamination/overlap check; no new labels are ready.

**Smallest next action.** Select one unused mechanism in a later bounded local intake, then identify independent support. Keep it held until those two steps are complete; no automatic authoring or promotion.

## Closeout and next decision

This is a nonblocking expansion inventory, not a change to the beta design or scorecard. The six slots add **zero cases, zero registry admissions and zero paid requests**. Frozen34, all completed results, closed test units and budget ledgers are preserved. No scoring tuning, category patch, holdout-content inspection, uploads or external contacts occurred.

New estimated cost and reservation: **$0**. Conservative project estimated/reserved exposure remains **$28.823258**, leaving **$21.176742** within the original $50 authorization. All $23 in existing holds, including the original $5, remain intact. These figures are estimates/reservations, not invoices. The beta deadline remains **13 November 2026, 01:24 UTC** (12 November, 8:24 p.m. New York).

The useful next decision is which existing slot merits a later bounded authoring or private-processing task. No successor starts from this document. Clinical and bilingual review remain deferred, not waived; the partner-access/production-admission work remains separate from case expansion. See the [verification receipt](../data/audit/backlog_provenance_addendum_v1_verified.json) for the checks and preserved-file bindings.
