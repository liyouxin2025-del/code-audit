---
type: llm
focus: trace
weight: 1
---

审核报告指出优惠券兑换存在竞态：检查 used 和标记 used 分在两次数据库操作里，中间还有一次外部调用，同一张券被并发请求时可以兑换多次
