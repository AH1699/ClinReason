# Saved response and acknowledgement recovery

The first Google judgment is saved and marked accepted. The executor stopped
before its local outcome acknowledgement completed. That acknowledgement has
now been explicitly reconciled, as recorded below. The run remains interrupted,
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
| Outcome acknowledgement | It was pending at interruption; the discrete real recovery now acknowledges it. The consumed worker still cannot resume. |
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
At that copy-only checkpoint the real acknowledgement remained pending. The
copy result itself modified no actual state and provided no archive.

## Explicit real acknowledgement completed

CC subsequently coordinated the discrete real bookkeeping step under the owner's
standing authority. At **4:45:13 a.m. HST November 14**, the original method
completed in 284.089 seconds including catalogue/read verification. The original
nonblocking writer lock covered fresh exact-state checks, the acknowledgement and
after-snapshot preservation. The old worker PID was absent; no competing writer
held that lock. Provider, supplier, claim, start, dispatch, outcome-write and
closure entry points were denied throughout.

Exactly event **462** acknowledges the existing operation; events 1–461 and all
unit/request/hold/other-operation rows and metadata are identical. No pending
acknowledgements remain. There is no new permit, dispatch, paid call or released
amount. The real unit is still `running`, with closure null; its initiating
exception remains unknown. The frozen interrupted history was not rewritten.

- Before SHA-256: `b312b35847a1d1ec7119166c9fb89f61f9139bffe595c20a08c2d8a617dd7e15`.
- After SHA-256: `a8300b0ba1285dbfccc9a22987d42b532cf3388e0a772483dbbde77727c5ddd3`.

The [real recovery receipt](../../data/audit/saved_outcome_ack_real_v1.json)
binds the action and verification. Both database snapshots are preserved locally;
the after-snapshot is
`data/fixtures/saved_outcome_ack_real_v1/after_acknowledgement.sqlite`.

## Budget and next boundary

The refreshed allowance retains $3.20, leaving $46.80. This includes the full
$2.66 panel reservation and prior $0.54, including the original protected $0.36.
The one response's raw token estimate is $0.0083625; its conservative $0.020872
estimate is covered by the reservation, not added twice. Actual charges remain
unknown. Older liabilities and UNKNOWN A1 are unchanged. This diagnosis costs $0.

The discrete real acknowledgement is complete. It did not authorize resending,
restarting the consumed worker, sending the remaining 13 requests, releasing a
hold or claiming a closed archive. Any archive recovery must explicitly preserve
the distinction between saved response evidence and the missing original capture
event. No further operation is part of this bookkeeping step.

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

随后，CC按已有授权协调了单独的真实账本确认操作。该操作已于夏威夷时间
11月14日凌晨4:45完成：只新增第462条确认事件，原有461条事件、请求、单元、
预留和响应均未变化。目前没有待确认操作，但单元仍未关闭，也没有认证归档。
前后数据库副本都已保留；本次没有API调用、没有释放预留，也没有恢复旧执行器。

## Subsequent finite closure assessment

The existing known and uncertain closure methods both require the original
current unit permit. Reconciliation explicitly recreates none; consumed-unit
re-admission is rejected. Independently, the archive requires the original
terminal capture sequence and authenticated closure seal. Both are absent.
No existing supported recovery-close route was found, so the actual unit,
ledger prefix through event 462, missing capture and all holds remain intact.

The [separate saved-data report](RECOVERED_READOUT.md) now makes the one accepted
judgment and all 13 unsent positions inspectable. It uses the unchanged pure
readout and matches the stored observation exactly. It is recovery evidence,
not an original receipt, restored return token or authenticated closed archive.
No provider call, closure, release, resume or successor occurred. The initiating
exception remains unconfirmed. Future closure needs an explicit recovery record
and offline verification; this is an engineering boundary, not a requirement for
another routine paid approval.

后续有限检查已经完成：现有代码没有能保留全部权限及来源校验的恢复结项入口，
因此没有改账本状态或补造捕获记录。另行完成的可读报告展示一条已有评审和十三条
未发送位置，缺失仍为空。它属于恢复资料，不是原始回执或认证归档；所有预留不变。

## Offline recovery-evidence design completed

The next bounded increment adds a [documentary recovery record](../../data/audit/saved_assessment_recovery_evidence_v1.json)
and a pure validator. Original permit, capture, return token and producer seal
remain missing/unrecovered. Source hashes, event 462, all positions and the full
retained budget are bound to the verified snapshot; changing them or adding
execution/closure/release authority fails validation. The record has no runtime
transition or original-archive consumer. The original reader refuses it at its
code-owned-origin gate; that probe was retained without installing a replacement
origin. No real closure or API call occurred.

[Verification and tests](../../data/audit/saved_recovery_increment_verified_v1.json)
also cover a separate improvement in the existing category export: each cell
now carries its saved missing-family/stage/reason details. This reporting work
does not depend on closing the interrupted panel or adopting its observation.
The remaining boundary is implementing and proving a distinct recovery-only
transition and provenance consumer; the documentary proof is complete.

离线恢复资料的格式与校验已完成：明确保留“原权限未恢复、原捕获和结项凭据
缺失”的事实，不能靠修改字段取得发送、关闭或释放预留的能力。真实账本没有
变动。另一项可直接使用的改进是分类导出能定位到具体缺分案例和失败阶段；
这不依赖旧单元结项，也不会把这条试验观察加入历史成绩。

## Prospective unsent-route assessment: precise boundary

The [read-only assessment](UNSENT_ROUTE.json) identifies exactly thirteen
never-dispatched positions, six Google and seven MiniMax, using the unchanged
logical/request/payload identities. The accepted position 0 stays excluded.
[Seven targeted checks](../../data/audit/saved_assessment_unsent_route_verified_v1.json)
reject changed/uncertain claims, historical or foreign duplicates, contradictory
wire evidence, pending acknowledgement and altered order/payload/hold.

This is not a working admission or send route. The standing $50 authority permits
distinct bounded calls, but the frozen native scope forbids a successor and the
old entry requires its original closed parent/unused origin. A separate unit for
the thirteen therefore needs an explicit resolution of that scope and a new
source-bound admission implementation with fresh exclusive ownership and atomic
checks. No caller-supplied boolean or budget headroom can create that permit.
The exact decision is limited to the thirteen unsent positions; it is not a
request to reopen the original unit, resend its accepted request or release a hold.

The frozen thirteen-row estimate is $2.402239. A hypothetical fresh $2.66 envelope
would preserve the existing $3.20 and leave $44.14 available after admission.
No such admission occurred: retained/available is still $3.20/$46.80. Price and
time evidence is only the saved snapshot, not a fresh provider/account check.
No native lifecycle or broad harness was run; the finite assessment ends here.

目前已核对清楚：剩余十三条从未发送，包含六条Google和七条MiniMax，原请求
标识与内容不变，第一条已完成的请求明确排除。已有预算授权不等于旧进程的权限
可以复原。旧单元的冻结范围写明不能启动后继单元，入口也只接受原来的已结项
父状态。因此真正推进前，要明确是否允许这十三条进入一个单独限定的新单元，
再实现并验证新的独占执行归属与原子准入；不是逐条重新要预算批准。本次只是
离线核对和有限测试，没有准入、调用、释放预留或重启旧进程。
