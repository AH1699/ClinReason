# Post run benchmark analysis

SIMULATION ONLY — arithmetic and reporting fixture, not model performance.

## Results and coverage

Candidate: fixture-archived; Judge: gemini-3.8-flash

Stored overall: Withheld. Complete conversations: 0/68; point / interval-only: 0 / 0.

Both candidate and judge stages must be valid. Missing is not zero; no partial-data overall is adopted.

| Topic | Language | Stored score | Point / planned | Interval only | Missing |
|---|---|---:|---:|---:|---:|
| Triage | Bilingual | Withheld | 0/14 | 0 | 14 |
| Triage | English | Withheld | 0/7 | 0 | 7 |
| Triage | Chinese | Withheld | 0/7 | 0 | 7 |
| Medication safety | Bilingual | Withheld | 0/26 | 0 | 26 |
| Medication safety | English | Withheld | 0/13 | 0 | 13 |
| Medication safety | Chinese | Withheld | 0/13 | 0 | 13 |
| Clinical reasoning | Bilingual | Withheld | 0/28 | 0 | 28 |
| Clinical reasoning | English | Withheld | 0/14 | 0 | 14 |
| Clinical reasoning | Chinese | Withheld | 0/14 | 0 | 14 |

Canonical weights remain unchanged: 30/70 initial/update within a conversation, equal languages and equal thirds across topics. Intervals retain both bounds; no midpoint or confidence claim.

## Missingness and saved request state

Counts below are logical request slots, not new physical calls or billing totals. Saved journal state does not prove current process liveness.

| Logical state | Count |
|---|---:|
| accepted | 1 |
| rejected | 0 |
| unknown | 1 |
| not&#95;dispatched | 68 |
| dependency&#95;blocked | 202 |
| absent&#95;record | 0 |

Stage completeness (candidate and judge slots are separate):

| Stage / role | Accepted / planned |
|---|---:|
| initial &#47; candidate | 1/68 |
| initial &#47; judge | 0/68 |
| update &#47; candidate | 0/68 |
| update &#47; judge | 0/68 |

Original journal states: accepted: 1; dependency&#95;blocked: 202; not&#95;yet&#95;attempted: 68; unknown: 1

Historical rejected attempts retained separately: 0

Conversation missing reasons (occurrences can overlap): initial&#58;candidate&#58;not&#95;dispatched: 67; initial&#58;judge&#58;dependency&#95;blocked: 67; initial&#58;judge&#58;unknown: 1; update&#58;candidate&#58;dependency&#95;blocked: 67; update&#58;candidate&#58;not&#95;dispatched: 1; update&#58;judge&#58;dependency&#95;blocked: 68

Unknown/reserved/dispatched remains uncertain, not safe to resend. No result is imputed and original denominators remain 68 conversations / 446 criterion-language units.

## Safety and independent review

Unassessed stages: 136/136; observed critical errors: 0; complete hard-fail conversations: 0.

No detected error is not a safety certificate; unassessed safety is never safe. Independent review decisions are separate observations, not additional numerical subscores.

| Independent observation | Count |
|---|---:|
| No recorded observations | 0 |

## Proposed quality mapping diagnostics

Full 34-family map: 344 primary, 102 mixed and 0 unmapped criterion-language units; valid 0/446, missing 446, interval-only 0.

| Construct | Valid / applicable / primary planned | Mixed components excluded | Observed credit lower–upper | Credit / valid n (reduced ratio) | Formal score |
|---|---:|---:|---|---|---|
| Correctness | 0/12/12 | 10 | No observations | Unmeasured / no valid observations | Not adopted |
| Safety | 0/156/156 | 92 | No observations | Unmeasured / no valid observations | Not adopted |
| Reasoning | 0/174/174 | 80 | No observations | Unmeasured / no valid observations | Not adopted |
| Communication | 0/0/0 | 0 | No observations | Unmeasured / no valid observations | Not adopted |
| Uncertainty | 0/2/2 | 24 | No observations | Unmeasured / no valid observations | Not adopted |

Ratios describe only valid applicable primary criteria. A reduced ratio denominator is not an observation count; use the separate valid n. Mixed criteria are not split; secondary tags add no credit. These are not ability subscores, safety assessments or canonical weighted scores. Coverage eligibility remains unselected.

Communication is unmeasured. Correctness covers only 6 unique criteria and uncertainty only 1 (12 and 2 bilingual instances). High ratios on those narrow constructs cannot establish broad capability.

## Interpretation and comparison limits

Perfect point conversations in this source: 0/68. Fixture arithmetic is not model discrimination.

Evidence is narrow and already exposed. No clinical-validity claim, target-distribution fitting or untouched-confirmation claim is made. There is only one complete same-protocol measured reference; no second model or ranking is invented.

Earlier finer pilots remain closed with their original rejected/partial coverage; no historical result is promoted:

- data&#47;audit&#47;finer&#95;anchor&#95;pilot&#95;v1&#95;closed&#95;verified.json: accepted / rejected / never dispatched 0 / 1 / 15
- data&#47;audit&#47;finer&#95;representation&#95;v2&#95;closed&#95;verified.json: accepted / rejected / never dispatched 5 / 1 / 10

## Identity evidence and budget

Protocol: gemini-primary-catalog-ids-v2

candidate&#95;settings&#95;sha256: d856b162b637929f46979f277e7fad134f0e4cf3494635a8cb61b783e084dde9

judge&#95;settings&#95;sha256: fd4a3d9a93a5f3c5046d217e353eb5a5150b82e97f63534abb4b4d7057eae504

scorer&#95;sha256: 4ce10e938d414d56df6cba67620fdd3116b24bee25b258cab742d1ef89889825

snapshot&#95;sha256: deee22625f5574b045c36e2fc5214be6b73818aa9fcaaf1f2be1ea0ab1b921e1

measurement&#95;sources&#95;sha256: a3d97229cc604cd3974c8526d61e129d0c8bc3e5a56fff470a5a99b3c387434f

mapping&#95;sha256: 6f8fd2bc1e9b906ae2ca9fb8d834d081e97cb530c081df38ce0346112cc6389b

Source locator: &#123;&#39;kind&#39;&#58; &#39;durable&#95;interrupted&#95;simulation&#39;, &#39;reference&#39;&#58; &#39;data&#47;fixtures&#47;archived&#95;operator&#95;v1&#47;interrupted.reference.json&#39;, &#39;reference&#95;sha256&#39;&#58; &#39;eaa43842ae4a6a30d075ceae0716f4ef76e8d02e63457722764988480323897f&#39;, &#39;directory&#39;&#58; &#39;&#47;Users&#47;guanyunhe&#47;Documents&#47;ChatGPT&#47;ClinReason&#47;data&#47;fixtures&#47;archived&#95;operator&#95;v1&#47;interrupted&#39;&#125;

The generated JSON contains all case states and whitelisted stage/criterion evidence paths, hashes and JSON pointers. Prompt/answer bodies, rationales, raw captures and credentials are not embedded. Source state is saved evidence, not a fresh activity signal.

New calls/cost/reservations: 0. Recorded project exposure $28.823258; remaining $21.176742 within the same $50, including all $23 holds. Estimates are not invoices. No new paid unit is authorized by this report.

[Structured evidence readout](../../data/audit/analysis_report_v1_readout.json)
