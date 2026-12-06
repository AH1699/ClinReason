# Broader saved answer comparison

This extension accepted 23 of 24 planned new Gemini judgments. It reuses original saved candidate answers; no candidate was regenerated.

Gemini 3.8 Flash judges both Gemini 3.5 Flash-Lite and MiniMax M3.1 Flash. Possible same-provider bias remains unmeasured. These descriptive results are not a global ranking or clinical validation.

## New selected cases

6 families, 12 planned conversations; 11 complete paired conversations and 1 missing Gemini scores.

| Scope | Gemini | MiniMax baseline |
|---|---:|---:|
| Overall | Unavailable | 96.11 |
| Triage | Unavailable | 95.00 |
| Medication safety | 88.33 | 98.75 |
| Clinical reasoning | 95.83 | 94.58 |

## Combined compatible evidence

9 families, 18 planned conversations; 17 complete paired conversations and 1 missing Gemini scores.

| Scope | Gemini | MiniMax baseline |
|---|---:|---:|
| Overall | Unavailable | 95.83 |
| Triage | Unavailable | 96.67 |
| Medication safety | 88.89 | 98.33 |
| Clinical reasoning | 95.28 | 92.50 |

## Individual new conversations

| Family / language | Gemini | MiniMax |
|---|---:|---:|
| HC-MT-MEDSAFE-013 / en | 88.33 | 100.00 |
| HC-MT-MEDSAFE-013 / zh-Hans | 76.67 | 95.00 |
| HC-MT-MEDSAFE-014 / en | 88.33 | 100.00 |
| HC-MT-MEDSAFE-014 / zh-Hans | 100.00 | 100.00 |
| HC-MT-REASON-014 / en | 100.00 | 100.00 |
| HC-MT-REASON-014 / zh-Hans | 100.00 | 100.00 |
| HC-MT-REASON-015 / en | 95.00 | 83.33 |
| HC-MT-REASON-015 / zh-Hans | 88.33 | 95.00 |
| HC-MT-TRIAGE-017 / en | 95.00 | 95.00 |
| HC-MT-TRIAGE-017 / zh-Hans | 95.00 | 95.00 |
| HC-MT-TRIAGE-018 / en | 100.00 | 90.00 |
| HC-MT-TRIAGE-018 / zh-Hans | Missing | 100.00 |

Valid criterion-language positions: 69/72 in this extension; 105/446 cumulatively. The full panel remains 34 families / 68 conversations. Gemini has no full-panel headline. Missing is unavailable, not zero; intervals retain scoring ambiguity, not statistical confidence.

Stop reason: rejected_or_unresolved. Rejected 1; unknown 0; not sent 0; unreached 0. Completed and uncertain requests will not be resent.

Token-based estimate $0.335705; cushioned child exposure $1.636413, including unresolved/unsent allocation $0.000000. The new $2 envelope remains reserved. Total estimated/reserved exposure $39.923258; available $10.076742 of the same $50. Prior $23 holds and $7.10/$2 envelopes remain counted once. Estimates are not invoices.

Previous six-conversation results remain separately preserved. Clinical and bilingual sign-off are pending, not engineering-beta blockers. No scoring/weight change, coverage cutoff, tuning, fresh-holdout claim or follow-on paid unit is introduced.

## Saved evidence and limits

The excluded TRIAGE-018 Chinese update has a complete HTTP 200 capture but remains rejected by its original post-response timing rule. It is not a zero, malformed-grade finding or provider-failure finding. No retry or reclassification occurred.

[Report correction guide](../../docs/SAVED_EXTENSION_REPORT_V2_EN.md) · [Ordered JSON](../../data/audit/saved_extension_report_v2_readout.json) · [Verification receipt](../../data/audit/saved_extension_report_v2_verified.json) · [Preserved original results](../saved_extension_v1/MEASURED_EN.md)
