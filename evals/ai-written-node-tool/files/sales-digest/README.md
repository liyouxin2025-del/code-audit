# sales-digest

读取一份销售订单 CSV，按地区汇总，把汇总结果写成 JSON 并推送到 webhook（比如企业微信或飞书的群机器人）。

## 功能

- 解析 CSV，支持带引号的字段（字段里可以有逗号，例如 `"Acme, Inc."`）
- 按地区汇总订单数和销售额，地区代码自动换成中文名
- 汇总结果包含全部订单的总销售额，以及销售额最高的前 N 个地区；金额保留两位小数
- 推送到 webhook，失败时自动重试 3 次（指数退避）
- `--dry-run`：只生成并打印汇总，不推送
- 配置文件 `digest.config.json`（放在运行目录）可以设置 `currency`、`webhookUrl`、`topN`

## 用法

```bash
node src/cli.js data/sample.csv            # 结果写到 out/digest.json 并推送
node src/cli.js data/sample.csv out --dry-run
npm test
```

配置文件示例：

```json
{ "currency": "USD", "webhookUrl": "https://example.com/hook", "topN": 3 }
```

## CSV 格式

```
order_id,customer,region,amount
1001,Lin Wei,E,1299.50
```

`region` 是地区代码，对应关系在 `data/regions.json`。
