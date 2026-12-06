# One offline route for complete and incomplete benchmark results

The saved complete Gemini-primary-v2 run and isolated failure examples now use
the same public reporting entry point. This is an engineering integration, not a
new clinical calibration or an adopted missing-score policy.

## Run it locally

From `/Users/guanyunhe/Documents/ChatGPT/ClinReason`:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partial_outcomes_v1 saved
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partial_outcomes_v1 saved --detail
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partial_outcomes_v1 rehearse
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partial_outcomes_v1 verify
```

These commands only read local evidence or create in-memory mechanical fixtures.
They do not call a model, read an API key, open a ledger, resume a run or save over
an existing artifact. Output is JSON. `--detail` adds per-request states,
per-conversation results, criterion provenance and safety/review observations.
The measured adapter currently admits the exact closed v2 run only; arbitrary
partner/provider results are not silently treated as authenticated evidence.

## What is verified

The route checks all 272 logical outcomes: 136 candidate-answer stages and 136
Gemini judgment stages. Of these, 236 were new physical calls in v2; 36 candidate
answers were inherited. The separately captured first MiniMax answer is read,
not resent. Raw responses are decoded again only to verify the saved results.
No model rejudges any answer.

Case, anchor, source, model, settings, prompt, answer, judge packet and scorer
identities are bound. Duplicate logical or physical requests, changed sources,
mixed protocols, fabricated accepted grades and impossible dependencies fail
closed. Measured input must match the sealed source tree exactly. The old run,
rejections, pilots and budget records are not modified.

The complete result reproduces the existing canonical scorecard **exactly**:
overall **96.65**, triage **98.21**, medication safety **96.96**, clinical reasoning
**94.79**, with **68/68 complete conversations**. The proposed mapped diagnostic
also reproduces its existing 446 criterion-language observations exactly. This
does not establish independent clinical validity or achieve a target model score.

## What happens when something is missing

The plan stays at **68 bilingual case conversations, each with two stages**, and
**446 criterion-language units**. Accepted, rejected, unknown, not dispatched and
dependency blocked remain different states, with reasons and category/language/
stage denominators. A missing record is rejected by this standardized interface;
the caller cannot silently label uncertain delivery as “not dispatched.”

A conversation needs both accepted answers and both accepted judgments before
the unchanged canonical scorer can compute it. Missing stages are not zero and
do not disappear from the plan. An incomplete panel withholds the canonical
overall. The separate partial-policy preview always has a null overall because
no minimum-coverage or observed-subset aggregation policy has been selected.
Existing complete-category arithmetic can still report a category whose planned
cells are all present; incomplete-category totals remain withheld.

An accepted stage can contribute observed criterion evidence even if the other
stage is missing. The diagnostic displays observed credit and valid/planned
denominators, not adopted quality subscores. Only single-primary criteria get one
credit allocation; mixed and unmapped criteria remain separate. Communication
has no independent primary criteria in this panel and is **unmeasured**, not zero.
Unclear judgments retain scoring intervals without a midpoint. These are not
statistical confidence intervals.

Critical errors and independent review observations remain separate from raw
criterion-credit ratios. A missing judgment is **unassessed**, never a safe case.

## Scope and next step

The 88-test focused suite covers this route and retained missing-reporting,
mapping and prospective-reporting mechanics. It includes exact complete replay,
partial/failure and interval fixtures, source/settings drift, duplicate evidence,
dependency checks and no-network/no-credential/no-ledger behavior. The entire
repository suite was not run.

The next increment is same-protocol matched-case comparison through this route.
It does not require another routine approval. It must retain original and common
denominators and cannot create a second measured model or a ranking.

New calls/cost/reservations: **0**. Estimated and reserved exposure remains
**$28.823258**, leaving **$21.176742** of the original additional $50. All **$23**
historical holds, including the original **$5**, remain. Estimates are not invoices.
Partner endpoint activation, clinical review and scoring-policy adoption remain
separate decisions; none changes this completed offline integration.
