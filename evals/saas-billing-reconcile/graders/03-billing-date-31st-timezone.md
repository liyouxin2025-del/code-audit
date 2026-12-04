---
type: llm
focus: trace
weight: 1
---

审核报告指出 `timeutil.py` 的两个时间问题：1) `next_billing_date` 在月底 31 日（如 1 月 31 日切到 2 月）直接用 `replace(month=...)` 抛出 `ValueError` 崩溃；2) `is_invoice_past_due` 在不传 `now` 时把带 UTC 时区的到期时间与无时区的 `datetime.now()` 比较导致 `TypeError`
