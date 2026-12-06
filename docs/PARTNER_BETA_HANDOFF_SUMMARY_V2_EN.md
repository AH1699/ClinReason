# ClinReason partner beta handoff

As of November 7, 2026, New York time. Local engineering beta: authenticated saved reports are ready; partner live compatibility and clinical validation are not established.

## Measured scores and coverage

Full MiniMax M3.1 Flash baseline: 34 families, 68 conversations, 446 criterion-language positions. The preserved comparison covers three families/six conversations. The broader compatible scope covers nine families, 17/18 complete planned conversations and 105/446 accepted criterion-language positions.

| Scope | Full MiniMax | Six MiniMax | Six Gemini | Broader MiniMax | Broader Gemini |
|---|---:|---:|---:|---:|---:|
| Overall | 96.65 | 95.28 | 88.89 | 95.83 | Withheld |
| Triage | 98.21 | 100.00 | 82.50 | 96.67 | Withheld |
| Medication safety | 96.96 | 97.50 | 90.00 | 98.33 | 88.89 |
| Clinical reasoning | 94.79 | 88.33 | 94.17 | 92.50 | 95.28 |

These columns have different denominators, not a leaderboard. The broader MiniMax column covers all 18 planned conversations; it is not a cherry-picked 17-pair overall. Reasoning and medication-safety comparisons each have six complete conversations. Triage has 5/6 Gemini conversations and remains withheld.

Missing: `HC-MT-TRIAGE-018 / zh-Hans / update`. Its complete HTTP 200 capture remains excluded by the original post-response timing guard. Expanded Gemini overall/triage and full-panel Gemini overall remain unavailable—not zero. No coverage cutoff, regrade, replacement, or pooling unlike versions.

## Models and frozen settings

Candidates are `MiniMax-M3.1-Flash` and `gemini-3.5-flash-lite`; BOTH use judge `gemini-3.8-flash` under `gemini-primary-catalog-ids-v2`. Model-specific candidate settings differ; the exact judge settings and scorer match. Possible same-provider judging bias remains unmeasured.

MiniMax: chat completions, 32,768 maximum completion tokens, adaptive thinking, reasoning effort `max`, reasoning split enabled. Gemini candidate and judge: Interactions, standard tier, storage off, 32,768 maximum output tokens, medium thinking. Full protocol, instruction, schema, scorer and settings hashes are retained in the [JSON handoff](../data/audit/partner_beta_handoff_summary_v2_readout.json).

## Readiness and remaining work

Calibration remains provisional; high scores do not prove a finished difficulty scale. Clinical/bilingual sign-off and the partner endpoint remain deferred, while independent engineering can continue. Saved accepted scores above are measurements; fixtures and offline tests are not model performance or clinical evidence.

The corrected report passed eight focused tests and actual read-only CLI verification. The prospective timing adapter passed 17 tests, but remains disabled for live use and needs future explicit version binding. These tests do not establish live integration, and the old timing rejection is unchanged.

Future integration needs: (1) authorized HTTPS endpoint, exact model/version and request/response contract; (2) published input/output/thinking prices, usage semantics, applicable fees and rate/context/output limits; (3) authentication method and a secure local access arrangement. Use the [existing adapter contract](../benchmark/partner_beta/adapter.py) and [non-secret template](../config/partner_adapter.template.json) as shape references—not evidence of compatibility. Do not put keys in chat, JSON or Git. No access is requested, read or created here.

## Budget and current entry point

Estimated/reserved exposure is $39.923258; available $10.076742 within the SAME $50. All $23 old holds, including the original $5, plus the $7.10/$2/$2 envelopes remain counted once. Child estimates $0.747003 and $1.636413 stay inside their respective $2 envelopes; held funds are not available. Estimates are not invoices; billing exports are not required for progress. This handoff adds zero calls, costs or reservations.

Start here to reproduce the current handoff without keys or network; use `zh` or `json` for the other formats:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partner_beta_handoff_summary_v2 --language en
```

Evidence: [current expanded report](../reports/saved_extension_v2/MEASURED_EN.md), [preserved six-conversation comparison](../reports/analysis_v2/MEASURED_EN.md), [report verification](../data/audit/saved_extension_report_v2_verified.json), [timing verification](../data/audit/transport_timing_v1_verified.json), [this handoff verification](../data/audit/partner_beta_handoff_summary_v2_verified.json). Earlier handoff v1 remains historical; its balances and readiness claims are not current. This handoff stays local, with no upload, partner message, production activation or automatic paid successor.
