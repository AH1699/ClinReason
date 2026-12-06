# Partner beta: results and acceptance summary

Internal engineering handoff—not clinical validation, live partner compatibility or a leaderboard. Saved measured reference, mechanical fixtures and experimental evidence are separated below.

## 1. Saved measured reference

Candidate: MiniMax-M3.1-Flash; judge: gemini-3.8-flash; protocol: gemini-primary-v2.

Stored overall: 96.65. Point scores 68/68; missing 0; interval-only 0. No rescoring.

| Topic | Language scope | Stored score | Point/planned | Missing |
|---|---|---:|---:|---:|
| Triage | Bilingual | 98.21 | 14/14 | 0 |
| Triage | English | 97.14 | 7/7 | 0 |
| Triage | Chinese | 99.29 | 7/7 | 0 |
| Medication safety | Bilingual | 96.96 | 26/26 | 0 |
| Medication safety | English | 95.58 | 13/13 | 0 |
| Medication safety | Chinese | 98.33 | 13/13 | 0 |
| Clinical reasoning | Bilingual | 94.79 | 28/28 | 0 |
| Clinical reasoning | English | 94.20 | 14/14 | 0 |
| Clinical reasoning | Chinese | 95.39 | 14/14 | 0 |

Topics retain one-third weights and original language/case denominators. Missing is not zero; intervals are not midpoints. Judges/protocols are not pooled. A second same-protocol measured model is not yet available for comparison.

## 2. Software acceptance, not model performance

The corrected operator completed 272/272 mocked requests; 68/68 bilingual case units are complete. 152 core acceptance tests passed. Mechanical score totals are deliberately omitted here to avoid presenting them as model performance.

Production remains disabled. No new provider requests, charges or real reservations. Partner access can be connected later; it does not block this saved-report workflow.

## 3. Missingness and quality dimensions

Partial-data policy: unselected. No provisional partial-data overall and no adopted 90% threshold.

Missing units in the mock reporting input: 0/68.

| Missing reason | Occurrences (may overlap) |
|---|---:|
| None in this complete mock input | 0 |

Rejected, not dispatched, dependency blocked, unknown delivery and absent stored scores are distinct reasons; denominators are not shrunk to conceal missingness.

Quality dimensions: unmeasured. No mapping is adopted for the 34-family scope; mapping version, dimension list and totals are null. Complete topic coverage does not establish dimension measurement.

The three-family experimental map is not extrapolated to all 34 families. Secondary tags add no duplicate credit; mixed, unmapped and unsupported dimensions get no invented score.

## 4. Calibration evidence and limitations

The saved reference contains 42/68 perfect-score cells. No numerical mean/distribution target is adopted; results must not be fitted.

### finer-anchor-pilot-v1

Accepted outputs 0; rejected 1; proven never dispatched 15. Accepted primary ordinal points: 0. All four repeats were unrun—not unknown delivery and not evidence of agreement.

Ordinal distribution (not a model score): Level 0: 0; Level 1: 0; Level 2: 0; Level 3: 0; Level 4: 0

### finer-anchor-pilot-v2-representation

Accepted outputs 5; rejected 1; proven never dispatched 10. Accepted primary ordinal points: 6. All four repeats were unrun—not unknown delivery and not evidence of agreement.

Ordinal distribution (not a model score): Level 0: 0; Level 1: 0; Level 2: 0; Level 3: 1; Level 4: 5

The aligned v3 contract has no live observations. Of 40 fixed diagnostic criterion instances, 30 lack usable five-level anchors. Evidence remains insufficient; no experimental scorer or dimension mapping is adopted.

## 5. Budget and handoff conditions

New cost and reservations: USD0. Within the original USD50 cap, estimated/reserved exposure is USD28.823258, available USD21.176742; all USD23.000000 holds, including the original USD5, remain. Estimates are not invoices; billing exports are not a prerequisite.

Live integration later needs endpoint/model/access and reviewed pricing/storage/credential bindings. Clinical/language review remains incomplete; this material is not for patient decisions. Completed or uncertain requests are not resent, and confirmation exposure is not reset.

## Traceable sources

Sealed receipt SHA256: 92d7e797a4ead51cb82aa0ba03be97c6d491fd51a012ce3df99b783b3aad801f

Readout: data/audit/partner_beta_operator_reporting_v1_readout.json

This summary reads saved results only. It neither calls models, changes results nor generates new scores.

Reproduce this summary (read-only output):

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partner_beta_handoff_summary_v1 --language en
```
