# Beta progress — semantic observation closeout

Status date: November 10, 2026, California time (November 11 UTC).

## Working beta pieces

- The small offline example separates observable criterion components, qualifying conditions, uncertainty and missing reviews. Its three authored situations are matching annotations, an uncertain observation and a missing review. These are wiring examples, not model results: `reports/beta_observations_v2/EXAMPLE_EN.md` and `EXAMPLE_ZH.md`.
- `python3 -m scripts.beta_saved_scores_v1` displays saved overall/category scores and coverage without a provider, partner API, credentials or current ledger. Add `--language zh-Hans` or `--json`. Historical scores are not recalculated. Gemini's three missing criterion positions remain missing; its overall and triage scores remain withheld. Different test conditions preclude ranking.
- Component observations are still separate from official scores. No target-score rescaling, category patch or clinical-validation claim has been made.

## Closed bounded test

The separately authorized native unit `semantic-development-unit-v1-001` sent **2 of 3** planned requests and stopped on review rejection. MiniMax M3.1 Flash supplied an accepted candidate answer. Google Gemini 3.8 Flash returned HTTP 200, but its review was rejected. The MiniMax M3 review was **never dispatched**. There are **0/2 usable reviews**, not two zero scores; all eight feature comparisons remain unresolved.

Google's output had a Markdown JSON fence. A diagnostic removing only that envelope still failed the unchanged exact-citation validator. No repaired review, score, retry, replacement, resume or successor was created. This is an output/evidence-contract failure, not evidence of a funding or partner-API failure.

Current terminal narrative and diagnostic: `reports/semantic_native_v1_closeout/`. The original generation under `reports/semantic_native_v1/` and its frozen source remain intact. Its sentence implying MiniMax supplied a review is superseded by the closeout's explicit planned-versus-actual role table. This is a factual narrative correction only.

## Budget at closeout

Actual token usage supports an estimated **$0.041690**. With conservative fee/margin allowance, child exposure is **$0.074197**, contained inside a retained **$2.000000** unit envelope. New additional allowance: **$50**, estimated/reserved exposure **$2**, remaining **$48**. These are estimates, not invoices; the saved snapshot is not a later live balance.

Prior estimated/reserved exposure **$41.923258** is unchanged, including the original **$5** unresolved-charge hold. The old uncertain A1 request remains blocked from resend. No old headroom was transferred. Combined monitoring is **$43.923258**; children are not counted twice. Neither this diagnosis nor the closeout made paid calls.

## Verification and next useful work

The launch's original offline acceptance records 14 passing tests, followed by one passing entry-order regression test. The final closeout runs 13 focused offline report/missing-score/attribution tests; these overlap earlier tests and are not claimed as an independent total. It authenticates the exact closed archive and checks that closeout itself did not change the ledger. Historical scores, original reports, original acceptance artifacts and 16 prior artifacts retain their hashes. Of 69 prior bindings, 68 retain their bytes; the one live-ledger binding legitimately advanced with this test. Its original bytes are preserved in the closed parent archive, and every original table row plus the exact event prefix is checked against the new archive. Receipt: `data/audit/semantic_native_v1_closeout.json`.

Next work is **offline** structured-output and citation-contract compatibility testing using explicitly labeled fixtures, plus profiling slow local guard checks. Preserve all frozen execution and scoring sources. Do not retroactively accept this rejected review or infer semantic correctness from a valid JSON shape. Any future measurement protocol must be separately versioned and cannot claim this exposed case as untouched confirmation. No successor paid unit is part of this closeout.

Actual blocker: this unit produced no usable reviewer observations, so it cannot validate component scoring or inter-reviewer agreement. It does not block the saved-score/category/missing-score beta view. Clinical signoff remains deferred; a partner API is not required for this local workflow.
