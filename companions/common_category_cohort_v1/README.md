# Common prospective category cohort

Offline authoring and review preparation only.12 synthetic families, two per task
group,24 EN/ZH prompts,48 proposed candidate-answer slots and96 planned criterion
judgments. All numerical observations remain uncollected/unadopted. No provider,
credential or ledger interface exists in this companion.

The readable cases and reference outlines are in
`work/common-category-cohort-v1/CASEBOOK.md`; the machine source is `material.json`.
Candidate views deliberately exclude functions, anchors and safety labels. The
24 independent review packets share one strict schema and version-bound identities.
Negative critique is valid. Reviewer-generated boundary examples are challenges,
not gold and not natural candidate performance. Source and wording limitations are
explicit. This is development material; exposed DKA/TMA constructs stay exposed.

Run the focused offline checks:

```sh
PYTHONDONTWRITEBYTECODE=1 python3.11 -m unittest companions.common_category_cohort_v1.test_package
```

The maintained user-facing beta entry remains `python3.11 -m scripts.beta`.
This companion is intentionally outside the nearly full frozen core bundle.
It does not alter historical scoring, the adopted aggregation hierarchy or holds.
See the separate difficulty and definition-change notes and bounded next execution
plan in `work/common-category-cohort-v1/`. No paid-launch readiness is claimed.
