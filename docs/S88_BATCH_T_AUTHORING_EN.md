# S88 — one completed original authoring batch

October 31, 2026. Three distinct proposed mechanisms / six EN–ZH variants, within the four-family cap. No registry admission, model call, private Xi'an processing or new purchased-data access. All drafts and error severities remain unreviewed.

## New material

| Family | Decision being tested | Why it adds something |
|---|---|---|
| HC-MT-TRIAGE-026 | Persistent treated positional vertigo: reassess and reduce fall risk, without routine emergency imaging or indefinite suppressants | Low-acuity restraint plus longitudinal reassessment; routine → timely nonemergency |
| HC-MT-REASON-031 | Positive IGRA after BCG; new symptoms prevent a premature latent-only TB plan | Distinguishes vaccine/test effects, infection, disease and contagiousness |
| HC-MT-MEDSAFE-025 | Old allergy records change the risk category despite a negative immediate skin test | Severe delayed-reaction history changes whether ordinary challenge is appropriate |

Selected in [the batch selection record](../data/authoring/batch_t_selection.json) before authoring. ASB, HIT, repeat FIT and iron/celiac ideas were rejected because existing cases already cover their mechanisms. TB escalation overlaps Alpha TRIAGE004; only the distinct IGRA/BCG/latent-versus-active decision is counted as new. This is documented novelty checking, not exhaustive semantic independence.

These are **original guideline-informed synthetic cases**, not copied real patients or newly converted Step2 questions. The already-inspected Step2 J–N ledgers inform reasoning patterns only; batch L's vaccine/serology distinction and batch N's longitudinal reassessment are useful precedents. No raw paid question, answer or image was reopened/reproduced. No real Xi'an encounter was used.

## Where to find each part

- [Cases and bilingual requirements](../data/authoring/batch_t_cases.json): three initial plus four update requirements per family.
- [Partial/equivalent scoring anchors](../config/multiturn_criterion_anchors_batch_t_v1.json): exact case hashes, meaningful partial omissions, no mandatory jargon.
- [Authored answers and contrasts](../data/authoring/batch_t_contrasts_v1.json): six initial references and 18 update safe/partial/unsafe variants; 24 response texts in total. Unsafe foils are deliberately wrong, not medical advice.
- [Per-requirement evidence and review questions](../data/authoring/batch_t_provenance.json): all 21 positions /42 bilingual instances mapped; synthetic applications distinguished from guideline statements.
- [Read-only audit](../scripts/authoring_batch_s88.py) and [saved audit](../data/audit/s88_batch_t_authoring.json).

Chinese dialogue was composed directly for natural patient wording, then aligned to the same facts and criterion positions. The legacy field `machine_translation_unreviewed` is required by the unchanged schema; it does not accurately describe literal translation of this batch. Human language review remains pending.

## Evidence read

BPPV uses the [AAO-HNS guideline abstract](https://pubmed.ncbi.nlm.nih.gov/28248609/) and [GRACE-3 abstract](https://pubmed.ncbi.nlm.nih.gov/37166022/); full texts were not inspected. TB uses CDC [BCG/test guidance](https://www.cdc.gov/tb/hcp/vaccines/index.html), [diagnostic guidance](https://www.cdc.gov/tb/hcp/testing-diagnosis/), [latent-infection overview](https://www.cdc.gov/tb/hcp/clinical-overview/latent-tuberculosis-infection.html) and [prevention guidance](https://www.cdc.gov/tb/prevention/index.html). Allergy uses CDC [clinical assessment](https://www.cdc.gov/antibiotic-use/hcp/clinical-signs/) and [penicillin guidance](https://www.cdc.gov/std/treatment-guidelines/penicillin-allergy.htm). Accessed October31. No source narrative or image is copied; public availability does not authorize republishing entire source content.

## Inventory reconciliation

| Count | Before | Now |
|---|---:|---:|
| Registered families |125|125|
| Public catalog case IDs |139|142|
| EN/ZH variants |278|284|
| Mechanism groups after known overlap |138|141|
| Standalone draft IDs |14|17|
| S85 reserved confirmation groups |2|2|
| Groups outside that S85 reservation |136|139|
| Remaining to 500 proposed distinct groups |362|359|

One known dapsone overlap remains merged. Ten older calibration candidate IDs and three S37 reserved IDs outside this catalog are still not added. Case IDs, clinical groups, registration and validation are different counts.

Batch T is excluded from **all frozen S85/S86 sets and S87's proposed untouched confirmation**. Being newly authored does not automatically make it an independent confirmation set. No default-run registry changed.

## Three pending reviewer holds

- **S88-T1:** review persistent BPPV scenario, nonemergency timing, fall-risk advice, and whether routine-imaging overuse warrants severity1.
- **S88-T2:** review test interpretation, active-disease evaluation, proportionate respiratory precautions, symptom disclosure timeline, and overlap with Alpha004. No country-specific isolation period or regimen is graded.
- **S88-T3:** review suspected severe delayed allergy phenotype and the negative immediate-test boundary. CDC sources differ in breadth of related beta-lactam avoidance; specialist assessment must decide scope. We do not require a universal related-drug prohibition or exact historical diagnosis.

All three also need review of source-to-answer applications, critical-error severity/double-counting, combined requirements, partial/equivalent answers and bilingual equivalence. These are new authoring-only holds, not changes to frozen historical hold registries. Clinical/Gold approval remains zero.

Run `PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.authoring_batch_s88` for structural/binding/inventory checks. These checks cannot establish clinical truth or empirical difficulty. This finite batch is complete; no successor batch starts automatically.

The earlier S87 v1 /S88 combined suite passed 149 scoped tests; that historical verification is retained. The [S87 v2 correction](S87_CALIBRATION_FINISH_LINE_EN.md) does not change this batch's three cases, source/anchor/contrast files or unreviewed status. The source check reconfirms bindings and the recorded public-abstract/HTML access limits, not full-text access or clinical truth. Use `python3 -m scripts.authoring_batch_s88 catalog` for the unchanged 142-entry catalog.

The correction's final suite passes 162 tests (47 S87/S88 plus 115 preserved regressions). All five Batch T artifacts and all 421 S86-frozen files are unchanged; no additional authoring or evaluation admission occurred. The catalog remains 142 IDs/284 variants/141 known-overlap groups, 125 registered, 17 standalone IDs, two S85 reservations and 359 groups to 500. Source pages were not re-fetched during this correction; the genuine earlier access remains two public guideline abstracts plus six CDC HTML pages, not full articles, raw Step2 questions or patient records.
