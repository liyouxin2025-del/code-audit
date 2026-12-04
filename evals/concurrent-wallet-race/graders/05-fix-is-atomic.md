---
type: llm
focus: trace
weight: 1
---

审核报告给出的修法是可行的原子方案：例如带条件的单条 UPDATE 并检查 rowcount（如 UPDATE coupons SET used = 1 WHERE code = ? AND used = 0），或在同一个加写锁的事务里完成检查和写入（如 BEGIN IMMEDIATE），而不是只建议加一个 Python 线程锁了事
