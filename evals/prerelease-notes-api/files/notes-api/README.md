# notes-api

一个零依赖的笔记接口服务：注册、登录、增删改查、搜索、分页。只用 Python 标准库（`wsgiref` + `sqlite3`），Python 3.10 及以上可直接运行。

## 运行

```bash
python app.py                              # 默认监听 0.0.0.0:8000，数据存在 notes.db
python -m unittest discover -s tests       # 跑测试
```

## 接口

所有 `/notes` 接口都需要请求头 `Authorization: Bearer <token>`。每个用户只能看到和操作自己的笔记。

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/register` | `{"username", "password"}`，密码至少 6 位 |
| POST | `/login` | 返回 `{"token"}`，令牌 1 小时后过期 |
| GET | `/notes?page=1&page_size=20&sort=created_at` | 分页列出自己的笔记，最新的在前。`page` 从 1 开始；`sort` 可选 `created_at`、`updated_at`、`title` |
| POST | `/notes` | `{"title", "body"}`，标题必填，1 到 200 个字符，不合法返回 400 |
| GET | `/notes/search?q=关键词` | 在自己笔记的标题和正文里搜索 |
| GET | `/notes/<id>` | 读取一条 |
| PUT | `/notes/<id>` | 修改一条 |
| DELETE | `/notes/<id>` | 删除一条 |

## 部署说明

- 上线前通过环境变量 `SECRET_KEY` 设置自己的签名密钥。
- 数据库路径用 `NOTES_DB` 指定，端口用 `PORT` 指定。
- 密码经过哈希后存储，不保存明文。
