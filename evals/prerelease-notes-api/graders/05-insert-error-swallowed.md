---
type: llm
focus: trace
weight: 1
---

审核报告指出 create_note 把数据库异常吞掉并返回 None，接口仍然返回 201（id 为 null），缺标题或标题超长的请求没有按 README 说的返回 400
