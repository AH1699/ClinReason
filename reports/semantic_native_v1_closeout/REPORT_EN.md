# Saved beta scores

Historical snapshot, independent of current runs and the partner API. Different test conditions preclude ranking.

| Scope | MiniMax M3.1 Flash | Complete/planned | Gemini 3.5 Flash Lite | Complete/planned |
|---|---:|---:|---:|---:|
| overall | 95.83 | 18/18 | Withheld | 17/18 |
| triage | 96.67 | 6/6 | Withheld | 5/6 |
| medication_safety | 98.33 | 6/6 | 88.89 | 6/6 |
| clinical_reasoning | 92.50 | 6/6 | 95.28 | 6/6 |

Gemini accepted criterion positions: 105/108; missing 3. Missing is not zero; denominators are unchanged.

This command does not report current run completion or current budget. No historical scores were recalculated or changed.

## Closed bounded observation test

Verified: 2/3 requests sent; 1 accepted, 1 rejected, 1 not dispatched. The unit stopped on rejection without retry.

| Role | Model | Actual result |
|---|---|---|
| Candidate answer | MiniMax M3.1 Flash | Accepted |
| Google review | Gemini 3.8 Flash | Rejected; not a zero score |
| MiniMax review | MiniMax M3 | Not dispatched |

Usable reviews 0/2; determinate levels 0/2; unresolved or missing 2/2. No features can be compared or aggregated into a score.

Google returned HTTP 200, but wrapped the output in Markdown rather than the frozen JSON format. An offline envelope-only diagnostic still failed exact citation validation. This identifies the failure; it does not repair or accept the review.

The planned provider roles share MiniMax for the candidate and one reviewer, a potential correlation. In fact, the MiniMax review was not dispatched. This exposed development example is not clinical validation.

## Budget snapshot at closeout

Actual-token estimate $0.041690; conservative child estimate $0.074197 is contained within the retained $2.000000 unit envelope, not added twice. Remaining from the new $50 allowance: $48.000000.

Prior estimated/reserved exposure $41.923258 is unchanged, including the original $5 hold. These are not invoices or a live balance after closeout.

## Preservation and next step

The initial report and source remain intact. This narrative corrects planned versus actual roles only; no scores, labels, raw answers or validators changed. Next is offline compatibility testing of structured output and evidence citations, without salvaging this rejected record. No successor paid unit was launched.
