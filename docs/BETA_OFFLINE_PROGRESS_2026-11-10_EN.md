# Offline beta progress — November 10

The beta remains usable without a partner API. This update made **no provider
calls, credential reads, installations, reservations or historical score changes**.

## What you can use now

The [bilingual component example](../reports/offline_component_contrasts_v1/README_EN.md)
separates observable functions within one criterion, such as stating a hypothesis,
requesting a direct measurement and explaining a calculated value's limitation.
It distinguishes supporting evidence, opposition, contradiction, omission,
uncertainty and an unavailable review. It does not turn component counts into a
score, claim clinical validation or feed new labels into the historical scorer.
The saved example has 14 contrast pairs across the two languages and a preserved
23-test verification; that sealed verification was not rerun in this update.

Use the existing saved-case viewer to inspect actual labels, reference locations
and missing-score reasons:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.beta_status_v1 --family HC-MT-TRIAGE-018 --case-language zh-Hans --format text
```

The original scope is still 18 conversations and 108 criterion positions.
Gemini has 105 accepted labels and three unavailable positions. Its overall and
triage scores remain withheld because the original Chinese TRIAGE-018 update
was rejected by the post-response timing guard. Filtering does not shrink the
denominator, fill missing values with zero or create a substitute overall score.
Saved category scores and the MiniMax baseline are unchanged. Different candidate
settings still prevent an eligible ranking; clinical and bilingual review remain
pending. See the [measured report](../reports/score_gap_v2/MEASURED_EN.md).

## Offline budget-guard improvement

The finite experiment validator previously required the requested output limit
to equal its total billable-output planning scenario. It now supports one explicit,
independently evidence-bound Google configuration: `gemini-3.8-flash`, medium
thinking, requested output 32,768 and a conservative output-plus-thought scenario
of 65,536. The requested limit and A/B request bytes are unchanged. This is a
planning allowance, not a provider-enforced billing ceiling or invoice.

Existing equal-limit plans retain their behavior; this change does not infer new
MiniMax reasoning semantics. Unknown or malformed usage remains unknown. Excess
visible output, excessive total usage, uncertain fees and input overflow remain
financial-stop signals. The existing coordinator's stop implementation is unchanged.

Five targeted checks passed with zero prohibited callbacks. They exercised the
actual validator, quote and evaluator, plus saved category/missing-score discovery,
using unregistered records and temporary files—not an installed sender or a paid
run. The first attempt stopped on a pre-existing family/case-ID mismatch; that
failed result and test source remain preserved. The corrected mechanical fixture
does not claim to resolve the real source binding.

## Source binding fixed; remaining run gates

The accepted historical job uses family `HC-MT-TRIAGE-019`, while its packet uses
case ID `HC-MT-TRIAGE-019-EN`. The validator now uses an explicit versioned
`case_identity` mapping through `benchmark.multiturn.variant_id`; it does not
strip suffixes or rename the historical family, job or packet. Wrong family,
language, stage or conflicting mappings fail. Older unsuffixed mechanical
fixtures are allowed only in their explicit isolated domain, never as a real-source
fallback. The mapping becomes part of the independently bound source record.

Three additional focused checks passed against the accepted public packet and
the full validator. They preserve the exact S65 source reconstruction and A/B
wires. An initial test incorrectly rebuilt S65's insertion-ordered embedded JSON
from a canonical-order source record; its failure and source were preserved.
The corrected test checks original wire order and decoded packet equality
separately. No historical bytes or product behavior changed for that correction.

The original first judgment is S86 event 0147; W6 event 0031 is its accepted,
byte-identical repeat. Both remain consumed. The [exact A/B preparation](../data/proposals/triage_component_probe_preparation_v1.json)
preserves the distinct raw-answer versus JSON-string hashes and raw-file versus
canonical-payload hashes. A/B hashes do not match the saved scoped exclusion
sets, but the register is incomplete: that is **not global clearance**. The
complete-history gate, genuine account/grant binding and financial admission
remain required. The scoped register still has an unanchored source with two
payload gaps; a non-match cannot substitute for the complete proof required by
the current runtime. Existing local file/profile credential capability can be
bound through reviewed setup later, without requesting new keys or billing
exports. No paid probe is admitted or launched. These gates do not prevent using
the offline scoring examples or saved category/missing-score reports.

## Cost

New cost and new reservations: **$0**. The four-call planning estimate is
**$1.876824**, not a reservation. No budget refresh or release occurred. The last
recorded snapshot was $39.923258 estimated/reserved and $10.076742 remaining
under the same $50 allowance; it is not a fresh balance or invoice. The original
$5 and all other holds remain intact.

[Focused verification](../data/audit/billed_output_scenario_v1_corrected_verification.json)
· [Preserved initial failure](../data/audit/billed_output_scenario_v1_verification.json)
· [Source-mapping verification](../data/audit/source_case_identity_v1_corrected_verification.json)
· [中文进展](BETA_OFFLINE_PROGRESS_2026-11-10_ZH.md)
