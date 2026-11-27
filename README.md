# clawhunt-2450-notify-schema

ClawHunt #2450（S5-OPS-023）最小样品：会员空间平台 · 通知文案输出 Schema——
按订阅消息模板自动生成字段约束。

生成脚本 `tools/build_notice_schema.py` 读取
`config/ops/notice_templates.yaml`，为每个订阅消息模板生成字段约束，
合成 `schemas/ops/notice_copy.v1.json`。

## 字段口径

| kind | 含义 | 约束 |
| --- | --- | --- |
| thing | 文案类字段 | maxLength = yaml 的 max_len（默认 20 字） |
| phrase | 短语类字段 | maxLength = yaml 的 max_len（默认 5 个汉字） |
| character_string | 字母数字串 | maxLength（默认 32 位）+ 只允许 `[A-Za-z0-9]` |
| time | ISO 8601 时间 | pattern `^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(Z\|[+-]\d{2}:\d{2})$` |

- notice_type 取值 5 种：meeting_reminder、event_invite、invoice_notice、visitor_notice、renewal_notice。
- subscribe_message 含 template_key 与 fields；每个模板用 if/then 绑定自己的字段子 Schema，
  只允许模型撰写的提示类字段。顶层再用 if/then 把 template_key 绑定到对应的 notice_type。
- in_app：title ≤30 字、body ≤200 字、action_text ≤6 字；title 与 body 必填。
- 顶层可选 lint_issues（字符串数组）；全程 additionalProperties=false。
- 事实字段（如活动时间 event_time、开票日期 issue_date）只由系统填入，不进生成的 Schema；
  样例的 fields 里一旦出现事实字段，校验即失败。

## 运行与测试

```bash
bash setup.sh          # 一键自测：pytest + 样例校验 + CI 一致性 + 变异自证 + 演示 + MANIFEST
python3 tools/build_notice_schema.py                       # 重新生成 Schema
python3 scripts/check_consistency.py                       # CI 一致性检查（yaml 与 Schema 一致）
python3 scripts/validate_samples.py                        # 10 份样例：合法 5 通过、非法 5 失败
python3 scripts/demo.py                                    # 演示
python3 scripts/mutation_check.py                          # 变异自证（三相）
```

依赖：Python ≥3.11，pytest、PyYAML、jsonschema（见 requirements.txt，
setup.sh 会在本地 venv 里安装）。

## 样例

`data/samples/` 每种通知类型各 1 份合法与 1 份非法虚构样例，共 10 份：

| 样例 | 预期 | 失败原因 |
| --- | --- | --- |
| valid/*（5 份） | 通过 | — |
| invalid/meeting_reminder | 失败 | meeting_topic 21 字，超 thing 上限 20 |
| invalid/event_invite | 失败 | event_slogan 6 字，超 phrase 上限 5 |
| invalid/invoice_notice | 失败 | invoice_no 含连字符，违背 character_string 字母数字规则 |
| invalid/visitor_notice | 失败 | fields 含事实字段 event_time |
| invalid/renewal_notice | 失败 | in_app title 31 字，超 30 |

## 业务红线

- 校验通过的内容只进复核队列，不得直接对外发送；AI 不计算金额。
- 样例与标准答案全部虚构，不出现真实个人信息或企业信息，不出现客户名称。
- 依赖 S5-GW（模型网关与 AI 复核队列）处先用接口桩或 mock，本样品不连真实网关。

## 文件清单

见 MANIFEST（逐文件 SHA256；自测输出日志 evidence/selftest-setup-sh-20261127.log
不在清单内，见下）。证据原始日志见 evidence/，逐条对照见 ACCEPTANCE-EVIDENCE.md。
