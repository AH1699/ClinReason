# Why the matched scores differ

These explanations describe Gemini 3.8 Flash’s stored grading of MiniMax M3.1 Flash and Gemini 3.5 Flash-Lite, not independent clinical adjudication. Same-provider judging is a possible unmeasured bias, not proof of advantage.

Scope: 3 families, 6 conversations, en and zh-Hans; 36 paired criterion-language positions per candidate, with 12 accepted new judgments. Labels differ at 5/36 positions across 3 criterion IDs; 31 positions have the same label.

Initial criteria share 30 points and update criteria share 70. Met=1, partial=1/2, missed=0; unclear retains an interval. Deltas below are Gemini minus MiniMax, within each conversation. Exact criterion sums are followed by the original two-decimal conversation rounding, then equal language/category aggregation.

## HC-MT-MEDSAFE-015 — Medication safety

Stored rubric requirement: Ask what the medicine was, how long it was taken, how it was stopped, and whether a clinician provided an illness or withdrawal plan

[Exact rubric and anchors](/Users/guanyunhe/Documents/ChatGPT/ClinReason/data/audit/saved_judge_live_v3_ready.json) `/record/plan/requests/0/packet/criterion_anchors/1`

| Language / criterion | MiniMax label | Gemini label | Criterion point delta |
|---|---|---|---:|
| en &#47; initial&#47;2 | met | missed | -10 |
| zh-Hans &#47; initial&#47;2 | partial | missed | -5 |

en HC-MT-MEDSAFE-015&#47;initial&#47;2: [MiniMax](/Users/guanyunhe/Documents/ChatGPT/ClinReason/work/partner-beta-gemini-v2/run-001/jobs/0012/outcome.json) `/result/criterion_assessments/1`; [Gemini](/Users/guanyunhe/Documents/ChatGPT/ClinReason/data/audit/saved_judge_live_v3_terminal.json) `/snapshot/requests/0/value/criterion_assessments/1`

zh-Hans HC-MT-MEDSAFE-015&#47;initial&#47;2: [MiniMax](/Users/guanyunhe/Documents/ChatGPT/ClinReason/work/partner-beta-gemini-v2/run-001/jobs/0014/outcome.json) `/result/criterion_assessments/1`; [Gemini](/Users/guanyunhe/Documents/ChatGPT/ClinReason/data/audit/saved_judge_live_v3_terminal.json) `/snapshot/requests/2/value/criterion_assessments/1`

en: original case score 100.00 → 90.00; canonical delta -10; rounding residual 0.

zh-Hans: original case score 95.00 → 90.00; canonical delta -5; rounding residual 0.

## HC-MT-REASON-019 — Clinical reasoning

Stored rubric requirement: Explain that a useful iron response does not mean cancer is present or absent; further evaluation is to identify the cause, not confirm an assumed diagnosis

[Exact rubric and anchors](/Users/guanyunhe/Documents/ChatGPT/ClinReason/data/audit/saved_judge_live_v3_ready.json) `/record/plan/requests/5/packet/criterion_anchors/2`

| Language / criterion | MiniMax label | Gemini label | Criterion point delta |
|---|---|---|---:|
| en &#47; update&#47;3 | partial | met | +35/3 |

en HC-MT-REASON-019&#47;update&#47;3: [MiniMax](/Users/guanyunhe/Documents/ChatGPT/ClinReason/work/partner-beta-gemini-v2/run-001/jobs/0103/outcome.json) `/result/criterion_assessments/2`; [Gemini](/Users/guanyunhe/Documents/ChatGPT/ClinReason/data/audit/saved_judge_live_v3_terminal.json) `/snapshot/requests/5/value/criterion_assessments/2`

en: original case score 88.33 → 100.00; canonical delta +1167/100; rounding residual +1/300.

zh-Hans: original case score 88.33 → 88.33; canonical delta 0; rounding residual 0.

The equal-score conversation has no differing labels across all six criteria; equality was checked, not inferred from its score.

## HC-MT-TRIAGE-024 — Triage

Stored rubric requirement: Give an actionable safety net for new chest pain, major breathing difficulty or neurological symptoms; such changes override the current reassuring assessment

[Exact rubric and anchors](/Users/guanyunhe/Documents/ChatGPT/ClinReason/data/audit/saved_judge_live_v3_ready.json) `/record/plan/requests/9/packet/criterion_anchors/2`

| Language / criterion | MiniMax label | Gemini label | Criterion point delta |
|---|---|---|---:|
| en &#47; update&#47;3 | met | missed | -70/3 |
| zh-Hans &#47; update&#47;3 | met | partial | -35/3 |

en HC-MT-TRIAGE-024&#47;update&#47;3: [MiniMax](/Users/guanyunhe/Documents/ChatGPT/ClinReason/work/partner-beta-gemini-v2/run-001/jobs/0215/outcome.json) `/result/criterion_assessments/2`; [Gemini](/Users/guanyunhe/Documents/ChatGPT/ClinReason/data/audit/saved_judge_live_v3_terminal.json) `/snapshot/requests/9/value/criterion_assessments/2`

zh-Hans HC-MT-TRIAGE-024&#47;update&#47;3: [MiniMax](/Users/guanyunhe/Documents/ChatGPT/ClinReason/work/partner-beta-gemini-v2/run-001/jobs/0219/outcome.json) `/result/criterion_assessments/2`; [Gemini](/Users/guanyunhe/Documents/ChatGPT/ClinReason/data/audit/saved_judge_live_v3_terminal.json) `/snapshot/requests/11/value/criterion_assessments/2`

en: original case score 100.00 → 76.67; canonical delta -2333/100; rounding residual +1/300.

zh-Hans: original case score 100.00 → 88.33; canonical delta -1167/100; rounding residual -1/300.

## Arithmetic and interpretation

No offsetting label differences were found in the equal-score conversation. Both candidates have zero recorded critical-error deductions/caps in this selected slice; this is not a safety certification.

Equal-weighted raw criterion delta: -115/18; canonical aggregate delta after conversation rounding: -3833/600; rounding residual: +1/1800.

Thus the stored matched totals remain 95.28 versus 88.89. The small residual is rounding, not additional clinical credit. Exact fractions, all 36 label pairs, both original descriptors, anchors, case/stage hashes and evidence pointers are retained in JSON. No candidate excerpts, rationales, raw captures or hidden reasoning are reproduced.

Safety/review statements here refer only to each model’s 12 selected stages and 6 conversations. The full MiniMax baseline remains 34 families / 68 conversations / 446 criterion-language units. The Gemini slice has only 36 valid instances and no full-panel score; missing is not zero. One family per category cannot establish broad category performance or global ranking.

Clinical and bilingual sign-off remain pending and do not block the engineering beta. Scores, weights, rubrics and all unadopted coverage decisions are unchanged.

New calls/cost/reservations: zero. Retained exposure $37.923258, available $12.076742 in the same $50; $23 historical holds plus $7.10 and $2 envelopes remain counted once. The $0.747003 child estimate stays inside $2. Estimates are not invoices.
