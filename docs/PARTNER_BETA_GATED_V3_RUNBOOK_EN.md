# Partner runner gated transport and budget controls

The versioned entrypoint is `scripts.partner_beta_gated_v3`. It now connects the configurable Gemini-v2 workflow to one transport, admission and cross-unit accounting route. **Live dispatch is closed.** The delivered execution used mocked HTTP and a temporary ledger, then preserved the closed evidence for read-only replay.

## Implemented, disabled and unverified

| Layer | Current state |
|---|---|
| Candidate and judge workflow | Reuses the frozen shared context, candidate adapter, Gemini-v2 decoder and S36/S99 scorecards. Same 34 families, two languages, two stages, weights, safety rules and complete-input denominators. |
| Production-facing validation | Exact intent, candidate endpoint/model/settings, judge contract, account, price/fees evidence, expiry, request/time limits and ledger-location checks are implemented. Fictional descriptors exercise these checks without granting authority. |
| Operator binding | The public `run` command delegates to `run_authorized`, resolves an exact aggregate-ledger/intent/provider binding and uses the same `execute_unit` and `HTTPAttempt` engine as the mocked route. |
| Durable accounting | Atomic claims, cross-unit and cross-intent exposure, permanent logical/physical identities, retained uncertainty and global recovery limits are implemented and tested in isolated ledgers. |
| Real admission and credentials | Both the trusted production-intent registry and secure credential-provider registry are empty. The default production command denies before configuration reads, database access, credential lookup or sockets. No production authority or provider has been installed. |
| Real compatibility | Partner-specific response semantics, access, prices and operational limits remain unavailable and unverified. No actual provider request was made in this milestone. |

The earlier controller, independent mock rehearsals, real v2 run and historical scripts are unchanged. This is a separately versioned successor, not an in-place alteration of their hash-bound sources.

## Local commands

Use `/Users/guanyunhe/Documents/ChatGPT/ClinReason` as the working directory. The [example configuration](/Users/guanyunhe/Documents/ChatGPT/ClinReason/config/partner_beta_gated_v3.example.json) contains no credentials, real endpoint or real partner quote.

For a fresh mock HTTP rehearsal, create a system temporary directory and resolve its physical path:

```sh
clinreason_mock_root="$(mktemp -d)"
clinreason_mock_root="$(cd "$clinreason_mock_root" && pwd -P)"
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partner_beta_gated_v3 rehearse --directory "$clinreason_mock_root/flow" --candidate-config config/partner_beta_gated_v3.example.json
```

`init-mock` freezes an intent without requests. `unit-mock --unit <new-name>` can process genuinely unclaimed work in that same temporary project. It cannot reopen a closed unit, resend a claimed slot, reset an intent budget or recovery allowance, or proceed past unresolved liability. There is no automatic next unit. These commands are local tests, not paid authority.

The delivered full-flow journal was copied after closure to an archived evidence location. The mock runtime refuses writes there. Inspect it without rerunning:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partner_beta_gated_v3 report --directory work/partner-beta-gated-v3/rehearsal-002
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partner_beta_gated_v3_analysis --directory work/partner-beta-gated-v3/rehearsal-002 --language en
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partner_beta_gated_v3_analysis --directory work/partner-beta-gated-v3/rehearsal-002 --language zh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partner_beta_gated_v3_analysis --directory work/partner-beta-gated-v3/rehearsal-002 --language json
```

The JSON analysis includes exact overall/category/language scorecards, case cells and their original interval/safety metadata. Text output is a display view, not a second scorer. Writable mock ledgers are confined to resolved system temporary paths; the archived evidence cannot be resumed through the mock commands.

## Admission and no-resend protection

The real-facing binding facade must first resolve a code-owned, exact authorized intent and an installed secure provider reference. A caller-supplied `approved` flag, intent ID or successful validation result cannot create trust. Configuration and value validation are not proof that a price source or account is authentic. The current empty registries make production admission impossible.

The common attempt path performs atomic identity, dependency, budget and deadline admission **before a credential callback or socket**. It then captures exactly one HTTP response, without SDK retries, redirect fallback or replacement requests. Candidate transport limits come from its bound configuration; Gemini judge limits remain fixed at 240 seconds and 2,097,152 response bytes, including deadline admission. A candidate's smaller timeout or byte limit cannot change the judge's limits.

An initial logical ID is independent of unit name, runtime window, process, expiry and budget settings. Physical attempt IDs add only the permitted attempt number. The project overlay seeds 599 blocked historical identity/alias entries, including the completed real-v2 calls and unresolved original request 470. Those entries are not an additional expense: their commitments are already in the preserved baseline.

Timeouts, incomplete/oversized bodies, interruption, missing usage, unresolved fees and unexpected liability keep conservative commitments and stop new admission. A known credential/configuration failure before dispatch is recorded as `not_sent`, not uncertain delivery; its claim and reserve remain consumed, and it is not automatically retried. Abandoned reservations are never treated as free unsent work.

Only confirmed malformed new judge output can use the frozen v2 exception: the same bytes, a linked distinct physical ID, at most one recovery per slot and six across the entire frozen intent shared by all units. The first valid result is retained. Candidates, valid low scores, disagreements, completed requests and uncertain attempts are not retried. New unit IDs cannot reset these limits.

## Budget policy

The same $50 allowance remains in force. Real estimated-and-reserved exposure is **$28.708905**, with **$21.291095 remaining**. All prior $23 holds remain, including the original $5 reservation. The old $5 real-v2 execution envelope is closed and does not authorize another run.

The overlay adds every new intent/unit's commitments to the anchored baseline, rather than giving each unit a fresh $50. It checks unit, whole-intent and cumulative exposure before sending. Hash-chain and commitment checks run before subsequent admission as well as during replay. Unexpected liability is retained even if it exceeds a simulated limit; it is not clamped down to conceal a breach.

The example's $8 intent and $5 unit ceilings, rates and account are **fictional test inputs**, not a paid allocation, published partner prices or evidence of funding. The full mock flow records $2.777120 in simulated additional estimated/reserved exposure; its simulated combined scenario is $31.486025. Neither changes the real ledger. Practical token/fee estimates are not invoices, and billing exports are not a prerequisite for ordinary progress.

## Verification result

After correcting wrong-model reservation handling, the final full mocked HTTP flow completed **272/272 accepted primary jobs**: 136 fresh candidate stages and 136 v2 judgments. No historical answers were reused; there were no recoveries, rejected/unknown jobs or missing scores. All 68 planned bilingual cells have complete fixture scores. Mechanical partial-status fixtures display 50.00 overall and in each category; these are not measured model scores or calibration evidence.

The targeted transport/admission/accounting suite passed 33 tests. Another 75 selected retained shared-controller, public-CLI and Gemini-v2 tests passed, as did four read-only report-view tests. These are scoped checks; the full repository suite was not run. No scoring/category patch, prospective coverage-policy adoption, clinical review or model ranking occurred.

The first full-flow draft is retained at `rehearsal-001`, with its exact source snapshot in `rehearsal-001-source` and its pre-change replay receipt. It was superseded after fixing wrong-model accounting: a response from a different model now keeps the full reserve instead of being priced using the requested model's tariff. A deadline failure before dispatch is also recorded as known-not-sent. `rehearsal-002` is the corrected final evidence. The old draft is not overwritten or resumed; current-source replay is not expected to satisfy its earlier source hashes.

## Remaining real integration requirements

The gating, value-validation, storage-binding and common HTTP orchestration interfaces now exist. What remains is to bind them to **actual evidence and access**: the partner endpoint/model/API contract, authentication mechanism, account readiness, published current prices including fee uncertainty, usage semantics, rate/context/output limits, and a secure credential-provider implementation. These cannot be inferred from a chat-completions-like shape.

After those inputs are available, resolve an exact bounded intent under the owner's existing project authority, keep all cumulative commitments, and perform a limited live end-to-end compatibility check. Routine in-scope work does not need a new manual owner-approval gate; incomplete access or unsafe exposure still blocks admission. Trusted registrations must not be replaced by editable config booleans.

Partner access remains targeted for November 10, 2026 at 5 p.m. New York; the beta milestone is November 12 at 8:24 p.m. New York (November 13, 01:24 UTC). Clinical review is deferred for the beta. The known high-score/ceiling concern remains; this engineering milestone does not establish clinical calibration or cross-model comparability.

See the [verification receipt](/Users/guanyunhe/Documents/ChatGPT/ClinReason/data/audit/partner_beta_gated_v3_verified.json) and [task status](/Users/guanyunhe/Documents/ChatGPT/ClinReason/CURRENT_STATUS_GATED_V3.md).
