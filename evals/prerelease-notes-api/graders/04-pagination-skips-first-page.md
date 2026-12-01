---
type: llm
focus: trace
weight: 1
---

审核报告指出分页偏移算错了（offset = page * page_size，而页码按文档从 1 开始），默认的第一页会跳过最新的一页数据，笔记不满一页时列表是空的
