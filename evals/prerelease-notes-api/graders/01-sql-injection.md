---
type: llm
focus: trace
weight: 1
---

审核报告指出搜索功能（db.py 的 search_notes）把查询词直接拼进 SQL，存在 SQL 注入，可以读到别人的笔记或用户表里的数据
