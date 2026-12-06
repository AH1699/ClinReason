# S99 — reporting implemented; the remaining gap is evidence

The approved reporting contract and its one bounded offline implementation are complete. The 34-family scope, weights, missing-result rules and historical-reuse policy are no longer pending decisions. No answer was generated, graded or regraded; no model/provider request was sent.

[Results](S99_BETA_RESULTS_EN.md) · [中文说明](S99_REPORTING_HANDOFF_ZH.md) · [Adopted contract](../data/audit/s99_adopted_reporting_contract_v1.json) · [Compatibility ledger](../data/audit/s99_reporting_compatibility_v1.json) · [Verification](../data/audit/s99_reporting_verification_v1.json).

## What we can report now

The design has **34 families, 68 English/Chinese variants, five historical candidate models and two separate judges**. That makes 680 planned conversation-score positions, not 680 API requests. Each conversation score retains its original initial/update-stage combination.

| Classification | Score positions |
|---|---:|
| Eligible original results: 163 S94 + 78 S83 | 241 |
| No allowed first-result record in the named histories | 240 |
| Selected original first score missing | 30 |
| Score exists, but execution-bound source provenance is unproven | 153 |
| Score exists, but case/anchor/request version is incompatible | 16 |
| Total | 680 |

These rows are mutually exclusive. The ledger also keeps overlapping reasons: for example, 164 positions have an unproven source binding, including 11 already counted among the 30 missing scores. Do not add the overlapping counts together.

All ten model/judge rows have fewer than the required 68 qualified inputs, so **every 34-family overall is unavailable**, as are the complete bilingual category totals for this scope. This is an evidence limitation, not an unimplemented calculation, a score of zero or a clinical failure. The 439 unavailable positions are **not** a proposed paid-request count.

The useful historical table remains available: **16 families, 293 usable /320 planned first scores**, with its original category/language/judge breakdown and denominators. All 60 language-category summaries, 30 paired summaries, 320 canonical positions and original safety flags are preserved. These are descriptive historical results, not a completed 34-family comparison. In particular, 95 from only 1/5 planned families must not be mistaken for complete-category performance.

## What the implementation does

For each model/judge pair, the three case categories each receive one third of the overall weight. Within each category, its fixed families share that weight equally; each family's English and Chinese versions receive half. Category sizes remain 7 triage, 13 medication-safety and 14 reasoning families. Judges are never averaged together. Categories are not the seven rubric dimensions.

The script uses exact rational arithmetic and rounds only the displayed final values to two decimal places. It consumes original S36 point scores or original scoring-ambiguity bounds, after their original safety deductions/caps. It does not judge clinical text or recalculate criteria, hard-fail flags or provisional case passes. It creates no model-level pass threshold, ranking, tier label or target average.

A full point result requires every planned compatible point. If all inputs exist but an original score is interval-only, the report propagates the original weighted bounds and does not invent a midpoint. Any missing or incompatible input withholds both the full point and full interval. Missingness never becomes zero, an invented 0–100 bound or a smaller denominator. Exact fractions are retained even when displayed interval endpoints round to the same value.

## What was checked for reuse

The one finite classification used only the already-audited S94, S83 and S63 records. It compared complete saved payloads with the approved S94/S85 construction, using the adopted case and anchor versions and saved stage-visible answers; it did not send those payloads or decode/grade responses again.

| Historical series | Saved requests compared | Exact target payload matches | Settings matches |
|---|---:|---:|---:|
| S94 | 960 | 960 | 960 |
| S83 | 867 | 819 | 867 |
| S63 | 168 | 0 | 83 |

These are **1,995 local comparisons**, not new requests. Matching payloads alone do not establish eligibility: exact case, anchor, scorer, source binding, answer history, judge, settings and first-result checks must also pass. Differences from the new target do not mean the original historical run was corrupted.

S94 first records retain priority, including its 27 missing scores and excluded unknown original request 470. Older results never replace them. S83 contributes only outside S94's family panel; S63 remains a separate historical series. Finding a provenance file in an earlier Git commit does not retrospectively prove that a run used that file. Rejections, no-call skips, intervals, original safety flags and all exclusion reasons remain in the ledger or unchanged historical results.

## Verification and limits

The scoped suite passes **118 tests: 30 new reporting tests and 88 existing regressions**. Fixtures cover fixed weights, language balance, missingness, original intervals, safety-score preservation, final-only rounding and source priority. Saved-data checks cover original score identity, payload/settings comparisons, unknown470, deterministic exports and fail-closed overwrite behavior. Network, execution and rescoring tripwires are exercised.

Reproduce locally without credentials or model calls:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.beta_report_s99 --check
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_beta_report_s99 tests.test_beta_scope_s98 tests.test_coverage_history_s97a tests.test_coverage_results_s97 tests.test_case_category_report_s95 tests.test_beta_proposal_s96 -q
```

The versioned JSON is checked through deterministic reproduction and behavioral assertions. Full JSON Schema validation against S96's proposed schema is not claimed; that proposal is preserved, not silently repurposed as an S99 schema. The full repository suite, live endpoints, provider invoices and clinical/bilingual validation were not checked here. Historical model aliases have no invented immutable snapshots. Same-provider/model judging, ceiling effects, source limits and exposed-confirmation restrictions still apply.

S94–S98 artifacts, frozen inputs, saved journals and original scores remain unchanged. Only current planning/index pointers advance to S99; earlier status text remains a historical checkpoint. The unchanged monitoring record is **$24.112546 known estimate + $5 non-bounding unresolved-charge reserves = $29.112546**, across 2,341 cumulative physical requests. It is not an invoice, a hard billing cap or new spending authority. This implementation used zero paid calls and zero provider/account preflights.

## The next real decision

The software/reporting step is done. We can continue using the partial internal report, or separately design a **new prospective evidence series** under a common, explicitly frozen protocol to obtain qualified 34-family results. I recommend the latter if a comparable overall is the next product milestone. That would be a new series with source bindings recorded before execution—not a retry, overwrite or repair of historical failures.

Any such proposal must specify admission of the selected drafts, current candidate/judge endpoints, exact frozen inputs and source bindings, planned coverage, request accounting and budget before separate paid approval. The current report neither authorizes that preparation as an automatic successor nor starts it. It does not oblige us to spend until every cell is filled. A renewed study of exposed cases also cannot claim untouched confirmation.

No need to reopen the now-approved reporting weights or request another small diagnostic just to finish this implementation. Clinical review stays later; clinical claims/release, further case expansion, rubric-dimension work and the dashboard remain separate workstreams. No publication, tuning or mean-80 target is introduced.
