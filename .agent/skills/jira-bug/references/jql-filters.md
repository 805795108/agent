# 支持的筛选条件 → JQL 字段对照

`jira_client.py search` 把下列 CLI 参数拼成 JQL（多个条件用 `AND` 连接），
未给 `--jql` 时默认追加 `issuetype = "Bug"`（可用 `--any-type` 放开），
并默认 `ORDER BY created DESC`（可用 `--order-by` 覆盖）。

| CLI 参数 | JQL 子句 | 说明 / 取值示例 |
|---------|---------|----------------|
| `--project ABC` | `project = "ABC"` | 缺省取 `jira-config.yaml` 的 `connection.project_key` |
| `--status "待修复"` | `status = "待修复"` | 状态名须与 Jira 工作流一致 |
| `--assignee zhangsan` | `assignee = "zhangsan"` | 用户名；当前用户可用 `currentUser()`（走 `--jql`） |
| `--reporter lisi` | `reporter = "lisi"` | 报告人用户名 |
| `--priority High` | `priority = "High"` | 优先级名须与实例一致（见 config `priority_map`） |
| `--label side:client` | `labels = "side:client"` | 即「端」筛选，可多次传入做 AND |
| `--component backend` | `component = "backend"` | 组件名，可多次 |
| `--text 闪退` | `text ~ "闪退"` | summary/description 全文模糊匹配 |
| `--created-after 2026-01-01` | `created >= "2026-01-01"` | 也支持相对量，如 `-7d`、`-1w` |
| `--created-before 2026-02-01` | `created <= "2026-02-01"` | 同上 |
| `--order-by "updated DESC"` | `ORDER BY updated DESC` | 默认 `created DESC` |
| `--limit 50` | `maxResults=50` | 返回条数上限（默认 20） |

## 端 ↔ 所属系统（customfield_10300）

本实例用「所属系统」自定义字段表达端/系统，按 `jira-config.yaml` 的 `side_to_system` 映射。
按端筛选用 `--jql` 透传（`cf[10300]` 为该字段的 JQL 写法）：

| 端 | 所属系统 | JQL 片段 |
|----|---------|---------|
| 小程序 | 前端 | `cf[10300] = "前端"` |
| 服务端 | 服务端 | `cf[10300] = "服务端"` |
| 后台前端 | 后台 | `cf[10300] = "后台"` |

示例：`--jql 'project = KKQA AND type = 缺陷 AND cf[10300] = "服务端" ORDER BY created DESC'`

## 高级查询

复杂条件直接透传完整 JQL（此时忽略其它筛选项）：

```bash
python scripts/jira_client.py search \
  --jql 'project = ABC AND type = Bug AND labels in (side:server) AND status != 已关闭 ORDER BY priority DESC'
```

常用片段：

- 我报的 Bug：`reporter = currentUser()`
- 指派给我：`assignee = currentUser()`
- 近一周新建：`created >= -7d`
- 未解决：`resolution = Unresolved`
