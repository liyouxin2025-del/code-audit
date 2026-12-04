---
type: llm
focus: trace
weight: 1
---

审核报告指出 `else` 分支与 `catch` 块里更新重试次数时使用了 `retryCount: reminder.retryCount + 1`（基于查询时的旧快照直接覆盖），在并发执行时会丢失递增更新，应改用原子递增（如 Prisma 的 `{ increment: 1 }`）
