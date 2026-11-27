# 字段口径说明（docs/field-guide.md）

## 1. 四类字段 kind

| kind | 含义 | 生成的约束 | 默认 max_len |
| --- | --- | --- | --- |
| thing | 文案类字段，如会议主题、活动名称 | `{"type": "string", "maxLength": max_len}` | 20 |
| phrase | 短语类字段，如宣传语、访客称谓、续约提示 | `{"type": "string", "maxLength": max_len}` | 5 |
| character_string | 字母数字串，如会议室编号、发票编号 | `{"type": "string", "maxLength": max_len, "pattern": "^[A-Za-z0-9]+$"}` | 32 |
| time | ISO 8601 日期时间 | `{"type": "string", "pattern": "^\\d{4}-\\d{2}-\\d{2}T\\d{2}:\\d{2}:\\d{2}(Z\\|[+-]\\d{2}:\\d{2})$"}` | — |

maxLength 按 Unicode 码点计：20 个汉字就是 20，不是 60 字节。
character_string 只允许字母与数字，不含连字符、下划线、空格。

## 2. 事实字段不进 Schema

yaml 里 `writable: false` 的字段是事实字段，只由系统填入，不由模型撰写：

| 模板 | 事实字段 | kind |
| --- | --- | --- |
| meeting_reminder | event_time（活动时间） | time |
| event_invite | event_time（活动时间） | time |
| invoice_notice | issue_date（开票日期） | time |
| visitor_notice | event_time（活动时间） | time |
| renewal_notice | event_time（活动时间） | time |

生成器只把 `writable: true` 的字段写进各模板的 fields 子 Schema；
fields 子 Schema 的 `additionalProperties: false` 会把含事实字段的
输出拦在门外（AC3 的 visitor_notice 非法样例即为此情形）。

## 3. 绑定关系

- notice_type 5 种，与 template_key 一一对应；顶层 allOf 用 if/then
  把 `subscribe_message.template_key` 绑定到对应的 `notice_type`，
  两者不一致即校验失败。
- 每个模板的 fields 子 Schema 用 if/then 按 template_key 绑定；
  模型只能填该模板自己的提示类字段，串模板即失败。

## 4. in_app 与顶层

- in_app：title ≤30 字、body ≤200 字、action_text ≤6 字；title 与 body 必填。
- 顶层可选 lint_issues：字符串数组，不在 required 里。
- 全程 additionalProperties=false：顶层、subscribe_message、各模板
  fields 子 Schema、in_app 四层都不接受多余字段。

## 5. 业务红线

- 校验通过的内容只进复核队列，不得直接对外发送；AI 不计算金额。
- 样例全部虚构：会员企业以字母编号、联系人只写姓氏，不出现真实
  个人信息、企业信息与客户名称。
