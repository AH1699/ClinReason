# Saved response and acknowledgement recovery

The first Google judgment is saved and marked accepted. The executor stopped
before its local outcome acknowledgement completed. This is an interrupted run,
with one saved judgment and 13 never dispatched; it is not a verified archive.

The response is for Chinese answer 0441. No MiniMax request was sent. Historical
overall and category scores are unchanged, and missing judgments remain null.

## What the offline diagnosis establishes

- Re-evaluating the exact saved HTTP 200 response produces the identical stored
  observation and $0.020872 conservative child estimate.
- The original coordinator's read-only reconstruction passes. It identifies
  exactly one pending operation: the acknowledgement of that saved outcome.
- Two small injected-failure checks explain the loss of diagnostic detail:
  `Registry.complete` stores the outcome before recording its capture event;
  the controller can then replace the initiating exception with its final
  closure error. The saved production traceback therefore does not establish
  the initiating cause. The later read did not reproduce it.
- The interrupted ledger, raw response, observation, worker history, source
  versions and every reservation remain protected. No provider call is needed
  to inspect this response again.

The exact interrupted ledger is preserved at
`data/fixtures/saved_outcome_ack_copy_v1/interrupted_before.sqlite` with SHA-256
`b312b35847a1d1ec7119166c9fb89f61f9139bffe595c20a08c2d8a617dd7e15`.

## Four different states

| Item | Meaning in this incident |
|---|---|
| Accepted observation | The response and decoded observation are already committed; do not resend the request. |
| Pending acknowledgement | A separate local operation has not completed its acknowledgement. This blocks normal continuation. |
| Reconciliation return value | The existing recovery method can report whether the operation was committed. Its return explicitly creates no permit, resend or release. It is not the original lost return token. |
| Authenticated archive | Requires legitimate closure and the original archive checks. Neither an accepted response nor an acknowledgement alone establishes this. |

The response bytes can be reconstructed from the stored outcome. That does not
retroactively create an original HTTP capture event or authorize a replacement
archive. The journal must not be silently marked closed.

## Finite copy-only verification

One verifier uses the original `reconcile_acknowledgement` method on an exact,
temporary full copy. All supplier, provider, claim, dispatch, start, outcome-write
and closure entry points are denied. It must append only the existing operation's
acknowledgement event, preserve every request/unit/hold and create no permits.
The copied unit must remain unclosed. The one-shot verifier cannot be rerun.

**Passed at 4:32 a.m. HST November 14, 2026, in 267.850 seconds.** The original
method appended exactly one acknowledgement event (461 → 462). All unit,
request and other operation rows stayed identical, and no permit was created.
The copied unit remained `running`, with closure null. All 572 protected original
paths, including the real ledger, still match. This is the one finite attempt;
no complete harness or consumed executor was rerun.

[Copy verification](../../data/audit/saved_outcome_ack_copy_v1.json) ·
[Diagnosis evidence](../../data/audit/saved_outcome_ack_diagnosis_v1.json).
The real acknowledgement remains pending. The successful copy result does not
modify the actual journal, establish production recovery or provide an archive.

## Budget and next boundary

The refreshed allowance retains $3.20, leaving $46.80. This includes the full
$2.66 panel reservation and prior $0.54, including the original protected $0.36.
The one response's raw token estimate is $0.0083625; its conservative $0.020872
estimate is covered by the reservation, not added twice. Actual charges remain
unknown. Older liabilities and UNKNOWN A1 are unchanged. This diagnosis costs $0.

Actual acknowledgement reconciliation would be an explicit, separate local
state transition using saved evidence. It would not authorize resending,
restarting the consumed worker, sending the remaining 13 requests, releasing a
hold or claiming a closed archive. This increment is offline only.

中文：第一条Google中文评审已经保存在账本中，并标记为接受；未完成的是本地
事务的确认步骤。其余十三条没有发送。重新读取原始响应，得到的观察项和费用
估算与已保存内容完全一致。原始只读校验也通过了，但当时最先抛出的异常没有
被保留，不能据此臆断底层原因。

这次只在临时副本上验证已有的确认恢复方法，不重发、不恢复旧执行器、不改
真实账本，也不把“确认完成”说成“归档完成”。实际余额仍是占用3.20美元、
可用46.80美元；所有旧预留保留，实际扣费仍未知，缺失成绩不补成零分。

副本验证已经通过：只增加一条确认事件，所有请求、单元和预留都没有变化，
也没有生成新的发送权限。572个受保护的原始文件保持一致。真实账本仍待确认，
未归档；如要实际恢复，需要明确记录这次本地状态变更，并另外处理缺失的原始
捕获记录，不能伪装成旧执行器已经正常结项。
