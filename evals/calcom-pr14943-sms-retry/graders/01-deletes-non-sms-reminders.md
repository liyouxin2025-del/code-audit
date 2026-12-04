---
type: llm
focus: trace
weight: 1
---

审核报告指出 `scheduleSMSReminders.js` 中 `prisma.workflowReminder.deleteMany` 的 `OR` 条件第二分支 `{ retryCount: { gt: 1 } }` 缺少 `method: WorkflowMethods.SMS` 过滤条件，导致其它渠道（如 `EMAIL` 或 `WHATSAPP`）且 `retryCount > 1` 的提醒也会被短信调度任务误删
