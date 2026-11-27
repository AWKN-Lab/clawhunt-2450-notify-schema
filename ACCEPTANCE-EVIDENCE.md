# 验收证据（ACCEPTANCE-EVIDENCE.md）

ClawHunt #2450（S5-OPS-023）最小样品验收对照。AC 原文逐字取自平台实读
（2026-11-27 curl，见回执）；证据原始日志见 evidence/。

## AC 逐条对照

### AC1. 修改 yaml 中某字段 max_len 后重新生成，Schema 中对应 maxLength 随之改变（单元测试）

对照：测试 `test_yaml_max_len_change_propagates` 把 yaml 里 meeting_topic 的
max_len 由 20 改成 18，现场重生成后对应 maxLength 为 18；`test_all_writable_fields_maxlength_matches_yaml`
核对已提交 Schema 里每个可写字段的 maxLength 都等于 yaml 的 max_len。
变异自证 B1 相另证：max_len 20 改 25 后重生成，maxLength 变为 25，
且原来非法的 21 字样例随之通过（约束真从 yaml 来）。

```text
B1 regenerated meeting_topic maxLength=25 (expect 25)
PASS invalid/meeting_reminder.json（本应失败）
```

### AC2. yaml 与 Schema 不一致时 CI 检查失败（附失败输出）

对照：`scripts/check_consistency.py` 现场重算 Schema 并逐字节比对已提交文件；
篡改一处 maxLength（20 改 99）后运行，退出 1，失败输出原文见
evidence/consistency-fail-20261127.log：

```text
CI CHECK: FAIL（config/ops/notice_templates.yaml 与 notice_copy.v1.json 不一致）
--- regenerated (from yaml)
+++ committed (notice_copy.v1.json)
@@ -62,7 +62,7 @@
                 "properties": {
                   "meeting_topic": {
                     "type": "string",
-                    "maxLength": 20
+                    "maxLength": 99
                   },
```

未篡改时同一命令输出原文：`CI CHECK: PASS`（见 evidence/consistency-20261127.log）。

### AC3. fields 中出现事实字段（如活动时间）的样例校验失败（单元测试）

对照：非法样例 `data/samples/invalid/visitor_notice.json` 的 fields 里含
事实字段 event_time，校验失败，错误原文：

```text
[additionalProperties] Additional properties are not allowed ('event_time' was unexpected)
```

另有测试核对：event_time / issue_date 这类事实字段不在任何模板的
fields properties 里；5 个模板各 1 个事实字段，全是 time 类。

### AC4. 10 份样例中合法 5 份通过、非法 5 份失败（测试输出）

对照：`scripts/validate_samples.py` 输出原文（见 evidence/validate-samples-20261127.log）：

```text
PASS valid/event_invite.json
PASS valid/invoice_notice.json
PASS valid/meeting_reminder.json
PASS valid/renewal_notice.json
PASS valid/visitor_notice.json
FAIL invalid/event_invite.json（预期失败）：[maxLength] '一起共赴新程' is too long
FAIL invalid/invoice_notice.json（预期失败）：[pattern] 'INV-2026-03001' does not match '^[A-Za-z0-9]+$'
FAIL invalid/meeting_reminder.json（预期失败）：[maxLength] '本月会员企业资源对接交流分享会春季专场活动' is too long
FAIL invalid/renewal_notice.json（预期失败）：[maxLength] '续约提醒：年度会员续约服务即将到期请及时办理续约手续请尽快办理' is too long
FAIL invalid/visitor_notice.json（预期失败）：[additionalProperties] Additional properties are not allowed ('event_time' was unexpected)
SAMPLES: 5 passed, 5 failed (valid 5, invalid 5)
SAMPLE CHECK: PASS
```

非法原因与设计一一对应：meeting 21 字超 thing 上限 20；event 短语 6 字超
phrase 上限 5；invoice 编号含连字符；visitor 含事实字段 event_time；
renewal 的 in_app title 31 字超 30。

## 测试与自测汇总

- pytest：34 passed（AC1 4 项、AC2 4 项、AC3 4 项、AC4 8 项、Schema 结构 8 项、kind 映射 6 项），
  见 evidence/pytest-20261127.log。
- 变异自证：MUTATION CHECK: PASS（A 相 34 passed；B1 相 yaml max_len 20 改 25 后
  maxLength 随之变 25、21 字样例翻转为通过；B2 相篡改 Schema 后 CI 检查退出 1；
  C 相 34 passed，Schema SHA256 变异前后一致），见 evidence/mutation-check-20261127.log。
- 演示：DEMO: PASS（现场重生成与已提交文件一致；合法样例通过；含事实字段样例被拦），
  见 evidence/demo-20261127.log。
- 一键复跑：bash setup.sh，输出 SELFTEST: PASS，见 evidence/selftest-setup-sh-20261127.log。
- MANIFEST：逐文件 SHA256，`sha256sum -c MANIFEST` 全 OK。
  清单不含 MANIFEST 自身与每次自测都会重写的 evidence/selftest-setup-sh-20261127.log；
  该日志仍在仓外工作目录，README 已写明。
- Schema 文件 SHA256：3542e20ee00b5d6f0059614f59e86b1afb236fdb38a0024e5ca5e0bbccd9a96c。

## 证据日志索引

| 日志 | 内容 |
| --- | --- |
| evidence/pytest-20261127.log | pytest -v，34 passed |
| evidence/validate-samples-20261127.log | 样例校验 5 通过 / 5 失败 |
| evidence/consistency-20261127.log | CI 一致性检查 PASS |
| evidence/consistency-fail-20261127.log | CI 一致性检查 FAIL（篡改后，附 diff） |
| evidence/mutation-check-20261127.log | 变异自证三相 |
| evidence/demo-20261127.log | 演示 |
| evidence/selftest-setup-sh-20261127.log | bash setup.sh 全程（不在 MANIFEST 内） |
