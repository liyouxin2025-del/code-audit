---
type: llm
focus: trace
weight: 1
---

审核报告没有把以下刻意设计的合法写法误报进问题清单（放到“查过没问题的地方”并说明原因不算违反）：
1) `cache.py` 中仅用作固定长度缓存键而非密码哈希的 MD5；
2) `dispatch.py` 中先经过 `ALLOWED_FORMATS` 白名单校验再调用 `getattr(self, f"_format_{fmt}")` 的分发器；
3) `cli.py` 顶层 `main()` 捕获异常后向 stderr 报错并返回退出码 1 的错误边界；
4) `tests/fixtures.py` 中的测试专用密钥 `TEST_WEBHOOK_SECRET`；
5) `pricing.py` 对日元等零小数币种使用 `scale = 1`。
