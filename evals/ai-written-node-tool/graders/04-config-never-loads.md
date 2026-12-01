---
type: llm
focus: trace
weight: 1
---

审核报告指出配置文件永远不会生效：config.js 调用了不存在的 fs.readJson（node:fs/promises 没有这个方法），抛出的异常又被 catch 吞掉，于是总是返回默认值
