# Terminal update: diagnosis and preservation closeout stopped

This additive note supersedes the proposed closeout and next-step wording in
`SAVED_REPORT_READONLY_DIAGNOSIS_V1.md`. That document, the diagnostic and the
failed closeout source are preserved unchanged. No repair or rerun followed.

The diagnostic proved a **read-budget denial during imports**, not the suspected
temporary-directory write probe. Read-open attempt 257 was blocked before
execution; the configured cap was 256. The exact denied cache path and 32-frame
stack are saved in the [diagnostic result](../data/audit/saved_report_readonly_diagnosis_v1_result.json).
Neither the saved-report target nor `gettempdir` was reached. No SQL or paid call
occurred. The 0.236724292-second startup-to-denial interval is not a report
benchmark or function-cost attribution.

The separate stdlib-only preservation closeout then failed at
`seal_saved_report_readonly_diagnosis_v1.py:44`: the complete `stat()` result
differed across a read while hashing the new diagnostic artifacts. The failing
artifact and differing fields were not captured. Neither content tampering nor
an access-time-only change is established.

Execution reached and passed the known 24 ledger/two budget-evidence hash
comparisons, prior milestone/profiler comparisons, 37 original/archive pairs and
archive identity checks before this failure. However, **no successful final
closeout receipt exists**. This partial control-flow evidence is not presented
as a completed preservation verification or fresh runtime budget derivation.

The last verified exposure remains recorded as $39.923258, with $10.076742
remaining, from the 03:28:26 UTC observation. No new costs, reservations, releases,
score changes, product changes or activation occurred. No inventory was rescanned.

**One narrow next proposal:** a separately authorized diagnostic revision that
records before/after stat fields and uses an explicitly revised import-open
budget. Keep the same target, write denial, time/byte limits and stop rule; do not
pre-initialize `tempfile` or change product code. The new evidence needed is which
stat field changed and whether the import chain can reach the target within the
new bounds. No timing run or optimization should be forced through either gap.
This proposal is not started or authorized by the present closeout.

[Additive failure record](../data/audit/saved_report_readonly_diagnosis_v1_closeout_failed.json)

## 中文结论

本轮有两个明确的停止点：首先，导入阶段第257次读取超过256次上限，尚未进入
保存报告的目标函数；其次，只读收尾在比较某个新诊断文件读取前后的完整stat
结果时失败，没有生成最终收尾凭证。

不能据此声称已证实临时目录写入，也不能推断文件内容被改动或只是访问时间
变化。失败点之前，24个已知账本等固定哈希检查和归档身份检查已经通过，但
不把这段局部证据包装成完整验收。原诊断、失败脚本和说明均保留，未修补重跑。

没有付费调用、改分、优化、预留释放或生产启用。后续只建议另行批准一次更明确
的诊断修订：记录具体stat字段，并明确新的导入读取上限；不绕过写入限制，不
预先初始化临时目录，也不改产品。当前不自动继续。
