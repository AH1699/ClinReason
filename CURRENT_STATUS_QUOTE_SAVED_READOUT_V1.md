# Current increment: sealed quote-observation readout

Implemented: read the six existing inert quote-v3 archives without restoring an
isolated runner, registration, supplier or credentials. Reuses the maintained
observation comparator and saved historical score renderer. No new model study.

Runnable: `PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.beta_quote_saved_v1`.
Add `--language zh-Hans`, `--scenario rejected` or `--json` as needed.

Verified: 18 focused tests, including eight old score/closed-report regressions.
42 byte-preserving archive/origin copies retained. New protocol is explicit;
raw responses, observations, provenance, unknown/rejected/unsent distinctions,
fixed denominators and usage separation remain visible. Historical scores and
the original closed Google rejection are unchanged. New scores remain null.

No paid calls, real installation, ledger mutation, charge settlement, retry,
resume, scanner change, category patch or historical score tuning. Increment
cost/reservation $0; preserved allowance $2 held/$48 available, with all old
liabilities and the original $5 unresolved hold retained. No partner API blocker.

Boundary: this makes sealed software-test evidence usable, not real model or
clinical validation. It does not establish live provider compliance or calibrated
scores. Current balances and sending rights are not derived from archived copies.

Details: `docs/QUOTE_SAVED_READOUT_V1_EN.md` and `_ZH.md`.
Receipt: `data/audit/quote_saved_readout_v1_verified.json`.
