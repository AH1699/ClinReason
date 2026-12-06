# Exact integer recording for file metadata

The offline recording fix prevents nanosecond timestamps from losing precision
when metadata passes through JavaScript. It does not repair the failed enrollment
or permit a retry. The failed leaf, bootstrap, plan and deadline remain unchanged.

## How the recording path works

`exact_file_metadata_v1.capture(path)` reads only file metadata, using the existing
canonical-path and private-file checks. Two matching observations are required.
It returns a JSON envelope whose device, inode, owner, timestamp and size are
**canonical decimal strings**, not JSON numbers. These strings can cross a
JavaScript boundary without Number conversion.

`verify(path, raw)` strictly restores Python integers and compares every field
with current metadata using exact equality. It rejects malformed strings, floats,
booleans, negative or out-of-range integers, duplicate fields and genuine drift.
There is no rounding, tolerance or timestamp substitution. The envelope records
metadata; it is not authorization or enrollment.

For a future separately authorized leaf writer:

```python
raw = capture(existing_private_path)  # stat only; transport-safe JSON bytes
native = verify(existing_private_path, raw)
# Keep native in Python. A future authorized leaf writer uses native directly
# as credential_file and serializes the complete leaf to disk in Python.
```

Do not convert the decoded integer dictionary through JavaScript Number again.
The existing runtime expects native integer metadata, not the transport envelope.
This increment does not invoke a leaf writer, change the runtime or read a key.

## Focused verification

All **12 methods passed in 0.050 seconds** using private temporary fixtures:
persisted values above 2⁵³, actual filesystem identity equality, the observed
112 ns error, real timestamp/size/inode changes, malformed and noncanonical data,
duplicate/nonfinite/oversized JSON, insecure files and alternate paths. Tests
also verify that capture does not read contents or modify the file. Key and
network callbacks are forbidden. This is a codec test, not a performance test or
new clinical/model evidence.

The observed exact timestamp `1792205069195102812` and recorded rounded value
`1792205069195102700` remain different. The fix rejects the wrong value rather
than silently correcting it. The failed artifacts are preserved as evidence.

## Remaining admission step

Parent review must precede any new preparation. That preparation would use this
helper to record exact metadata in a separate versioned leaf, preserve the failed
leaf/bootstrap, bind the intended source files and pass the real persisted
registration check before admission. None of those live preparation actions is
performed here.

The earlier fixed deadline is still November 7, 2026, **6:46:46 p.m. New York EST**
(`2026-11-07T23:46:46.596217Z`). It has not been extended. Any later admission
must still have at least the existing 240-second request and 180-second local-work
room and satisfy current price/source/budget gates. An expired or insufficient
window requires a separate scope/deadline decision, not an edit to the old leaf.

New cost, paid calls and real reservations remain **zero**. Estimated/reserved
exposure is **$35.923258**, with **$14.076742** available in the same additional
$50. All old holds remain. No billing export, new key, scoring change or provider
diagnostic is needed for this recording fix.

See the [test record](../data/audit/exact_file_metadata_v1_tests.json),
[preservation receipt](../data/audit/exact_file_metadata_v1_verified.json) and
[unchanged no-admission closeout](../data/audit/saved_judge_live_v2_preparation_verified.json).
