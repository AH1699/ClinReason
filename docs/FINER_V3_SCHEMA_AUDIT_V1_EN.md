# Finer v3: what the provider documentation establishes

November 7, 2026. This is an offline compatibility inventory, not a schema change,
successful provider test, price renewal or scoring adoption.

## Finding

The frozen plan contains **16 payloads: 12 unique primary payloads and four
byte-identical repeats** (positions 12–15 repeat 0, 3, 5 and 10; zero-based).
The request envelope is documented. Most individual schema keywords are also
documented. **The exact regex and the complete nested schemas remain unverified.**
No explicit incompatibility with this Interactions contract was established by
the official material retrieved. Absence from a support list is not proof that a
feature is rejected; nor is an API accepting a schema proof of enforcing it.

| Layer | Finding | Official source |
|---|---|---|
| `response_format`: text, JSON MIME, schema | Documented envelope | [Interactions: TextResponseFormat](https://ai.google.dev/api/interactions-api?authuser=5&hl=en) |
| Types/nullability; properties/required/closed objects; string/numeric enums; items and array limits | Documented components | [JSON schema support](https://ai.google.dev/gemini-api/docs/structured-output?authuser=683989221) |
| `anyOf` | Demonstrated in an Interactions example | [Content Moderation example](https://ai.google.dev/gemini-api/docs/structured-output?authuser=14&hl=en) |
| `pattern`, exact negative-lookahead regex and its dialect | Not established by retrieved specification | [Supported subset and limitations](https://ai.google.dev/gemini-api/docs/structured-output?authuser=683989221) |
| All constraints combined, including nested alternatives and fixed lengths | Not established; complexity may cause rejection | [Limitations](https://ai.google.dev/gemini-api/docs/structured-output?authuser=683989221) |

The machine-readable [inventory](../data/audit/finer_v3_schema_audit_v1_readout.json)
binds every request/payload/schema hash. Twelve unique schemas have exact JSON
Pointer constraint paths; repeat rows reference the identical primary inventory.
Container summaries carry hashes/counts, while the original frozen payload retains
the full value. Criterion-specific state, level, interval and concern branches
are indexed separately. No prompt, answer, rubric or schema is rewritten.

## What our unchanged schemas actually say

- Initial review flags have length 0; update flags have length 2. Criterion arrays
  have length 3 or 4. Branch counts range from 6 to 18, with maximum schema-node
  depth 5 under this inventory's definition. Compact UTF-8 schemas are 5,101–13,347
  bytes; these measurements are **not published provider limits**.
- Five-level criteria allow graded points 0–4, with `[level, level]`; unclear
  evidence uses a null level and two integer endpoints. Unresolved states use
  null values, never zero. Unanchorable criteria cannot receive a graded branch.
- Graded concerns are exactly `""` or `"none"`. Other states either require a real
  explanation or permit either representation. The exact expression is preserved
  at all 90 unique-primary / 123 all-payload `pattern` paths.
- Assessment fields, nullable evidence objects, root fields and review objects
  retain required fields and `additionalProperties: false`. Null and missing
  are different; allowing null does not make a field optional.

These are facts about our saved schema—not a claim that Google enforces every
combination. Exact criterion/flag identity and order, strict integer
representation, ascending uncertainty intervals, nonblank explanation content,
current-answer evidence membership/range and configured safety-error identities
still require the unchanged local validator. A shape-valid output can fail it.

## Existing evidence versus new checks

The hash-bound prior receipt records **1,044 local probes: 192 accepted, 852
rejected, all matching expectations**. Its 106 shape-accepted/local-rejected cases
illustrate the semantic boundary. This audit reads and verifies that receipt and
its artifacts; **it does not rerun those probes or old suites**. The finite shape
probe is not a general JSON Schema engine; for example it rejects integral floats
locally, which does not establish the provider's integer representation behavior.

**14 new inventory/reproducibility tests pass.** They check every path against the
original schema, repeat identity/bytes, exact counts, nullable/required fields,
state branches, tamper rejection, deterministic offline results and honest
documentation classifications. No live compatibility or clinical claim follows.

Retrieval was observed at **2026-11-07 07:02:33 UTC**. Direct opens failed because
the retrieval tool did not handle `text/markdown`; that is a technical limitation,
not an authorization denial. Official indexed documentation was labelled crawled
last month or two months ago. Forum comments and legacy `generateContent` schema
fields were not used as Interactions guarantees. See the [source record](../data/audit/finer_v3_schema_audit_v1_sources.json)
for exact URLs, sections and limitations.

## Decision and preservation

This audit narrows the future question to **acceptance and enforcement of the
unchanged complete schema**, especially regex/nested alternatives. It does not
justify weakening the contract or adding another generic diagnostic. If CC admits
the existing conditional bounded unit after its separate production/budget gates,
its first already-planned request can establish acceptance; no extra preflight is
authorized here. On rejection/uncertainty, retain the result and stop under that
unit's rules. Do not silently repair, retry or promote failed historical grades.

The $7.10 proposal remains unreserved. This increment made **0 provider calls**,
cost **$0**, and created/released **$0** reserves. The same cumulative $50 allowance
still has **$28.823258 estimated/reserved exposure and $21.176742 available**. All
$23 historical holds, including the original $5, remain; estimates are not invoices.
The baseline, failed pilots, 18 ledger files, earlier public/price evidence and
all bound code/results remain unchanged. No invoice export is required.

From the project root, the following only read saved files and print results:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.finer_v3_schema_audit_v1 summary
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.finer_v3_schema_audit_v1 verify
```

See the [preservation receipt](../data/audit/finer_v3_schema_audit_v1_verified.json)
and [test log](../data/audit/finer_v3_schema_audit_v1_tests.txt). This closes one
documentation audit; no automatic patch, pilot or calibration loop follows.
