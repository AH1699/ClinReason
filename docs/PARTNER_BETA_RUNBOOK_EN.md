# Partner beta — local runbook

This is an internal engineering beta, not a clinically validated benchmark. The adopted panel is 34 families × two languages × two conversation stages. One candidate plus two judges normally needs 408 requests. The new $50 aggregate hard cap applies to all new work, including uncertain charges; the historical $35 stopping policy does not apply to this series.

## What works offline now

From `/Users/guanyunhe/Documents/ChatGPT/ClinReason`, create a fresh fixture directory:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partner_beta rehearse --directory work/partner-beta-v1/my-fixture-run
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partner_beta status --directory work/partner-beta-v1/my-fixture-run
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partner_beta report --directory work/partner-beta-v1/my-fixture-run
```

The outputs are `manifest.json`, a per-job journal, a separate simulation ledger, `fixture-analysis.json` and English/Chinese analysis documents. Fixture numbers test arithmetic only. They are not Gemini, MiniMax or partner scores and do not consume the real budget.

To test stopping between fixture requests, use `--max-fixture-calls 6`, then `continue-offline` with the same directory. Only unattempted jobs continue. Do not delete failed/unknown records or rerun an uncertain request. The bounded operational commands below now wrap the live step API; the current empty proof bundle prevents real dispatch.

## Bounded command rehearsal — no network or real account

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partner_beta rehearse-command --candidate-config config/partner_beta_reference_v1.json --directory work/partner-beta-v1/my-command-fixture --max-jobs 408 --max-seconds 3600
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partner_beta status --directory work/partner-beta-v1/my-command-fixture
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partner_beta report --directory work/partner-beta-v1/my-command-fixture
```

This exercises the same controller and both HTTP response decoders using deterministic in-process responses. It has its own simulation ledger and never looks up real credentials or opens a socket. `continue-command-fixture` explicitly continues only unattempted fixture work. Fault options on a fresh rehearsal include `--mock-fault timeout`, `interrupt`, `rate_limit`, `missing_usage`, `malformed` or `release_unproven`, with an optional zero-based `--mock-fault-job`.

## Prepare the reference run without sending anything

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partner_beta start-live --candidate-config config/partner_beta_reference_v1.json --directory work/partner-beta-v1/my-reference-dry --profile-bundle config/partner_beta_proofs.template.json --max-jobs 60 --max-seconds 3600 --dry-run
```

Preparation freezes the adopted sources and builds the next public request. It does not load a key, contact an account, reserve money or prove provider compatibility. A fresh directory is required; never overwrite an existing run. MiniMax M3.1 Flash was selected as the first reference before new outputs. Judges remain Gemini 3.8 Flash and MiniMax M3.

With the supplied empty template this command ends as `billing_proof_required`. That is the expected safe result, not a failed paid attempt. The current retained reference freeze is `reference-002`; `reference-001` is preserved as superseded/unrun with zero attempts, not overwritten. Use `continue-live` for an existing current freeze, never `start-live` again on the same directory.

## Before live execution

`start-live` and `continue-live` run a bounded foreground loop atop the single-step API. They are tested with mocked HTTP only, not a verified live partner integration. Both require explicit `--max-jobs` (1–408), `--max-seconds` (1–3600) and `--profile-bundle`. `--bucket` defaults to `reference`; use `partner` for the partner allocation. Logical dependency skips count toward the job limit and are not refilled. The time limit is checked between requests, with the socket timeout shortened to remaining time; DNS/OS and final-response work can still overrun wall time. It is not a hard process-kill guarantee. The USD50 financial cap is unchanged.

The bundle may contain `exact_payload_profiles`, keyed by the exact payload SHA256, or `global_envelopes` backed by an audited `global_binding_review`. Global binding requires the documented provider-enforced method, explicit whole-request/overhead scope, model/endpoint identity, source evidence and a narrow plain-text applicability guard. It may attach the exact payload hash to that already-reviewed global envelope, but cannot retarget an exact token count or tokenizer receipt. The CLI never manufactures source evidence. No complete real profile is shipped; do not turn a template “verified” merely by editing flags.

Only after proof and authority checks does live mode read `GEMINI_API_KEY` / `MINIMAX_API_KEY` from the process environment, or the frozen partner adapter's environment-variable name. It does not automatically source `.env.local` or store keys. This offline implementation batch did not read those keys. Keep `--dry-run` while checking configuration; removing it is potentially paid and remains subject to the existing authority and complete proof.

The maximum-liability profile must establish input/system/schema overhead, total thinking plus visible output and applicable price/tier/fees/tax/rounding. It must bind the actual payload, endpoint and model. Usage-to-charge semantics are separately needed to release part of that maximum, not to proceed while retaining the entire proved amount. See [billing review](../data/audit/partner_beta_billing_review_v1.json) and the distinction below. Once the maximum is verified under the existing mandate, another routine approval is not needed. No diagnostic request should be sent just to discover whether a hard cap works.

The real ledger is `work/partner-beta-v1/budget.sqlite`. It makes an atomic full-maximum reservation before a single HTTPS POST. There are no retries, redirects or fallbacks. A known pre-send refusal records zero new calls and leaves the job unconsumed. A preflight quote can be renewed only if its request identity has never acquired a reservation. After dispatch, uncertain delivery or unexpectedly missing/inconsistent usage retains the full bound and stops progression. Access/rate-limit denials and interruptions also stop. Never reset the ledger or erase a journal to continue.

Maximum liability and releasing a reservation are separate questions. If the full maximum is genuinely proved but usage-to-charge semantics are deliberately unverified, a valid captured answer may be retained while its **entire maximum remains committed**. Later independent jobs may proceed only within the aggregate/allocation headroom; no amount is silently released. Unexpected usage failure after claiming verified semantics stops for reconciliation instead.

Each invocation saves its bounds, immutable progress events and `terminal.json` in `invocations/NNNN/`. Nothing schedules or automatically resumes a paid job. After `job_limit`, `time_limit`, missing proof or a known pre-send refusal, an explicit continuation revalidates saved evidence and ledger commitments and visits only unattempted positions. Missing terminal records, unknown delivery, unexpected charges, access denial or interruption require reconciliation; repeating the command does not bypass them. `status` is a saved observation, not process liveness. An open/incomplete record is not by itself proof of a failed process.

Reconciled usage may narrow a reservation to a conservative charge upper bound. That is not a provider invoice. Account-wide charges outside this project are not verified by the local ledger. If observed costs violate a proved bound, preserve the charge and halt; the software cannot guarantee a provider will obey its published contract.

## Partner configuration when access arrives

Use `config/partner_adapter.template.json` as a non-secret shape reference. The wrapper passed to `prepare-live` contains `provider: partner`, the exact `model`, and `adapter: {…}`. The adapter needs the authorized HTTPS endpoint, API shape, model, environment-variable name, output cap, timeout and capture limit. No key belongs in JSON, Git or chat.

The chat-completions shape is an assumption, not a compatibility claim. Confirm new persistent partner access at action time, then adapt and test the actual response/usage contract. Target access by November 10 at 5 p.m. New York; later access compresses validation. Delivery remains November 12 at 8:24 p.m. New York, explicitly fixture-only if live integration cannot be completed safely.

## Read scores and reports

`status` and `report` also inspect prospective journals without sending requests; use the terminal record plus replay for a closed-run verification. Live report snapshots go under `reports/<content-hash>/`; earlier snapshots are never overwritten. Reports include separate judge scorecards, overall and three clinical categories, language breakdowns, case-level evidence, missingness, provisional safety flags and descriptive judge/language differences. Full overall points require all 68 qualified case-language points for that judge. Missing is not zero and no denominator is silently reduced. Mock-command reports explicitly retain `measured_model_scores: null`.

Historical results are attached unchanged and labelled separately. The original 16-family study has 293/320 usable first scores; S99 has 241/680 reusable positions across 34 families and no complete historical overall. Do not rank a new complete panel against an incomplete historic overall. Do not tune on exposed confirmation or partner outputs. Clinical review is later, and model-average targets do not drive arithmetic.
