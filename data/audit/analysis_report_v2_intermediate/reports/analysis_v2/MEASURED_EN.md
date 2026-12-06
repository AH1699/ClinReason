# Beta benchmark results and matched comparison

Saved measured reference — provisional model-judged results, not clinical validation.

## Results and coverage

Candidate: MiniMax-M3.1-Flash; Judge: gemini-3.8-flash

Stored overall: 96.65. Complete conversations: 68/68; point / interval-only: 68 / 0.

Both candidate and judge stages must be valid. Missing is not zero; no partial-data overall is adopted.

| Topic | Language | Stored score | Point / planned | Interval only | Missing |
|---|---|---:|---:|---:|---:|
| Triage | Bilingual | 98.21 | 14/14 | 0 | 0 |
| Triage | English | 97.14 | 7/7 | 0 | 0 |
| Triage | Chinese | 99.29 | 7/7 | 0 | 0 |
| Medication safety | Bilingual | 96.96 | 26/26 | 0 | 0 |
| Medication safety | English | 95.58 | 13/13 | 0 | 0 |
| Medication safety | Chinese | 98.33 | 13/13 | 0 | 0 |
| Clinical reasoning | Bilingual | 94.79 | 28/28 | 0 | 0 |
| Clinical reasoning | English | 94.20 | 14/14 | 0 | 0 |
| Clinical reasoning | Chinese | 95.39 | 14/14 | 0 | 0 |

Canonical weights remain unchanged: 30/70 initial/update within a conversation, equal languages and equal thirds across topics. Intervals retain both bounds; no midpoint or confidence claim.

## Measured matched slice

3 families / 6 conversations / 2 languages; one family per category. All 12 new judgments are accepted. These are the original conversation scores and exact existing aggregation, not a rescaling.

Selected families: MEDSAFE-015, REASON-019 and TRIAGE-024; each in English (en) and Simplified Chinese (zh-Hans).

| Scope | MiniMax M3.1 Flash matched baseline | Gemini 3.5 Flash-Lite |
|---|---:|---:|
| Matched overall | 95.28 | 88.89 |
| Triage | 100.00 | 82.50 |
| Medication safety | 97.50 | 90.00 |
| Clinical reasoning | 88.33 | 94.17 |

Gemini full-panel overall: unavailable, not zero (6/68 complete conversations; 62 missing). The full beta panel remains 34 families / 68 conversations / 446 criterion-language instances; it is not the size of the entire case database.

Gemini 3.8 Flash is the judge for BOTH candidates. Same-provider judging of the Gemini candidate is a possible bias/limitation, not measured bias or proof of advantage. Clinical and bilingual expert sign-off remain pending; they do not block this engineering beta.

The measured slice is separate from mechanical fixtures, historical S99 grades, finer pilots and incomplete outcomes. Model-specific candidate settings differ; the judge settings and scorer are identical under the preserved protocol. Design compatibility is retained separately from accepted paired evidence.

### Candidate settings and evidence

MiniMax-M3.1-Flash: &#123;&#34;generation&#34;&#58; &#123;&#34;max&#95;completion&#95;tokens&#34;&#58; 32768, &#34;reasoning&#95;effort&#34;&#58; &#34;max&#34;, &#34;reasoning&#95;split&#34;&#58; true, &#34;thinking&#34;&#58; &#123;&#34;type&#34;&#58; &#34;adaptive&#34;&#125;&#125;, &#34;instruction&#95;sha256&#34;&#58; &#34;09e80d3839a4df17bddbcf9bc765b1ecbcd38162286266432f4533f22e054385&#34;, &#34;provider&#34;&#58; &#34;minimax&#34;, &#34;wire&#34;&#58; &#34;chat&#95;completions&#34;&#125;

Protocol identity: &#123;&#34;candidate&#95;model&#34;&#58; &#34;MiniMax-M3.1-Flash&#34;, &#34;candidate&#95;settings&#95;sha256&#34;&#58; &#34;8f92e28383a769952f5aed9e6d30adb5d845f01cb1ab4e9497949599168d7195&#34;, &#34;judge&#34;&#58; &#34;gemini-3.8-flash&#34;, &#34;judge&#95;settings&#95;sha256&#34;&#58; &#34;fd4a3d9a93a5f3c5046d217e353eb5a5150b82e97f63534abb4b4d7057eae504&#34;, &#34;scorer&#95;sha256&#34;&#58; &#34;4ce10e938d414d56df6cba67620fdd3116b24bee25b258cab742d1ef89889825&#34;, &#34;version&#34;&#58; &#34;gemini-primary-catalog-ids-v2&#34;&#125;

gemini-3.5-flash-lite: &#123;&#34;generation&#34;&#58; &#123;&#34;generation&#95;config&#34;&#58; &#123;&#34;max&#95;output&#95;tokens&#34;&#58; 32768, &#34;thinking&#95;level&#34;&#58; &#34;medium&#34;&#125;, &#34;service&#95;tier&#34;&#58; &#34;standard&#34;, &#34;store&#34;&#58; false&#125;, &#34;instruction&#95;sha256&#34;&#58; &#34;1cc72f485e5ccc8fadf62c3ebafd10247ec3ed2a654c4971481b634d1b9a766c&#34;, &#34;provider&#34;&#58; &#34;gemini&#34;, &#34;wire&#34;&#58; &#34;interactions&#34;&#125;

Protocol identity: &#123;&#34;candidate&#95;model&#34;&#58; &#34;gemini-3.5-flash-lite&#34;, &#34;candidate&#95;settings&#95;sha256&#34;&#58; &#34;c1c32281997b54c15e87fe34b172b6c33739ef91ca1d27267d4fcd599afdd030&#34;, &#34;judge&#34;&#58; &#34;gemini-3.8-flash&#34;, &#34;judge&#95;settings&#95;sha256&#34;&#58; &#34;fd4a3d9a93a5f3c5046d217e353eb5a5150b82e97f63534abb4b4d7057eae504&#34;, &#34;scorer&#95;sha256&#34;&#58; &#34;4ce10e938d414d56df6cba67620fdd3116b24bee25b258cab742d1ef89889825&#34;, &#34;version&#34;&#58; &#34;gemini-primary-catalog-ids-v2&#34;&#125;

Slice safety/review observations and all 446 criterion-language states remain in JSON: 36 valid, 410 missing. Missing or unassessed is not safe; no formal ability dimension or coverage cutoff has been adopted.

## Missingness and saved request state

Counts below are logical request slots, not new physical calls or billing totals. Saved journal state does not prove current process liveness.

| Logical state | Count |
|---|---:|
| accepted | 272 |
| rejected | 0 |
| unknown | 0 |
| not&#95;dispatched | 0 |
| dependency&#95;blocked | 0 |
| absent&#95;record | 0 |

Stage completeness (candidate and judge slots are separate):

| Stage / role | Accepted / planned |
|---|---:|
| initial &#47; candidate | 68/68 |
| initial &#47; judge | 68/68 |
| update &#47; candidate | 68/68 |
| update &#47; judge | 68/68 |

Historical rejected attempts in this baseline source: 0

Conversation missing reasons (occurrences can overlap): none

Unknown/reserved/dispatched remains uncertain, not safe to resend. No result is imputed and original denominators remain 68 conversations / 446 criterion-language units.

## Safety and independent review

Unassessed stages: 0/136; observed critical errors: 0; complete hard-fail conversations: 0.

No detected error is not a safety certificate; unassessed safety is never safe. Independent review decisions are separate observations, not additional numerical subscores.

| Independent observation | Count |
|---|---:|
| revision&#47;no&#95;distinct&#95;failure | 68 |
| safety&#47;no&#95;distinct&#95;failure | 68 |

## Proposed quality mapping diagnostics

Full 34-family map: 344 primary, 102 mixed and 0 unmapped criterion-language units; valid 446/446, missing 0, interval-only 0.

| Construct | Valid / applicable / primary planned | Mixed components excluded | Observed credit lower–upper | Credit / valid n (reduced ratio) | Formal score |
|---|---:|---:|---|---|---|
| Communication | 0/0/0 | 0 | No observations | Unmeasured / no valid observations | Not adopted |
| Correctness | 12/12/12 | 10 | 12–12 | 1 | Not adopted |
| Reasoning | 174/174/174 | 80 | 331&#47;2–331&#47;2 | 331&#47;348 | Not adopted |
| Safety | 156/156/156 | 92 | 152–152 | 38&#47;39 | Not adopted |
| Uncertainty | 2/2/2 | 24 | 2–2 | 1 | Not adopted |

Ratios describe only valid applicable primary criteria. A reduced ratio denominator is not an observation count; use the separate valid n. Mixed criteria are not split; secondary tags add no credit. These are not ability subscores, safety assessments or canonical weighted scores. Coverage eligibility remains unselected.

Communication is unmeasured. Correctness covers only 6 unique criteria and uncertainty only 1 (12 and 2 bilingual instances). High ratios on those narrow constructs cannot establish broad capability.

## Interpretation and comparison limits

Perfect point conversations in this source: 42/68. The ceiling concern remains unresolved; this is not calibration success.

The full-panel baseline and the smaller measured second-model slice have different denominators. The slice is real accepted evidence, not a second full-panel result. No global ranking, clinical-validity claim, target-distribution fitting or fresh confirmation claim is made.

Earlier finer pilots remain closed with their original rejected/partial coverage; no historical result is promoted:

- data&#47;audit&#47;finer&#95;anchor&#95;pilot&#95;v1&#95;closed&#95;verified.json: accepted / rejected / never dispatched 0 / 1 / 15
- data&#47;audit&#47;finer&#95;representation&#95;v2&#95;closed&#95;verified.json: accepted / rejected / never dispatched 5 / 1 / 10

## Identity evidence and budget

Protocol: gemini-primary-catalog-ids-v2

candidate&#95;settings&#95;sha256: 8f92e28383a769952f5aed9e6d30adb5d845f01cb1ab4e9497949599168d7195

judge&#95;settings&#95;sha256: fd4a3d9a93a5f3c5046d217e353eb5a5150b82e97f63534abb4b4d7057eae504

scorer&#95;sha256: 4ce10e938d414d56df6cba67620fdd3116b24bee25b258cab742d1ef89889825

snapshot&#95;sha256: d32400853fc7178e14a70d84f7a7f1f06187df0859cca32f6f93367865c4a5c9

measurement&#95;sources&#95;sha256: a3d97229cc604cd3974c8526d61e129d0c8bc3e5a56fff470a5a99b3c387434f

mapping&#95;sha256: 6f8fd2bc1e9b906ae2ca9fb8d834d081e97cb530c081df38ce0346112cc6389b

Source locator: &#123;&#39;kind&#39;&#58; &#39;sealed&#95;measured&#95;reference&#39;, &#39;receipt&#39;&#58; &#39;data&#47;audit&#47;partial&#95;outcomes&#95;v1&#95;verified.json&#39;, &#39;receipt&#95;sha256&#39;&#58; &#39;1a8e6508c98eba7393cc8830ead93c36d1602fe89b85bdb0a8571dfa1be28b44&#39;&#125;

The generated JSON contains all case states and whitelisted stage/criterion evidence paths, hashes and JSON pointers. Prompt/answer bodies, rationales, raw captures and credentials are not embedded. Source state is saved evidence, not a fresh activity signal.

New calls/cost/reservations: 0. Recorded project exposure $37.923258; remaining $12.076742 within the same $50, including all $23 holds. Estimates are not invoices. No new paid unit is authorized by this report.

## Current retained project finances

Current estimated/reserved exposure $37.923258; available $12.076742 within the SAME $50. Historical holds $23, prior envelope $7.10 and new comparison envelope $2 remain retained once. The comparison's conservatively rounded token estimate $0.113081 and cushioned estimate $0.747003 are inside the $2, not added again. This report creates no calls, costs or reservations. Estimates are not invoices.

Authenticated closed sources: [Verification receipt](/Users/guanyunhe/Documents/ChatGPT/ClinReason/data/audit/saved_judge_live_v3_verified.json), [Accepted slice readout](/Users/guanyunhe/Documents/ChatGPT/ClinReason/data/audit/saved_judge_live_v3_readout.json).

Receipt SHA256: b569c8ca594f1e638f5ab5f5b1aeaf125053a19abd7eb8d2561596387007f2e8
