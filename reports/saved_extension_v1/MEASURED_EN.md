# Broader saved answer comparison

Verified closeout: 24 requests were sent once; 23 judgments were accepted and one was rejected by the post-response time limit. There were no unknown, unsent or unreached requests. All 24 complete HTTP 200 captures were preserved. The missing judgment is HC-MT-TRIAGE-018 / zh-Hans / update. It is not a zero or a clinical failure.

The expanded Gemini overall and triage points are withheld under the original complete-coverage rules. This report does not adopt a partial-coverage average or a new cutoff. The earlier complete six-conversation comparison remains separately valid and unchanged.

This extension accepted 23 of 24 planned new Gemini judgments. It reuses original saved candidate answers; no candidate was regenerated.

Gemini 3.8 Flash judges both Gemini 3.5 Flash-Lite and MiniMax M3.1 Flash. Possible same-provider bias remains unmeasured. These descriptive results are not a global ranking or clinical validation.

## New selected cases

6 families, 12 planned conversations; 11 complete paired conversations and one missing Gemini score.

| Scope | Gemini | MiniMax baseline |
|---|---:|---:|
| Overall | Unavailable | 96.11 |
| Clinical reasoning | 95.83 | 94.58 |
| Medication safety | 88.33 | 98.75 |
| Triage | Unavailable | 95.00 |

## Combined compatible evidence

9 families, 18 planned conversations; 17 complete paired conversations and one missing Gemini score.

| Scope | Gemini | MiniMax baseline |
|---|---:|---:|
| Overall | Unavailable | 95.83 |
| Clinical reasoning | 95.28 | 92.50 |
| Medication safety | 88.89 | 98.33 |
| Triage | Unavailable | 96.67 |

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

## Why the final judgment is excluded

The saved failure code is `post_response_time_overrun`, phase `post_response_time_guard`. The guard checks elapsed time against 240 seconds after dispatch, including local post-response verification. The two-hour unit deadline was not exceeded. This evidence does not isolate provider latency from local verification time and does not establish a malformed clinical judgment.

The final response reports 2,870 input, 829 output and 30,522 thinking tokens. Its token estimate is $0.119719, or $0.205635 with the existing allowance. Its charge is not unknown. The response stays excluded from scoring; no retry, acceptance override or policy change was made.

Next useful work: review the timing boundary offline for a future design while continuing partner-facing reporting/onboarding. Do not resend this completed request or silently admit its excluded grade. Full second-model coverage, independent judge-bias measurement and expert sign-off remain open limitations.

Evidence: [structured readout](../../data/audit/saved_extension_v1_readout.json),
[closed terminal](../../data/audit/saved_extension_v1_terminal.json),
[verification receipt](../../data/audit/saved_extension_v1_verified.json), and the
[preserved earlier comparison](../analysis_v2/MEASURED_EN.md).
