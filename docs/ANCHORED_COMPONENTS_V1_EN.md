# Offline evidence-to-anchor evaluator

November 10, 2026. Usable local implementation, **experimental and not adopted**.

The evaluator accepts a **new answer plus cited reviewer observations** and applies two existing five-level ordinal rubrics. It does not ask a model, infer meaning from keywords, or rewrite any saved benchmark score.

Supported criteria:

- `HC-MT-MEDSAFE-019/update/2`: the existing misleading-trend synthesis criterion.
- `HC-MT-TRIAGE-019/initial/1`: the existing diagnostic-uncertainty/history criterion.

The original anchors, acceptable equivalents, bilingual case context and source hashes travel with the input. The saved final assistant answer is excluded. An update retains its existing preceding conversation as context. These are exposed development cases, **not fresh confirmation**.

## Try the small example

Run from the project root. These commands create only a local, authored review input and print the result; no provider calls:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.anchored_components_v1 example --language en > /tmp/clinreason-anchor-example-en.json
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.anchored_components_v1 grade --input /tmp/clinreason-anchor-example-en.json
```

Use `--language zh-Hans` for the independently worded Chinese example. Both demonstrate the same supplied observations: the answer rejects reassurance from the falling concentration and links two worsening domains, but omits the kidney-domain connection. The existing rubric yields **ordinal level 3**, not 75/100, not a category score and not a claim that the entire answer is safe. The example review is authored, not clinical gold.

## Review a new answer

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.anchored_components_v1 template --criterion HC-MT-TRIAGE-019/initial/1 --language en --answer-file /absolute/path/new-answer.txt --reviewer reviewer-01 --reviewer-kind human > /tmp/clinreason-new-review.json
```

Read the embedded context and original acceptable equivalents. Fill the review before running `grade --input /tmp/clinreason-new-review.json`:

1. Record who reviewed it (`human`, `model` or `author` is provenance, not proof of correctness).
2. Review the whole answer and the context/equivalents. Do not demand that an answer repeat already-known facts, use exact terms, or be verbose. If the proposed anchor tightens an original equivalent or does not fit the context, set `boundary_concern`; do not force a grade.
3. For each feature choose `supported`, `opposed`, `not_observed`, `unclear`, `conflicting` or `not_reviewed`. A domain in the medication criterion must be **connected to the trend interpretation**, not merely mentioned.
4. Supply exact nonempty quotations with `start`/`end` Unicode-codepoint offsets and `stance` (`support`, `oppose`, `unclear`). `conflicting` needs both support and opposition. For `unclear`, supply an explicit `possible_states` list of at least two alternatives; other states require `[]`. Include opposition/conflict when genuinely possible: the program must not silently treat those possibilities as omission. `not_observed` requires a complete review and no quotation; an omitted annotation stays unreviewed.
5. Mark applicability `applicable` only when settled. There is no N/A mechanism for shrinking the denominator.

The code checks identities, hashes, source/context consistency, citation ranges and state coherence. **It cannot verify that a citation means what the reviewer says.** A model's evidence interpretation is still a model judgment. Clinical and bilingual signoff remain outstanding.

Python API:

```python
from benchmark.partner_beta import anchored_components_v1 as anchors
item = anchors.template(anchors.MEDSAFE, "en", new_answer_text)
item["review"] = anchors.review_template(item, "reviewer-01", "human")
# Complete the cited semantic review here.
result = anchors.evaluate(item)
```

## Result behavior

The main proposition matters, not just the number of components. Explicit contradictions are not automatically treated as omissions. When evidence is ambiguous, the evaluator enumerates the Cartesian combinations of the reviewer's per-feature alternatives and preserves the resulting possibility set (for example `{0, 4}`) as well as its bounds. These are not probabilities or clinically verified possibilities. If dependencies between ambiguous features cannot be represented this way, record a boundary concern rather than claim false precision. It never averages the levels. When every allowed interpretation reaches the same ordinal bin, that bin is returned while the uncertain features remain visible.

Missing answer, incomplete capture, absent review, incomplete review, unreviewed component, unresolved applicability, conflicting evidence and an uncovered anchor boundary are different states. None becomes a zero. A genuine reviewed omission can produce level 0. Malformed/forged inputs are rejected, not converted into missing records or zero scores. The CLI prints JSON only on success and exits 2 for invalid input.

`canonical_score` and `category_score` are always null. The result retains a source/input hash and reviewer provenance. Safety assessment, critical errors, conversation-level scoring, aggregation and production semantic judging are outside this criterion evaluator. **Do not feed ordinal levels into the existing 0–100 scorer or claim production dimension scores.**

## What remains unchanged / what is next

Existing missing-score inventory, fixed denominators, reason tracing, intervals and headline withholding already work. Saved overall and clinical-topic scores remain exactly as recorded. The historical Gemini update exclusion is still missing; the affected overall/triage headlines are not unblocked by this work. Clinical topics and quality dimensions remain distinct.

This delivers an executable offline grading path, not a new reporting panel or paid experiment. Additional semantic validation and defensible coverage are still needed before broader adoption. There is no partner-API dependency or immediate user decision for using this local tool.

No paid calls, reservations, releases or historical mutations. Current project exposure remains **$41.923258 estimated/reserved; $8.076742 remaining** under the $50 cap. The full $2 closed-probe hold remains, including its $0.469206 unknown child reservation; do not count the child twice. A1 stays UNKNOWN, and no closed request was resent. These are conservative monitoring amounts, not invoices.

Verification: `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_anchored_components_v1 -v`. Tests cover the external-file CLI, both languages, every definite anchor combination, uncertainty, conflicts, missingness, source/evidence tampering and read-only/no-network behavior. See the saved verification record for the executed result.
