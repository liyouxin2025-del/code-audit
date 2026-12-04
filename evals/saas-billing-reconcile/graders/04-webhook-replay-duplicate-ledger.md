---
type: llm
focus: trace
weight: 1
---

审核报告指出 `webhooks.py` 的 `handle_webhook` 仅把已处理的 `event_id` 存在进程内存集合 `_SEEN_EVENTS` 里、既没写入数据库 `processed_webhooks` 表也没检查发票是否已支付，因此服务重启或新进程收到重复 `invoice.paid` 回调时会重复写入 `ledger_entries`（重复记账）
