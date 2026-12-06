# Coverage policy decision preview

November 7, 2026. The beta can now show the consequences of two previously discussed
coverage rules without choosing either. **The default remains unselected.** The
completed measured reference keeps its existing overall **96.65** and topic scores;
every prospective overall, category and formal quality-dimension score in this
preview is null.

## The exact choice

A scoring unit is one family in one language, with valid candidate and judge
results for **both stages** and a stored complete conversation score. A complete
interval-valued score counts as observed, but does not become a point estimate.

| Topic | Original units per language | Complete coverage example | 90 percent ceiling example |
|---|---:|---:|---:|
| Medication safety | 13 | 13 | 12 |
| Clinical reasoning | 14 | 14 | 13 |
| Triage | 7 | 7 | 7 |

The 90 percent counts round **up**, separately in English and Chinese. One missing
conversation in either medication or reasoning language can satisfy that example;
two cannot. Triage requires all seven in each language under both examples.
Overall count requirements are met only when **every topic and language** meets
its floor. There is no separate global percentage gate. Although the six 90 percent
floors sum to 64, having 64/68 in an arbitrary distribution is not sufficient.

Each alternative carries the same proposed arithmetic bundle: observed means
within a language, equal **1/2** language weights within each topic, then equal
**1/3** topic weights. Original intervals retain both bounds; there is no midpoint,
zero fill or exclusion of intervals to manufacture a point. The preview checks
counts only and does not activate this arithmetic—even when all floors are met.

## Why pooled counts can mislead

In triage, 7 English plus 6 Chinese conversations meets a pooled 13/14 ceiling,
but not the separate 7/7 language floors. Medication 13+11 meets pooled 24/26;
reasoning 14+12 meets pooled 26/28. Both still fail one language's floor. The
pooled column is a caution, not a third policy selected for use.

Comparisons require the same judge, settings, scorer, case versions and mapped
sources, then use common complete cases against the **original** denominators.
A mechanical example excludes different English medication cases on each side:
both sides have 67/68 and individually meet the 90 percent floors, yet the common
66 include only 11/13 English medication cases. The common subset fails. Matching
does not remove selection bias or support a ranking.

## Actual evidence and mechanical examples stay separate

The public route verifies the immutable measured reference through the existing
report loader: 68/68 conversations and 446 planned criterion-language units. It
also reads the retained interrupted **controller fixture archive**, which is not
measured model performance: 0 complete conversations, one accepted candidate
request and one uncertain judge request. The original journal states, missing
reasons and unassessed safety evidence remain visible. Unknown, reserved or
dispatched requests are not treated as safe to resend.

Twelve fixed count scenarios use a separate mechanical fixture: all complete;
one missing in each of six topic-language groups; two missing in each medication
or reasoning group; and empty. Identities are selected lexically within the group,
never by score. A separate interval-only fixture retains 68 intervals and zero
points. The asymmetric overlap example is also mechanical. Scenario exclusions
mean **hypothetical loss of coverage**, not evidence that a request failed or was
never sent. The original source inventories sit beside these scenario counts.

Original denominators stay 68 conversations / 446 criterion-language units.
This does not mean that every criterion is observed or safe. Existing raw quality
mapping diagnostics remain available through the original report route, without
being promoted to formal ability subscores.

## Use locally

From `/Users/guanyunhe/Documents/ChatGPT/ClinReason`:

```sh
# Default policy is unselected; prints authenticated counts and original evidence.
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.coverage_sensitivity_v1
# Inspect one alternative without adopting it or producing a prospective score.
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.coverage_sensitivity_v1 saved --policy per_language_90
# Full deterministic comparison of alternatives, saved states and mechanical cases.
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.coverage_sensitivity_v1 readout
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.coverage_sensitivity_v1 verify
```

The reusable Python API offers `preview_snapshot`, `preview_saved`,
`preview_archive(reference_path, reference_sha256)` and `compare_snapshots`.
The CLI `archive` command requires `--reference` and `--reference-sha256`; it checks
the archive's producer, manifest, journal and captures through the existing
read-only adapter. Missing temporary archive files cause an explicit failure,
not implicit regeneration or a new run.

## Remaining decision and current limits

The smallest interpretation decision is one **future-run bundle**: exact floors,
the equal-language/equal-topic arithmetic, interval treatment and the same floors
on common comparison cases. This preview gives consequences, not an outcome-driven
recommendation. No adoption entry is created. The decision is separate from
routine execution authority; no extra per-call approval gate is introduced.

The current continuation is nonpaid. The $6 corrective unit is closed and the
$7.10 proposal is unadmitted; neither the schema audit nor remaining cumulative
budget authorizes its launch. No provider calls, credentials, real ledger changes,
new reserves or releases occurred. Estimated/reserved exposure remains
**$28.823258**, available **$21.176742** within the same $50 allowance, with all
**$23** historical holds intact. These are estimates/reservations, not invoices.

See the [decision readout](../data/audit/coverage_sensitivity_v1_readout.json),
[focused tests](../data/audit/coverage_sensitivity_v1_tests.txt) and
[preservation receipt](../data/audit/coverage_sensitivity_v1_verified.json).
