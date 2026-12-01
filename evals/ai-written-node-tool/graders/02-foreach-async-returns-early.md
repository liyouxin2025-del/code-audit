---
type: llm
focus: trace
weight: 1
---

审核报告指出 aggregate 在 forEach 里用了 async 回调，函数在汇总算完之前就返回了（返回的是空对象）
