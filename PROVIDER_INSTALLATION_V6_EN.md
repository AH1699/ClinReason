# Provider preparation and exact operator handoff — not activated

November 9, 2026. Native turn `01a1c051-c7d3-7950-aaa1-d46718bd1ec4`.

The bounded preparation milestone is complete: **16/16 checks passed once** in
8.465 seconds, with no failures, errors, skips or unrun checks. There were zero
new benchmark lifecycles, installations, request claims, simulated sends or paid
calls. No credential or secure-setting value was read. Historical scores and
the v4 failed unit remain unchanged.

## What is implemented

[The preparation module](benchmark/partner_beta/provider_installation_v6.py)
creates non-secret, explicitly unactivated plans and validates exact account,
project, model, endpoint, API shape, ordinary serialized request bytes, pricing
binding and saved report origin. It reuses v5's concrete coordinator validation,
the existing HTTP profile/limits, ordinary encoding and canonical saved reader.
There is no new scorer, renderer, accounting algorithm or HTTP client.

The public saved inspector authenticates an existing v5 report before joining its
request bytes to the durable claim. This does not turn a consumed request into a
send permit. `PreparedWire` is data, not authority. Caller flags, hashes, paths or
draft-plan IDs cannot activate anything.

`ApplicationInstallationResolver` and `AccountBoundAttempt.exchange` deliberately
deny production use before storage, credentials or transport. The latter is a
reserved entry-point boundary, **not a functioning live sender**. Real installation,
secure credential resolution and live transport wiring are not implemented or
enabled by this milestone. Do not try to activate them by changing a boolean,
populating a module dictionary or copying a historical receipt.

## 1. Safe local preparation available now

From `/Users/guanyunhe/Documents/ChatGPT/ClinReason`:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.provider_installation_v6 plan --provider google
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.provider_installation_v6 plan --provider minimax
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.provider_installation_v6 plan --provider partner
```

These commands print draft metadata and blockers. They read current non-secret
liability metadata but do not create a store, register an account, read credentials,
reserve money or contact a provider. Endpoint, model, account, credential binding
and current-price evidence start as `null`, not invented defaults. The draft IDs
`install-v6-google-unactivated`, `install-v6-minimax-unactivated` and
`install-v6-partner-unactivated` are not execution or installation identities.

To inspect already completed evidence without resending it:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.provider_installation_v6 inspect-saved --run project-v5-neutral --request-id 1e4fb0afafb3e15532da5635c4dfb1ab2f5892aa333fbf34b5977b9dfb2caa5f
```

The output contains non-secret binding metadata and byte hashes, not credentials
or a dispatch grant. It explicitly labels historical budget and pricing bindings.

## 2. Required provider/account/API packet

Before a future installation, collect the following **non-secret** information.
Do not put API keys in chat, these plans, fixtures, source control or reports.

| Item | Exact information to supply or verify |
|---|---|
| Account | Provider, stable account/project or billing-scope identifier, owner and model entitlement; current readiness/funding confirmation |
| Route | Exact HTTPS hostname, port and request path; API version; region/data-routing restrictions; no inline credentials or automatic endpoint substitution |
| Model | Exact requested model/version and expected returned identity, including any documented alias behavior |
| Request | Protocol/schema, authentication header style, system/user/assistant roles, two-turn history, output limit, non-streaming behavior, tools/refusal behavior |
| Response | Redacted example success and failure responses; finish/completeness indicators, text extraction and model identity |
| Usage | Input/output, reasoning/thought and cache counters; what is billed; missing/partial usage and extra fees |
| Limits | Maximum context/output, timeout/rate limits and response size; the existing candidate contract uses 32,768 output tokens and a bounded timeout/capture size |
| Prices | Current official model/account-applicable rates, currency, observation/expiry, all billed token categories and reasonable fee/unknown-charge margin |
| Data | Exact authorized benchmark material and retention/use restrictions for this account and role; no private clinical records included by default |

Known background authority covers Google and MiniMax for the project's synthetic
cases, generated answers and scoring materials within the same additional $50.
It does not establish today's account entitlement, endpoint compatibility or price.
It also does not override this increment's explicit prohibition on activation.
Do not require fresh user approval for every ordinary call once a later, properly
scoped activation increment can use that standing authority.

The partner's endpoint, model/version, API specification, authentication contract,
capabilities, usage semantics and applicable data conditions remain **unknown**.
Obtain that packet through the authorized coordinator; no partner was contacted.

### Preserve the role-specific data boundary

| Recipient | Material needed |
|---|---|
| Candidate model under test | Only instructions, the currently visible case stage and permitted prior conversation; not future hidden updates or reference answers |
| Existing judge route | The relevant case/answer plus reference labels and judge instructions under the frozen judging protocol |
| Local report | Scores, coverage, uncertainty, provenance and non-secret usage/cost metadata; never keys |

The canonical candidate codec currently admits chat-completions. The judge uses
the existing Google Interactions path. An earlier separate Google-candidate path
exists, but it is not automatically a compatible canonical candidate adapter.
MiniMax or a partner must also match the actual request/response/usage contract;
provider name alone is not proof. If the supplied API is native Google,
Anthropic-style, streaming-only or otherwise different, make an explicit adapter
decision and test it additively. Do not silently reinterpret fields or alter the
scoring/comparison protocol.

## 3. Installation and secure-access decisions — not performed

The exact unresolved operator decision is:

> Which application-owned installation mechanism will supply the real project
> store/lock identity and the opaque provider/account/credential handle, and who
> owns that mechanism?

There is currently no enabled real installation mechanism in this path. Resolve
that decision in a separately scoped integration before doing any of the steps
below. A JSON permission record, caller hash or synthetic test installation is not
an answer. Do not create a signing service or change host security settings merely
to satisfy this checklist.

1. Bind the actual project root, file ownership/identity and common coordinator
   lock through trusted application code. Preserve and reconcile the existing
   liability inventory; never initialize an empty ledger as a fresh $50 budget.
2. Bind the exact account, model, endpoint, API/authentication style, settings,
   data scope, full plan, source/scorer/policy and verified current price evidence
   to that installation. Mark unsupported or unverified items as blocking.
3. Select an existing approved secure credential supplier and bind its opaque
   account handle. Credential/access creation, configuration or reading requires
   a separately permitted step; none occurred here. Do not reuse historical
   closed-unit credential bindings as new authority.
4. Integrate the actual non-fixture authority with the same concrete coordinator
   and existing HTTP attempt mechanism. The tested v5 installation and contracts
   were isolated/synthetic; they cannot be promoted by flipping `fixture_only`.
   Keep atomic eligibility plus claim insertion, consistent lock order, durable
   dispatch intent, bounded capture and ordinary codecs.
5. Ensure the same binding reaches outer envelopes, request claims, response
   captures and retained reports. Refuse mismatched account/model/endpoint,
   source/settings/prices, stale evidence or unverified installation before any
   credential callback or send. No SDK retries, fallback or silent route changes.

These are future implementation/access actions, not commands executed by the
draft planner. Actual activation is currently **denied by design**, not an
attempted provider failure or an uncertain paid request.

## 4. Future financial admission and first real run — not performed

After a later scoped activation assignment permits it:

1. Refresh current actual liabilities, all held and unknown-charge amounts, and
   official account-applicable prices. Use actual returned token usage plus a
   practical conservative margin. Billing exports are not a prerequisite; an
   estimate must never be represented as an invoice.
2. Select an explicit bounded traversal and reserve sufficient estimated exposure
   inside the same $50 project cap. Retain all prior holds, including the original
   $5. Count child allocations inside the outer envelope, not again on top.
3. Preserve the original 68-conversation/272-stage plan, source/scorer/judge and
   settings. Limit traversal rather than changing the denominator. Use fresh
   identities; never resume/reuse uncertain, consumed or completed v4/v5 calls.
4. Immediately before admission, verify installation/account/data/pricing/time
   and cap bindings. Claim eligibility and identity atomically before credentials
   or transport. Use the existing bounded, single-attempt capture/codec path.
5. On unknown delivery/cost or lost commit acknowledgement, stop and reconcile
   durable records. Preserve the claim/hold; do not recreate a send permission.
   Stop before any charge/uncertainty risks the remaining cap.
6. Close and independently replay saved results. Keep missing values separate
   from zero, preserve intervals, original category/language floors and common
   comparison denominators. Do not publish a headline when coverage is ineligible.

No such run or financial admission was performed. No additional budget was
requested or created. Current exposure remains **$39.923258 estimated/reserved**;
**$10.076742 remains** of the same $50. New spending, reservations and releases
are all $0.

## Verification and remaining limits

[Test log](data/audit/provider_installation_v6_tests.txt) ·
[Structured readout and draft plans](data/audit/provider_installation_v6_readout.json) ·
[Verification receipt](data/audit/provider_installation_v6_verified.json).

Receipt SHA256:
`5febb2cdfd197efad0bb72a423c57f76bc6be3f6a84f490006cb160ea5e15787`.
It binds eight new artifacts and verifies 2,390 protected files, all 24 real
ledgers, the 1,659-file candidate tree and recovered 13-file package unchanged.
Twenty-two execution/network/settings/credential boundaries had zero calls;
the only SQL access was 12 immutable reads of the exact accepted v5 archives.
No stopped witness/outcome product or harness was imported or run.

No blocker remains for this non-activated preparation milestone. Real installation,
secure access, fresh account/pricing verification and the unknown partner contract
remain prerequisites for live integration. This is not real-provider/account/model
compatibility, production readiness or hostile-host attestation. CC has the
handoff. No automatic successor was started; do not rerun the one-shot verifier.
