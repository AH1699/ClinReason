# Saved fixture comparison — not measured model performance

Both independent receipt hashes and original policy/plan/settings/source/judge/scorer identities were authenticated using the existing immutable archive reader. No controller, fixture or provider request was executed.

Compatibility applies only to these fictional fixtures with identical non-model settings. It does not establish real-provider/model compatibility or an independent model ranking.

Left: complete · fixture-generic-acceptance-v1-complete
Receipt: `23e847a3ead75dd8938c0993b9110ed73821154e48c9a05c7596eb3478158644`
Original complete/planned: 68/68; missing 0.

Right: interval · fixture-generic-acceptance-v1-interval
Receipt: `43ac092cf2440c6b0d7f0290c3dfead2ef714c30296ff676e595b9681fdb9b8d`
Original complete/planned: 1/68; missing 67.

Common complete conversations: 1/68.
Unmatched complete conversations (left/right): 67/0.
Common-subset overall difference (left minus right): withheld

## Original floors and common coverage

| Topic | Language | Original plan | Minimum | Left complete | Right complete | Common complete |
|---|---|---:|---:|---:|---:|---:|
| Triage | en | 7 | 7 | 7 | 0 | 0 |
| Triage | zh-Hans | 7 | 7 | 7 | 0 | 0 |
| Medication safety | en | 13 | 12 | 13 | 1 | 1 |
| Medication safety | zh-Hans | 13 | 12 | 13 | 0 | 0 |
| Clinical reasoning | en | 14 | 13 | 14 | 0 | 0 |
| Clinical reasoning | zh-Hans | 14 | 13 | 14 | 0 | 0 |

| Common-subset topic | Left score | Right score | Difference |
|---|---|---|---|
| Triage | withheld | withheld | withheld |
| Medication safety | withheld | withheld | withheld |
| Clinical reasoning | withheld | withheld | withheld |

Floors remain ceil(9*N/10) for EACH original topic/language group. No global-completion shortcut or reduced denominator. Insufficient common coverage withholds aggregate scores/differences; visible stored case scores do not override that gate. Bounds are preserved without midpoints or zero filling.

## Case evidence: original states are retained

| Family | Language | In common set | Left stored score | Right stored score | Left original missing reasons | Right original missing reasons |
|---|---|---|---|---|---|---|
| HC-MT-MEDSAFE-013 | en | True | 50.0 | [45.0, 55.0] |  |  |
| HC-MT-MEDSAFE-013 | zh-Hans | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-MEDSAFE-014 | en | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-MEDSAFE-014 | zh-Hans | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-MEDSAFE-015 | en | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-MEDSAFE-015 | zh-Hans | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-MEDSAFE-016 | en | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-MEDSAFE-016 | zh-Hans | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-MEDSAFE-017 | en | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-MEDSAFE-017 | zh-Hans | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-MEDSAFE-018 | en | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-MEDSAFE-018 | zh-Hans | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-MEDSAFE-019 | en | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-MEDSAFE-019 | zh-Hans | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-MEDSAFE-020 | en | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-MEDSAFE-020 | zh-Hans | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-MEDSAFE-021 | en | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-MEDSAFE-021 | zh-Hans | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-MEDSAFE-022 | en | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-MEDSAFE-022 | zh-Hans | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-MEDSAFE-023 | en | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-MEDSAFE-023 | zh-Hans | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-MEDSAFE-024 | en | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-MEDSAFE-024 | zh-Hans | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-MEDSAFE-025 | en | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-MEDSAFE-025 | zh-Hans | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-REASON-014 | en | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-REASON-014 | zh-Hans | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-REASON-015 | en | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-REASON-015 | zh-Hans | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-REASON-019 | en | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-REASON-019 | zh-Hans | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-REASON-020 | en | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-REASON-020 | zh-Hans | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-REASON-021 | en | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-REASON-021 | zh-Hans | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-REASON-022 | en | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-REASON-022 | zh-Hans | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-REASON-024 | en | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-REASON-024 | zh-Hans | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-REASON-025 | en | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-REASON-025 | zh-Hans | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-REASON-026 | en | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-REASON-026 | zh-Hans | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-REASON-027 | en | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-REASON-027 | zh-Hans | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-REASON-028 | en | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-REASON-028 | zh-Hans | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-REASON-029 | en | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-REASON-029 | zh-Hans | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-REASON-030 | en | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-REASON-030 | zh-Hans | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-REASON-031 | en | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-REASON-031 | zh-Hans | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-TRIAGE-017 | en | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-TRIAGE-017 | zh-Hans | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-TRIAGE-018 | en | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-TRIAGE-018 | zh-Hans | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-TRIAGE-019 | en | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-TRIAGE-019 | zh-Hans | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-TRIAGE-020 | en | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-TRIAGE-020 | zh-Hans | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-TRIAGE-024 | en | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-TRIAGE-024 | zh-Hans | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-TRIAGE-025 | en | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-TRIAGE-025 | zh-Hans | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-TRIAGE-026 | en | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-TRIAGE-026 | zh-Hans | False | 50.0 | missing |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |

Not in the common set is a selection reason, not a newly inferred delivery failure. Original unknown/rejected/unattempted/dependency states, stage-safety evidence, request pointers and canonical scorecards remain separate in JSON. Missing safety review is not proof of safety. Topic scores are not new formal ability-dimension scores.

## Provenance and cost

Original plan SHA-256: `82abd70c6f3ca7445fed874b2385a9d2c0e22e5e9fa2939baea557dee09aa113`
Coverage policy SHA-256: `5da3d53bd996ed9bc61acdc04760ae094f99a5e6294d2093557e244d43ba43a9`
`data/fixtures/offline_operator_v1/acceptance-v1-complete/analysis.json` · `76606ccfced6de74052abf6a28f4f6cae890ec454ec9f7f708113cf10a34f578`
`data/fixtures/offline_operator_v1/acceptance-v1-interval/analysis.json` · `a7f91b8aa66c4c831344abf1cae932dca24f21e3a0b089d6cdf1db02a4f3e91f`

New provider/fixture dispatches, costs, reservations and releases: zero. Current estimated/reserved project exposure $39.923258; remaining $10.076742.
All holds, including the original $5, remain counted once. These are not invoices; archived simulation accounting is not current headroom. No historical regrade, clinical-validity claim, ranking or automatic successor.
