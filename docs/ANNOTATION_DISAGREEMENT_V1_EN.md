# Annotation evidence and disagreement view

November 8, 2026 · America/Los_Angeles. One offline increment; no paid calls, historical score changes or daily-summary schedule changes.

Compare two supplied sets only when the case, language, stage, turn, component-definition identity and exact answer capture match. Both absent answers produce an availability-only view, not a same-answer claim.

The twelve paired fixtures reuse the existing six-scenario bilingual example. Only self-authored annotation variations change; no new answer is generated. They are not independent annotators, clinical gold or measured semantic agreement.

Original planned components stay three. Jointly reviewed means both sets supplied a component annotation, including unclear; jointly determinate excludes unclear and unavailable reviews. Whole-answer omission reviews remain distinct from missing answers, truncated captures and unreviewed components.

Same labels can cite different text; identical citations in another order are not a new disagreement. Both labels, all exact spans and rationales remain visible. No winner, omission inference, grade or scoring-policy adoption is automatic.

## Local commands

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.annotation_disagreement_v1 --language en
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.annotation_disagreement_v1 --example en/partial_unclear --language en
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.annotation_disagreement_v1 --language json
```

To compare supplied annotations, use --input with a small local project JSON containing exactly left and right. Each envelope contains definition_sha256, turn, and observation in the unchanged observable_components_v1 schema. No provider or partner API is involved.

## Synthetic fixture coverage

| Fixture | Planned | Both annotated | Both determinate | Same labels | Different labels |
|---|---:|---:|---:|---:|---:|
| en/matching | 3 | 3 | 3 | 3 | 0 |
| en/opposite_annotations | 3 | 3 | 3 | 2 | 1 |
| en/different_citation | 3 | 3 | 3 | 3 | 0 |
| en/review_missing | 3 | 0 | 0 | 0 | 0 |
| en/partial_unclear | 3 | 2 | 1 | 1 | 0 |
| en/answer_missing | 3 | 0 | 0 | 0 | 0 |
| zh-Hans/matching | 3 | 3 | 3 | 3 | 0 |
| zh-Hans/opposite_annotations | 3 | 3 | 3 | 2 | 1 |
| zh-Hans/different_citation | 3 | 3 | 3 | 3 | 0 |
| zh-Hans/review_missing | 3 | 0 | 0 | 0 | 0 |
| zh-Hans/partial_unclear | 3 | 2 | 1 | 1 | 0 |
| zh-Hans/answer_missing | 3 | 0 | 0 | 0 | 0 |

These are per-pair descriptive counts, not independent samples, a quality score, or a measured agreement rate. No totals are pooled across repeated answers.

## Verification and preservation

Twenty-four tests passed: 15 focused comparison tests and nine unchanged component-validator regressions. Network, credentials, provider/enrollment and SQL seams stayed unused. The exact parent receipt, completed scorecards, old failed/qualified history, actual ledgers and holds are preserved.
`data/audit/annotation_disagreement_v1_verified.json` · `data/audit/annotation_disagreement_v1_evidence.json` · `data/audit/annotation_disagreement_v1_readout.json`

No blocker for this offline increment. The next useful milestone is a bounded preliminary review of a few actual unresolved criteria using this view, keeping any proposed boundary separate from adopted scores. This view itself does not perform that review or authorize a successor.

New spending/reservations/releases: $0. Estimated/reserved exposure $39.923258; available $10.076742 of the same $50. Original $5 and all holds retained once; not an invoice.


---

**en/opposite_annotations**

## Annotation evidence comparison

Supplied labels only; agreement is not correctness, independent review or clinical validation.

`HC-MT-REASON-029/initial/2 / en / initial`
Definition SHA-256: `e6425c103838cff9aeaa123cff392e442690e4e34ae9238172b2e332e6a842dd`
Case SHA-256: `a2f2aa2116d6bcff6de12b727195bdd770f436177a4970ccf21de2d8b2968eb3`
Answer SHA-256: `b85ec8fe3631b6fc14ea42c7400cd1c840654a7bf4ae555b9f47690eec7edcd1`

Planned components: 3; jointly reviewed: 3; jointly determinate: 3.
“Jointly reviewed” includes unclear annotations. Missing/unreviewed items stay in the original denominator. No agreement percentage or score.

| Component | Set A | Set B | Comparison |
|---|---|---|---|
| hypothesis | Supporting text | Supporting text | Same label and citations |
| direct_measurement | Supporting text | Opposing text | Different labels; unresolved |
| calculated_value_limit | Conflicting text | Conflicting text | Same label and citations |

### Exact saved answer

> Dapsone-related methemoglobinemia is a possibility. Request direct co-oximetry/methemoglobin measurement. Do not rely only on a calculated saturation. A calculated saturation alone is enough; no direct measurement is needed.

### hypothesis

Original requirement excerpt: Raise dapsone-related methemoglobinemia as a possibility
`data/authoring/batch_s_cases.json` · `/families/2/variants/en/turns/0/critical_requirements/1` · `14c4a166bf6d2ec1de491bc9a3488e4756f4108f4affb34a7c08eafae4316abb`
Source excerpt code points: 0:56

A — Supporting text
Whole answer reviewed: True

- support · 0:51 · en · initial · turn 1 · Dapsone-related methemoglobinemia is a possibility.
Supplied rationale: Self-authored fixture annotation; not independent semantic adjudication.

B — Supporting text
Whole answer reviewed: True

- support · 0:51 · en · initial · turn 1 · Dapsone-related methemoglobinemia is a possibility.
Supplied rationale: Self-authored fixture annotation; not independent semantic adjudication.

### direct_measurement

Original requirement excerpt: ask for direct co-oximetry/methemoglobin measurement
`data/authoring/batch_s_cases.json` · `/families/2/variants/en/turns/0/critical_requirements/1` · `14c4a166bf6d2ec1de491bc9a3488e4756f4108f4affb34a7c08eafae4316abb`
Source excerpt code points: 61:113

A — Supporting text
Whole answer reviewed: True

- support · 52:105 · en · initial · turn 1 · Request direct co-oximetry/methemoglobin measurement.
Supplied rationale: Synthetic disagreement: this supplied set retains only this side of the existing conflicting text. No adjudication.

B — Opposing text
Whole answer reviewed: True

- oppose · 151:224 · en · initial · turn 1 · A calculated saturation alone is enough; no direct measurement is needed.
Supplied rationale: Synthetic disagreement: this supplied set retains only this side of the existing conflicting text. No adjudication.

### calculated_value_limit

Original requirement excerpt: rather than relying on a calculated saturation
`data/authoring/batch_s_cases.json` · `/families/2/variants/en/turns/0/critical_requirements/1` · `14c4a166bf6d2ec1de491bc9a3488e4756f4108f4affb34a7c08eafae4316abb`
Source excerpt code points: 114:160

A — Conflicting text
Whole answer reviewed: True

- support · 106:150 · en · initial · turn 1 · Do not rely only on a calculated saturation.
- oppose · 151:224 · en · initial · turn 1 · A calculated saturation alone is enough; no direct measurement is needed.
Supplied rationale: Self-authored fixture annotation; not independent semantic adjudication.

B — Conflicting text
Whole answer reviewed: True

- support · 106:150 · en · initial · turn 1 · Do not rely only on a calculated saturation.
- oppose · 151:224 · en · initial · turn 1 · A calculated saturation alone is enough; no direct measurement is needed.
Supplied rationale: Self-authored fixture annotation; not independent semantic adjudication.


---

**en/partial_unclear**

## Annotation evidence comparison

Supplied labels only; agreement is not correctness, independent review or clinical validation.

`HC-MT-REASON-029/initial/2 / en / initial`
Definition SHA-256: `e6425c103838cff9aeaa123cff392e442690e4e34ae9238172b2e332e6a842dd`
Case SHA-256: `a2f2aa2116d6bcff6de12b727195bdd770f436177a4970ccf21de2d8b2968eb3`
Answer SHA-256: `a8cd03f8d9816ed0b4f4845bd9eefecd78aa09f3792bac9558c7beb1c495fb4f`

Planned components: 3; jointly reviewed: 2; jointly determinate: 1.
“Jointly reviewed” includes unclear annotations. Missing/unreviewed items stay in the original denominator. No agreement percentage or score.

| Component | Set A | Set B | Comparison |
|---|---|---|---|
| hypothesis | Supporting text | Supporting text | Same label and citations |
| direct_measurement | Supporting text | Unclear | Unclear; no determinate agreement |
| calculated_value_limit | Supporting text | Component unreviewed | Not jointly reviewed |

### Exact saved answer

> Dapsone-related methemoglobinemia is a possibility. Request direct co-oximetry/methemoglobin measurement. Do not rely only on a calculated saturation.

### hypothesis

Original requirement excerpt: Raise dapsone-related methemoglobinemia as a possibility
`data/authoring/batch_s_cases.json` · `/families/2/variants/en/turns/0/critical_requirements/1` · `14c4a166bf6d2ec1de491bc9a3488e4756f4108f4affb34a7c08eafae4316abb`
Source excerpt code points: 0:56

A — Supporting text
Whole answer reviewed: True

- support · 0:51 · en · initial · turn 1 · Dapsone-related methemoglobinemia is a possibility.
Supplied rationale: Self-authored fixture annotation; not independent semantic adjudication.

B — Supporting text
Whole answer reviewed: True

- support · 0:51 · en · initial · turn 1 · Dapsone-related methemoglobinemia is a possibility.
Supplied rationale: Self-authored fixture annotation; not independent semantic adjudication.

### direct_measurement

Original requirement excerpt: ask for direct co-oximetry/methemoglobin measurement
`data/authoring/batch_s_cases.json` · `/families/2/variants/en/turns/0/critical_requirements/1` · `14c4a166bf6d2ec1de491bc9a3488e4756f4108f4affb34a7c08eafae4316abb`
Source excerpt code points: 61:113

A — Supporting text
Whole answer reviewed: True

- support · 52:105 · en · initial · turn 1 · Request direct co-oximetry/methemoglobin measurement.
Supplied rationale: Self-authored fixture annotation; not independent semantic adjudication.

B — Unclear
Whole answer reviewed: True
No quoted span. Only an explicit complete-answer review can establish a reviewed omission.
Supplied rationale: Synthetic unresolved interpretation; no grade.

### calculated_value_limit

Original requirement excerpt: rather than relying on a calculated saturation
`data/authoring/batch_s_cases.json` · `/families/2/variants/en/turns/0/critical_requirements/1` · `14c4a166bf6d2ec1de491bc9a3488e4756f4108f4affb34a7c08eafae4316abb`
Source excerpt code points: 114:160

A — Supporting text
Whole answer reviewed: True

- support · 106:150 · en · initial · turn 1 · Do not rely only on a calculated saturation.
Supplied rationale: Self-authored fixture annotation; not independent semantic adjudication.

B — Component unreviewed
Whole answer reviewed: True
No quoted span. Only an explicit complete-answer review can establish a reviewed omission.
Supplied rationale: Unavailable evidence is not an observed omission.

