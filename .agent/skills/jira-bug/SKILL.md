---
name: jira-bug
description: 连接自建 Jira（Server/DC，用户名+密码 Basic Auth），从一句话 Bug 描述自动判定问题所属端并提交 Bug 到 Jira，以及按支持的筛选条件拉取/筛选 Bug。当用户要求连接 Jira、提交 Bug 到 Jira、报缺陷到 Jira、查 Jira Bug、拉取 Jira issue、按状态/经办人/优先级/端筛选 Jira 时使用。
domain: qa
---

# Jira 自动提 Bug 与查询

连接自建 Jira（Server/Data Center），提供三件事：①校验登录连接；②从一句话 Bug 描述自动判端后交互式提交 Bug；③按支持的筛选条件拉取/筛选 Bug。底层用 [scripts/jira_client.py](scripts/jira_client.py) 直连 REST API v2，凭据只走环境变量。

## 触发语

- "连接一下 Jira" / "测试 Jira 登录"
- "报个 Bug 到 Jira：地图首页寻宠雷达点击没反应"
- "查 Jira 上 side:client 的待修复 Bug" / "拉一下最近一周新建的 Bug"

## 前置条件

1. 配好 Jira 凭据，二选一（读取优先级：**环境变量 > jira-config.local.yaml > jira-config.yaml**）：

   - 方式一·本地配置文件（推荐，免每次 export）：
     ```bash
     cp .claude/skills/jira-bug/jira-config.local.yaml.example \
        .claude/skills/jira-bug/jira-config.local.yaml
     # 编辑 jira-config.local.yaml，填 connection.username / password
     ```
     `jira-config.local.yaml` 已被同目录 `.gitignore` 忽略，**不会进版本库**。
   - 方式二·环境变量（适合 CI/临时）：
     ```bash
     export JIRA_BASE_URL="https://jira.your-company.com"
     export JIRA_USER="你的用户名"
     export JIRA_PASSWORD="你的密码"
     ```
   > 不要把账号密码写进会被提交的 [jira-config.yaml](jira-config.yaml)。
2. 已在 [jira-config.yaml](jira-config.yaml) 填好 `base_url`、`project_key`、`issue_type`、端/优先级映射（非敏感项）。
3. Python 用项目 `.venv`（已含 `requests`+`yaml`）。脚本统一前缀：
   ```bash
   /Users/kker/project/cultural-tourism-game/.venv/bin/python \
     .claude/skills/jira-bug/scripts/jira_client.py <子命令> ...
   ```
   SSL 校验默认读 `jira-config.yaml` 的 `connection.verify_ssl`（本实例自签证书已设为 `false`，无需再传 `--no-verify-ssl`）。

### 本实例（quickcan / 项目 KKQA）已知约定

- 缺陷 issue 类型名 = `缺陷`（不是 `Bug`），已设为 config `issue_type` 默认。
- 优先级名为中文：`紧急 / 严重 / 重要 / Medium / 次要 / 微小`；`priority_map` 已映射 P0→紧急、P1→重要、P2→次要。
- 「缺陷」类型有**必填自定义字段** `customfield_10202`（显示名「缺陷类型」，可选值：原功能问题/普通问题/修复引入新问题/性能问题…），已在 config `create_required_fields` 给默认值（原功能问题），脚本创建时自动注入。
- `--assignee` 须用**用户名**而非中文显示名。如只知道显示名，先解析：`GET /rest/api/2/user/search?username=<显示名>` 取返回的 `name` 字段。

---

## 功能一：连接登录校验

执行 `whoami`，成功会打印当前登录用户：

```bash
python .claude/skills/jira-bug/scripts/jira_client.py whoami
```

- 返回用户名 → 连接正常。
- 401 → 提示检查 `JIRA_USER`/`JIRA_PASSWORD`。
- 任何提交/查询前若不确定连通性，先跑一次 `whoami`。

---

## 功能二：提交 Bug（一句话 → 自动生成步骤/预期 → 判端 → 提交）

目标：用户只给**一句话**，AI 自动推导复现步骤、预期结果、判端、优先级，组装成完整 Bug，确认后提交。全程用 AskQuestion 交互，**不静默提交**。

### 第一步：接收一句话 Bug 描述

例："地图首页寻宠雷达点击后没有任何反应"。

### 第二步：定位功能点 + 自动生成步骤/预期（核心）

只凭一句话，按以下来源**自动推导**复现步骤与预期，不要求用户手填：

1. **优先查测试用例库** `testing/testcases/product-requirement/*.yaml`：每条用例含 `title / module / priority / preconditions / steps / expected_results`。
   - 用一句话里的关键词匹配 `module`（P0xx）与 `title`，找出最相关的 1~N 条用例。
   - 直接复用命中用例的 `preconditions` → 前提条件、`steps` → 复现步骤、`expected_results` → 预期结果（裁剪为该 Bug 相关的部分）。
   - 命中用例的 `priority` 作为优先级默认建议。
2. **补充 PRD** `prd/specs/product-requirement.md`：用例缺失或不全时，按 P0xx 页面/功能点描述补出操作流程与预期。
3. **实际结果**：由一句话现象推断（如"点击无反应"="点击后无任何状态变化/不跳转"）。
4. 若一句话太模糊、无法匹配到用例/PRD，再用 AskQuestion 追问最少必要信息（在哪个页面、点了什么）。

### 第三步：动态判端（不依赖固定分类配置）

判定问题所属端（支持多端，分主/次）：

1. 基于第二步定位的 P0xx 功能点，到对应代码目录追踪：
   - 小程序 → `frontend-mini/`
   - 服务端 → `backend/`（结合 `contracts/openapi.yaml` 看接口）
   - 后台前端 → `frontend-admin/`
2. 判定规则参考：
   - UI 显示错乱/布局/动画/手势/交互无反应 → 小程序（或后台前端）
   - 数据缺失/错误/排序/业务规则不符 → 服务端
   - 同时涉及展示与数据 → 多端，标主/次
3. 可选做代码级定位，记录 `文件路径 L行号: 线索`。

### 第四步：组装 Bug 文案

按以下字段顺序组装正文（写入临时文件再用 `--description-file` 传，避免转义问题）：

```markdown
**问题简单描述：** {一句话描述}

**关联功能点：** {P0xx-页面} > {功能点}
  - PRD 描述：{PRD 摘要 1-2 句}

**前提条件：**
- {条件}

**复现步骤：**
  Step1: ...
  Step2: ...

**预期结果：** {预期}

**实际结果：** {实际}

**问题所属端：** {小程序/服务端/后台前端，多端逗号分隔，标主/次}

**优先级：** {P0/P1/P2}

**代码定位：**（可选）
- `{文件}` L{行}: {线索}
```

`summary` 用第一步那句话。**步骤/预期已在第二步自动生成，无需用户手填**——把生成结果连同判端、优先级一起带入第五步确认。

### 第五步：AskQuestion 确认（逐项可选确认）

提交前用 AskQuestion 向用户展示已自动生成的步骤/预期，并逐项确认/补充下列字段。除「所属端」「文案」外其余均为**可选**，用户不填则不传给 Jira（采用项目默认）。建议把 AI 已推断出的值作为默认选项预置：

| 确认项 | 是否必填 | 来源 / 默认 | 对应参数 |
|--------|---------|------------|----------|
| 步骤/预期/前提 | 必填（已自动生成） | 第二步用例库/PRD 推导，用户可改 | 写入正文 |
| 文案（标题+正文） | 必填 | 第四步组装 | `--summary` / `--description-file` |
| **优先级** | 必填（必填字段） | 命中用例 priority 经 `priority_map` 给默认 | `--option 优先级=<值>` |
| **缺陷类型** | 必填（必填字段） | 默认「原功能问题」 | `--option 缺陷类型=<值>` |
| **所属系统**（端） | 必填（必填字段） | 第三步判端经 `side_to_system` 给默认 | `--option 所属系统=<值>` |
| 指定人（经办人） | 可选 | 用户输入用户名，留空=不指派 | `--assignee` |
| 影响版本 | 必填（必填字段） | 用户从项目版本里选 | `--affects-version` |
| 修复版本 | 可选 | 用户输入，可多个 | `--fix-version` |

**「优先级 / 缺陷类型 / 所属系统」三项必须做成 AskQuestion 选项**，选项值取自 [jira-config.yaml](jira-config.yaml) 的 `field_options`（与 Jira 项目实际选项一致）：

- 优先级：紧急 / 严重 / 重要 / Medium / 次要 / 微小
- 缺陷类型：开发中可避免的问题 / 普通问题 / 修复引入新问题 / 原功能问题 / 性能问题+特殊场景/机型 / 功能需求不明确/需求变动 / 对测试思路有帮助的 / 建议优化
- 所属系统：Android / iOS / 前端 / 服务端 / 推荐服务 / 后台 / API接口 / 数据
  - 自动判端默认映射（`side_to_system`）：小程序→前端、服务端→服务端、后台前端→后台

交互建议：用 AskQuestion 把上述三项做成单选（预置 AI 推断的默认值），再对自由输入项（经办人用户名、影响版本）追问。用户确认后，三项用 `--option 字段名=值名` 传入，脚本自动解析为正确字段 id。

### 第六步：提交

`create` 支持指定下列字段（按 [jira-config.yaml](jira-config.yaml) 的 `side_map`/`priority_map` 做端/优先级转换）：

| 需求 | 参数 | 说明 |
|------|------|------|
| 指定人（经办人） | `--assignee` | Jira 用户名 |
| 缺陷类型（issue type） | `--issuetype` | 默认 `Bug`，可改成「缺陷/故障」等实例中的类型名 |
| Bug 优先级 | `--priority` | 端到端：P0→Highest 等，取 `priority_map` |
| 影响版本 | `--affects-version` | 可多次；版本名须与 Jira 项目已有版本一致 |
| 修复版本 | `--fix-version` | 可多次 |
| 所属端 | `--label`（默认）或 `--component` | 取 `side_map`，多端多次传入 |
| 其它自定义字段 | `--field key=value` | value 按 JSON 解析（如 `--field customfield_10010=1.0`） |

> 「缺陷类型」若你们用的是独立的自定义字段（而非 issue type），用 `--field` 写入对应的 `customfield_xxxxx`。

```bash
python .claude/skills/jira-bug/scripts/jira_client.py create \
  --summary "地图首页寻宠雷达点击后没有任何反应" \
  --description-file /tmp/jira-bug-body.md \
  --option 优先级=重要 \
  --option 缺陷类型=原功能问题 \
  --option 所属系统=前端 \
  --assignee zongxuqin \
  --affects-version "A8.16.0"
```

说明：`--issuetype` 缺省取 config（缺陷）；三个下拉项用 `--option` 传，脚本按 `field_options` 解析为正确字段 id。成功后向用户展示返回的 KEY 与 URL。提交前可加 `--dry-run` 先预览 payload。

---

## 功能三：按条件筛选/拉取 Bug

用 `search`，支持的筛选条件见 [references/jql-filters.md](references/jql-filters.md)。默认只查 `Bug` 类型、按创建时间倒序。

```bash
# 按状态 + 优先级
python .claude/skills/jira-bug/scripts/jira_client.py search \
  --status "待修复" --priority 重要 --limit 20

# 近一周新建的紧急 Bug
python .claude/skills/jira-bug/scripts/jira_client.py search \
  --priority 紧急 --created-after -7d

# 按"端/所属系统"筛选用 JQL 透传（cf[10300]）
python .claude/skills/jira-bug/scripts/jira_client.py search \
  --jql 'project = KKQA AND type = 缺陷 AND cf[10300] = "服务端" ORDER BY created DESC'
```

输出为 `KEY | 状态 | 优先级 | 经办人 | 创建 | 摘要` 表格，并附打开链接；加 `--json` 输出原始数据。

---

## 参考

- 步骤/预期素材源：测试用例库 `testing/testcases/product-requirement/*.yaml`（含 preconditions/steps/expected_results）
- 连接/字段映射配置：[jira-config.yaml](jira-config.yaml)
- 筛选条件 → JQL 对照：[references/jql-filters.md](references/jql-filters.md)
- CLI 源码：[scripts/jira_client.py](scripts/jira_client.py)
- GitHub 版（同类工作流参考）：[../create-bug-issue/SKILL.md](../create-bug-issue/SKILL.md)
