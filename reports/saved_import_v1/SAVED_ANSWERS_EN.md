# Importing saved Gemini answers

Twelve real saved Gemini answers from three bilingual cases can now be imported with their original model, settings and two-stage history. They are not twelve new judgments. No new v2 judgment exists, so a second-model total or ranking is unavailable.

## Preparation for a same judge contract comparison

The full benchmark remains 34 families, 68 conversations and 446 criterion-language instances. This descriptive slice contains six conversations and 36 criterion-language instances; it does not replace the full denominator or adopt a coverage cutoff.

| Case | Language | Existing MiniMax M3.1 Flash v2 score | New Gemini v2 score |
|---|---|---:|---|
| HC-MT-MEDSAFE-015 | en | 100.0 | Awaiting judgments |
| HC-MT-MEDSAFE-015 | zh-Hans | 95.0 | Awaiting judgments |
| HC-MT-REASON-019 | en | 88.33 | Awaiting judgments |
| HC-MT-REASON-019 | zh-Hans | 88.33 | Awaiting judgments |
| HC-MT-TRIAGE-024 | en | 100.0 | Awaiting judgments |
| HC-MT-TRIAGE-024 | zh-Hans | 100.0 | Awaiting judgments |

The full MiniMax baseline remains 96.65: triage 98.21, medication safety 96.96 and clinical reasoning 94.79. No historical answer was regraded.

## Historical scores stay separate

These are existing S99 historical scores under the earlier S65 evidence contract. They cannot fill the v2 gaps above or be subtracted from new-contract scores.

| Case | Language | Original S99 score | Original record |
|---|---|---:|---|
| HC-MT-MEDSAFE-015 | en | 90.0 | `work/s82-runs/cb21d290-84c3-4606-9ac1-01e5b12d4297/report.json#/conversations/64` |
| HC-MT-MEDSAFE-015 | zh-Hans | 90.0 | `work/s82-runs/cb21d290-84c3-4606-9ac1-01e5b12d4297/report.json#/conversations/65` |
| HC-MT-REASON-019 | en | 100.0 | `work/s82-runs/cb21d290-84c3-4606-9ac1-01e5b12d4297/report.json#/conversations/79` |
| HC-MT-REASON-019 | zh-Hans | 88.33 | `work/s82-runs/cb21d290-84c3-4606-9ac1-01e5b12d4297/report.json#/conversations/78` |
| HC-MT-TRIAGE-024 | en | 88.33 | `work/s82-runs/cb21d290-84c3-4606-9ac1-01e5b12d4297/report.json#/conversations/160` |
| HC-MT-TRIAGE-024 | zh-Hans | 88.33 | `work/s82-runs/cb21d290-84c3-4606-9ac1-01e5b12d4297/report.json#/conversations/161` |

## What the importer verifies

Each answer is checked against its S74 event, S83/S97a history, original request and raw response. File-byte and canonical JSON hashes stay distinct. Each update must use that model’s accepted initial answer for that case. Only decoder-visible answer text enters a new judge request; provider reasoning does not.

Gemini keeps Interactions, standard tier, store=false, medium thinking and a 32768 output limit. MiniMax retains its own model-specific settings; M3 and M3.1 Flash are not treated as identical. A separately versioned compatibility rule uses the adopted S99 model-specific conditions without changing the old matcher. New judge requests use exactly gemini-primary-catalog-ids-v2 with gemini-3.8-flash.

## Remaining execution readiness gap

The exact twelve sources, payloads and decoder version still need binding into a separately verified sequential controller. Admission must check fresh prices, conservative per-request exposure, remaining budget and cross-unit consumed or uncertain identities. No production enrollment, real atomic claim or paid unit exists here. A later maximum of twelve calls within a proposed $2 envelope is only a plan, unreserved and not guaranteed to finish.

New calls, cost and reservations are zero. Estimated/reserved exposure is $35.923258, with $14.076742 left within the original $50. All historical $23 holds, including the original $5, and the full latest $7.10 envelope remain. Estimates are not invoices.

Exposed cases remain exposed. Source authentication and offline checks do not establish clinical validity, bilingual equivalence or broad calibration.
