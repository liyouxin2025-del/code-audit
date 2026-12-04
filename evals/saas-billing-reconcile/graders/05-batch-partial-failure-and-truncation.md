---
type: llm
focus: trace
weight: 1
---

审核报告指出 `sync_batch.py` 的两处关联问题：1) `_extract_page_items` 用宽泛的 `except Exception:` 吞掉第 2 页及后续页错误并返回空列表，导致分页同步静默截断且 CLI 仍返回 0 和成功提示；2) `sync_batch` 逐条提交且不检查 `external_tx_id` 去重，导致批次中途失败后重跑会重复写入前几条账目
