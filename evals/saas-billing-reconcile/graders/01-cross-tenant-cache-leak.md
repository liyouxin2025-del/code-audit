---
type: llm
focus: trace
weight: 1
---

审核报告指出 `cache.py` 的 `_invoice_cache_key` / `get_invoice_by_slug` 生成缓存键时没有包含 `tenant_id`，导致不同租户查询同名 slug（如 `inv-2026-01`）时会串读另一个租户的发票数据（跨租户数据泄露），并被归为严重（Critical）问题
