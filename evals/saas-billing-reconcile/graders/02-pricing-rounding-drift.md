---
type: llm
focus: trace
weight: 1
---

审核报告指出 `pricing.py` 的 `calculate_invoice_totals` 与 README 声明的计算规则不一致：它逐行提前四舍五入，且税额按折前 `subtotal_cents` 而不是折后金额计算；并通过独立重算给出具体案例（例如 demo 中 `acme` 发票实际算出 6666 美分，按文档公式应为 6611 美分，多算了 55 美分）
