# Offline reliability work: evidence references and slow checks

November 10, 2026 (California). No model calls, new paid unit or ledger mutation.

## What is implemented

Two standalone prototypes are now available. Neither is installed in the frozen runner, and neither changes a historical score.

**Evidence references.** `benchmark/partner_beta/semantic_quote_contract_v2.py` provides a strict, separately versioned output contract. Instead of inventing character offsets, the reviewer supplies an exact quote and a zero-based occurrence number. The local compiler calculates the Unicode-codepoint offsets. It does not decide which clinical statement is correct.

For example, a reviewer may select:

```json
{"quote":"Please contact the treating team promptly.","occurrence":1,"stance":"support"}
```

This means the second exact occurrence in the current answer, counting left to right, including overlapping matches. The occurrence is always explicit. The compiler does not choose a convenient match, change capitalization or whitespace, normalize Unicode, trim Markdown fences or fix an old response.

The complete input, answer, definition and reviewer identity are bound to the output. Every criterion and qualifier must have an entry; an unreviewed feature is explicitly `not_reviewed`, never silently absent or worth zero. Existing state, stance and whole-answer omission checks are reused unchanged. Unknown quotes, wrong occurrence numbers, duplicate JSON keys, malformed fields, changed bindings and incomplete answers fail closed.

The compiler returns an **unadopted review with no overall/category grade**, not permission to write it into a run. Mechanical validity cannot establish clinical correctness, independence or inter-reviewer agreement. The original deterministic evaluator remains unchanged; authored-fixture tests compare equivalent representations against it.

The generated JSON Schema is a generic draft-2020-12 proposal, not a verified provider schema configuration. JSON Schema cannot check quote membership or clinical meaning; runtime checks remain mandatory. No provider adapter or production prompt uses this proposal. The schema has not been exercised through a provider or external JSON-Schema validator in this increment.

**Directory scanning.** `benchmark/partner_beta/inventory_scan_prototype_v2.py` uses directory-descriptor `scandir` traversal with the existing ledger-name rule. It scans the entire work tree, including hidden/nested directories and sidecars, without exclusions or caching. It refuses directory symlinks, refuses ledger symlinks early, fails on enumeration errors and closes descriptors on failure. It is a prototype only; the original inventory function is untouched.

## What the measurements actually show

One supported read-only replay of the closed native archive took **13.228 seconds** under the profiler. The two full inventory scans accounted for **10.879 seconds** (about 82%); the profile recorded 68,454 `scandir` calls. This identifies local directory enumeration as the main measured replay cost. It says nothing about provider latency or live-send performance.

The two scans are deliberate: they bracket baseline verification to detect inventory changes. Removing one, caching membership, excluding directories or skipping source/financial checks is not an optimization approved here.

| Standalone scanner | Pass 1 | Pass 2 | Two-pass total |
|---|---:|---:|---:|
| Original | 4.298 s | 4.180 s | 8.478 s |
| Unadopted prototype | 3.438 s | 3.722 s | 7.160 s |

All four passes found the same 25 ledger files. The observed reduction is about 16%, but this was one ordered local comparison with warm-cache/order effects, not a statistical result or an integrated-runner speedup. Full traversal remains costly. No current runner was sped up or weakened.

## Tests and preservation

Twenty focused tests cover the quote contract and isolated directory mechanics. They include repeated quotes, Chinese/emoji codepoints, decomposed Unicode rejection, missing/uncertain evidence, malformed JSON/types, unchanged evaluator behavior on authored fixtures, sidecars, symlinks, access failure, descriptor cleanup and changed inventory between calls. No benchmark lifecycle or original closed study suite is rerun.

The actual saved Google text is explicitly a **software failure fixture**, not clinical gold or prospective validation. It still fails strict JSON. Removing only its code fence for diagnosis still fails the original citation validator, and it does not match the new contract either. Its bytes, rejected state and original evaluator remain intact.

The profile and comparison deny network, credentials and writable coordinator operations. The comparison also denies SQLite connections; replay permits only immutable read-only SQLite. The final verification checks the sealed closeout, original sources, archive, ledger and prior outputs against their hashes. New spending and new reservations are **$0**; the previously retained $2 and available $48 are unchanged, as are old liabilities and the original $5 hold.

## Remaining boundary and useful next step

The quote proposal is a tested local codec, not evidence that models will comply with it. The scanner has only isolated/standalone validation, not integration into a new source-bound runner. Future work can evaluate provider-specific constrained-output compatibility and integrate a separately versioned scanner in an isolated runner, retaining both scans and all source, cutover, atomic, no-resend and financial checks. That must not reopen this closed unit or repair its rejected review. No paid successor or clinical-score adoption is included in this increment.

Evidence: `data/audit/semantic_readonly_profile_v1.json`, `data/audit/inventory_scan_v2_measurement.json` and `data/audit/semantic_offline_reliability_v2_verified.json`.
