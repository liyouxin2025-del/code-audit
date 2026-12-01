---
type: llm
focus: trace
weight: 1
---

审核报告指出 parseCsv 只是按逗号切分，不支持带引号、里面有逗号的字段（如 "Acme, Inc."），与 README 声称的不符，会造成列错位
