# Saved-answer judge unit: beta comparison

This increment adds a way to judge existing Gemini 3.5 Flash-Lite answers with
the same Gemini-primary v2 contract used for the MiniMax M3.1 Flash baseline.
It does not regenerate candidate answers, change the scoring rubric or repair
historical judgments.

## Scope and current gate

The fixed scope is 12 new judge requests for six conversations: MEDSAFE-015,
REASON-019 and TRIAGE-024, each in English and Chinese, initial and update stages.
The original S74 answers and all old calls remain consumed and immutable.

The execution integration and bilingual readout passed 22 distinct focused
checks. One actual-history, inert-HTTP rehearsal took 256.885 seconds including
admission, one accepted mechanical response and a deliberate cleanup stop.
It overlapped the test suite; it is not isolated provider latency or a worst-case
guarantee. The real binding remains unset until the readiness record is sealed.
An offline pass is not a paid admission, and a paid admission is not evidence
that a request reached Google. Those milestones are recorded separately.

## Budget

Before this unit, estimated and reserved exposure is **$35.923258** of the same
additional $50 budget, leaving **$14.076742**. This includes all $23 of historical
holds, including the original $5, and the previous unit's full $7.10 envelope.
No historical hold is released here.

At most $2 is retained for this one unit. Each next request is allocated inside
that envelope; accepted coherent token usage settles that child allocation. The
outer envelope is not added a second time. If fully retained, total monitoring is
$37.923258 and partner headroom is $12.076742. Completion of all 12 is not promised.

The request scenario reuses v2's `4 × serialized UTF-8 bytes + 8,192` input tokens
and 65,536 output-plus-thinking tokens, priced at current published rates, then
adds 30% and $0.05. This is deliberately identified separately from the broader
131,072-token / $0.10 scoping example. Actual coherent input, output and thought
usage uses the same fee cushion; unknown or unexpected charges retain the
allocation and stop the unit. Neither calculation is an invoice or provider
billing guarantee. No billing export is required to proceed.

Official public evidence was refreshed on November 7: [Google pricing](https://ai.google.dev/gemini-api/docs/pricing)
and the [Interactions API](https://aistudio.google.com/api-reference/interactions-api).
The saved evidence distinguishes failed page extraction from successful direct
public retrieval; no inference or account preflight was used.

## Execution safeguards

The new files are explicitly bound to a separate coordinator while using the
existing project-wide lock. Historical accounting is derived afresh from the
closed records: 800 importer-preservation bindings plus 51 policy dependencies,
with all 20 historical SQL ledgers hashed and inspected. Exact own files and
active rollback journals are checked separately; arbitrary files are not ignored.

Each request has a durable unique identity and payload hash. A completed,
uncertain or colliding identity cannot be sent again. One request is in flight.
There is no retry, fallback, refill, replacement, resume or automatic successor.
The frozen one-hour deadline must leave room for the full 240-second request
timeout and conservative local validation work before dispatch. A complete
response is preserved even if post-response checks reject it.

## Reading the result

The readable report presents the matched six conversations, their existing
baseline scores, new scores and difference bounds. A separate evidence-status
field distinguishes the original design-compatibility check from actual paired
measurements. Fixtures are always labeled mechanical, not model performance.

Missing judgments remain missing. Incomplete slice overall scores stay
unavailable. Intervals retain scoring ambiguity; there is no midpoint, confidence
interval, imposed target score, coverage cutoff or model ranking. The complete
benchmark remains 34 families / 68 conversations / 446 criterion-language units.
Safety observations and review flags remain available beside the numbers.
Clinical and bilingual expert sign-off are still pending, and exposed confirmation
cases are not treated as a new holdout.

After a verified terminal record, the read-only entry is:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.saved_judge_v1 replay --language en
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.saved_judge_v1 replay --language zh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.saved_judge_v1 replay --language json
```

The `run` command accepts no alternate model, cases, budget or retry options and
denies before I/O while its one-unit binding is unset. It must never be used to
resume a stopped unit.
