# Find cases and prepare the next expansion batch

The S88 public draft inventory contains **142 case IDs /284 language variants**, representing **141 clinical groups after known overlap**. Registered development is still 125/250; 17 IDs are standalone drafts. Two S85 groups remain reserved, leaving 139 groups outside that reservation. [Batch T](S88_BATCH_T_AUTHORING_EN.md) adds three original bilingual authoring-only groups, excluded from all frozen sets and proposed S87 confirmation. This is not exhaustive semantic deduplication or clinical approval. Private Xi’an records and default-registry changes are excluded.

## Find a case and its answer labels

Run these commands from the project directory:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.authoring_batch_s88 catalog
```

The output lists case IDs, known groups, registration, files, languages, case hashes and answer-label paths. S85's frozen catalog remains139/278; the older authoring catalog remains135/270. [Registry configuration](../config/benchmark.json) still controls the unchanged125 registered families.

| Track | Families | Where the expected answer lives |
|---|---:|---|
| Alpha single turn | 32 registered | `reference_answer`, `critical_requirements` and `critical_errors` inside each JSONL case |
| Patient multi-turn | 51 registered | Each turn's `critical_requirements` and `critical_errors`; a scoring experiment must also select and freeze the corresponding exact-case anchors |
| Professional | 42 registered | Each language variant's `reference_elements` and `critical_errors`; professional scoring remains disabled |
| Standalone O, P, Q and R | 10 unregistered | Separate cases, anchors, reference examples and source mappings linked below |
| Standalone S | 4 case IDs, 3 new groups | [Cases](../data/authoring/batch_s_cases.json), [anchors](../config/multiturn_criterion_anchors_batch_s_v1.json), [references](../data/authoring/batch_s_contrasts_v1.json), [source maps](../data/authoring/batch_s_provenance.json); two groups reserved |
| Standalone T | 3 IDs /3 new proposed groups | [Cases](../data/authoring/batch_t_cases.json), [anchors](../config/multiturn_criterion_anchors_batch_t_v1.json), [references](../data/authoring/batch_t_contrasts_v1.json), [sources](../data/authoring/batch_t_provenance.json); excluded from frozen/confirmation sets |

[Batch O](BATCH_O_STANDALONE_EN.md) covers competing fluid/renal concerns and nutrition-related electrolyte changes. [Batch P](S54_LIVE_ADMISSION_AND_BATCH_P_EN.md#new-cases-and-answer-labels) covers unreliable platelet measurements and discordant clinic/home blood-pressure readings. Their labels are author drafts, not clinically approved answers. Neither is silently added to the current scoring panel.

## Next expansion work

The target remains **500 distinct groups**, with **359 remaining** under this known-overlap count. Translations and controlled responses do not add families. Batch T is complete; no successor starts automatically. [S87 v2](S87_CALIBRATION_FINISH_LINE_EN.md) keeps S86 as the next proposed diagnostic and retains 60 families only as an unapproved later sizing example. It does not authorize case preparation, reuse of these drafts in confirmation, or spending.

[S64 / Batch R](S64_DEVELOPMENT_CALIBRATION_EN.md) adds two source-backed drafts: sodium assay artifact with ongoing lipid risk and suspected ACE-inhibitor bowel angioedema with a rechallenge boundary. [Cases](../data/authoring/batch_r_cases.json), [anchors](../config/multiturn_criterion_anchors_batch_r_v1.json), [reference contrasts](../data/authoring/batch_r_contrasts_v1.json) and [provenance](../data/authoring/batch_r_provenance.json) live outside historical experiment scans. H153/H154 remain open. Run `python3 -m scripts.audit_batch_r` for structural checks; no model score or measured difficulty follows.

[Batch Q](S59_BATCH_Q_CASE_EXPANSION_EN.md) added the four planned source-backed reasoning problems. S60/S61 bound and rehearsed the eight O/P/Q families; the separately approved S62 run is now closed and documented in [S63](S63_STANDALONE_PILOT_RESULTS_EN.md). It produced 39 complete first scores and six complete repeats, with output-limit and evidence-format failures retained. None of this registers the drafts or adds families. Continue expansion independently. Use the readout to prioritize source-to-requirement questions, not to alter measured cases or manufacture difficulty. Favor competing explanations, changes over time, treatment trade-offs and decision-changing evidence. Avoid giving the intended conclusion away in the patient's question; include appropriate restraint so “always escalate” is not a shortcut.

For each new family, deliver an original bilingual conversation, stage-specific expected behaviors, acceptable alternatives, proposed critical errors, reference answers with controlled omissions, and a source-to-requirement map. Published actual cases can supply mechanisms and decision sequences; they do not automatically validate the synthetic answer key. Record source limits and unresolved clinical or language questions when authoring, and keep patient identifiers and source images out of public drafts.

Before a new batch is used in an experiment, check identity and source overlap with development and reserved sets, verify case-to-label hashes, and freeze its own inputs. Do not alter the completed panel or fit labels to produce lower-tier 60–70, average around 80 or premium around 90. Those remain diagnostic aspirations. Expert clinical and bilingual review stays deferred, not waived.

The catalog's structural tests cover counts, duplicate IDs/files, paired languages and public-path boundaries. It does not assess medical correctness, measured difficulty or release readiness.

## Completed four-family expansion

[S59 / Batch Q](S59_BATCH_Q_CASE_EXPANSION_EN.md) adds IV-iron-associated phosphate depletion, an inflammatory postoperative wound/infection differential, uncertain hypercalcemia before surgery, and new bleeding despite immediate mixing correction. It delivers eight bilingual conversations, 28 mapped requirement positions, eight initial references and 24 strong/partial/unsafe update examples.

The two leads previously listed here are now complete draft packages alongside two additional public-report-inspired mechanisms. [Cases](../data/multiturn/batch_q_cases.json), [anchors](../config/multiturn_criterion_anchors_batch_q_v1.json), [reference answers](../data/multiturn/batch_q_contrasts_v1.json) and [source mappings](../data/multiturn/batch_q_provenance.json) remain separate from the default registry. H149–H152 track expert questions. No new score or demonstrated difficulty is claimed.

`python3 -m scripts.audit_batch_q` checks structural/source bindings and visible report-identifier overlap with public development and reserved cases. Manual related-family grouping remains necessary. S60 selected the S52-derived O revision, whereas this catalog points to the original authoring files; neither counts as a new family. S62's settings, gates and single-use approval governed only its now-closed execution. Neither S58 nor S62 can be reopened using these drafts or an unused allowance.
