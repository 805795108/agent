---
name: jira-fetch
description: >
  从自建 Jira 拉取 Issue 数据 + 写回 Issue 状态/评论的 CLI。支持读：项目 Bug 列表、我的待办、单个 Issue 详情、自定义 JQL、
  下载附件（截图 / 视频，视频自动抽关键帧供读图）；写：列出可用 transitions、执行状态流转（含 start / done 便捷别名）、追加评论。
  当用户提到"拉 Jira"、"Jira 列表"、"我的待办"、"查一下 PROJ-123"、"项目有哪些 Bug"、"修完了改 Jira 状态"、
  "把 Bug 改成修复中 / 自测中"、"给 Jira 评论"、"流转 Issue 状态"、"看 Bug 截图 / 视频"、"下载 Jira 附件" 等意图时使用本 skill。
  也可被其他 skill（如 mp-issue-fix-skill、mp-bugfix-close-skill、web-issue-fix-skill）调用做读写。
---

# Jira Issue 拉取与回写

## 认证配置

认证信息存放在 skill 目录下的 `config.json`（已在 .gitignore 中排除）。
Jira 地址固定为 `https://jira.quickcan.com`（公司统一），硬编码在脚本中无需配置。

**配置文件路径**: `.claude/skills/jira-fetch/config.json`

```json
{
  "username": "your-username",
  "password": "your-password"
}
```

首次使用时，如果 `config.json` 不存在，提醒用户创建它并填入凭据。不要在对话中询问密码——只需告知用户文件路径和格式。

## 使用方式

运行脚本（无需指定 `--config`，会自动从 skill 目录查找 config.json）：

```bash
python3 .claude/skills/jira-fetch/scripts/jira_fetch.py <command> [options]
```

所有选项（`--output`、`--max-results`、`--fields`）都跟在各子命令后面，不是全局参数。

### 可用命令

**读类（不改 Issue）**

| 命令 | 用途 | 示例 |
|------|------|------|
| `bugs -p <KEY>` | 拉取项目未关闭的 Bug | `bugs -p KKQA` |
| `my-todo` | 拉取当前用户的待办 Issue | `my-todo` |
| `issue <KEY>` | 获取单个 Issue 详情（自动含 description） | `issue KKQA-69063` |
| `jql "<query>"` | 执行自定义 JQL 查询 | `jql "project = KKQA AND priority = 紧急"` |
| `transitions <KEY>` | 列出当前状态可用的流转选项 | `transitions KKQA-69110` |
| `attachments <KEY>` | 列出附件元数据（图片 / 视频 / 其他） | `attachments KKQA-69202` |
| `attachments <KEY> --download` | 下载附件到本地（图片可直接读图；视频自动抽关键帧） | `attachments KKQA-69202 --download` |

**写类（会改 Issue 状态/评论）**

| 命令 | 用途 | 触发角色 | 示例 |
|------|------|---------|------|
| `start <KEY>` | 等待修复 → 修复中（领取 Bug） | 研发 | `start KKQA-69110 -m "开始修复"` |
| `done <KEY>` | 修复中 → 自测中（提交自测） | 研发 | `done KKQA-69110 -m "已修复 abc123"` |
| `resolve <KEY>` | 自测中 → 已解决（自测通过移交 QA，**备注必填**） | 研发 | `resolve KKQA-69110 -m "<问题原因/影响范围>"` |
| `confirm <KEY>` | 已解决 → 已确认（QA 验证通过） | QA | `confirm KKQA-69110 -m "测试通过"` |
| `reopen <KEY>` | 已解决 → 等待修复（QA 验证不通过/复发，**备注必填**） | QA | `reopen KKQA-69110 -m "复现"` |
| `transition <KEY>` | 通用流转，需 `--id` / `--name` / `--alias` 三选一 | 任意 | `transition KKQA-69110 --id 71` |
| `comment <KEY> -m` | 追加一条评论（不改状态） | 任意 | `comment KKQA-69110 -m "已合主干"` |

所有写类命令都支持 `--dry-run`，只解析并打印将要执行的动作，不真正调用 Jira API，调试钩子或脚本时强烈建议先 dry-run。

> ⚠️ **`resolve` / `reopen` 备注必填**：Jira 工作流弹窗硬性要求「请在备注中说明问题原因/影响范围」，不传 `-m` argparse 直接报错。

### 每个命令的选项

- `-n, --max-results <N>` — 最多返回条数，默认 50
- `--fields <f1,f2,...>` — 指定返回字段，默认 `summary,status,assignee,priority,issuetype,created,updated`
- `-o, --output json|table` — 输出格式，默认 table

`attachments` 专属选项：

- `--download` — 下载附件到本地（不带则仅列元数据）
- `--dir <path>` — 自定义下载目录，默认 `.claude/skills/jira-fetch/attachments/<KEY>/`（已 gitignore）
- `--video-frames <N>` — 每个视频抽取的关键帧数量，默认 4；`0` 表示只存视频不抽帧

> 📌 **读 Bug 必看截图 / 视频**：`issue <KEY> -o json` 里的 `attachment[].content` 只是**带鉴权的下载直链**，不是图片本身。要"看到"截图 / 视频，必须先 `attachments <KEY> --download` 把文件拉到本地，再用读图能力打开。**视频**无法直接看，下载时已自动用 ffmpeg 抽好关键帧（`<视频名>.frames/*.jpg`），读这些帧即可。下载目录在 `.gitignore` 中忽略，不污染仓库。

## 使用场景

### 场景 1：用户问"项目有哪些 Bug"

```bash
python3 .claude/skills/jira-fetch/scripts/jira_fetch.py bugs -p KKQA
```

### 场景 2：用户问"我有哪些待办"

```bash
python3 .claude/skills/jira-fetch/scripts/jira_fetch.py my-todo
```

### 场景 3：用户问"查一下 KKQA-69063"

```bash
python3 .claude/skills/jira-fetch/scripts/jira_fetch.py issue KKQA-69063
```

单条 Issue 会以详情模式展示（字段逐行 + 完整 description）。
如需结构化数据供程序解析：

```bash
python3 .claude/skills/jira-fetch/scripts/jira_fetch.py issue KKQA-69063 -o json
```

### 场景 3.5：读 Bug 看截图 / 视频关键帧（推荐随 `issue` 一起做）

拉取 Issue 详情后，若 `attachment` 非空，**务必**下载附件再看图——`content` 只是直链，AI 看不到画面：

```bash
# 1) 下载该 Issue 的全部附件（图片 + 视频抽帧）到本地（默认 attachments/<KEY>/，已 gitignore）
python3 .claude/skills/jira-fetch/scripts/jira_fetch.py attachments KKQA-69202 --download

# 2) 命令会打印「可读图片清单」（含图片本体 + 视频关键帧 .frames/*.jpg）；
#    AI 用读图能力逐个打开这些本地路径，即可看到截图 / 视频关键帧再排查。
```

只想先看有哪些附件、不下载：

```bash
python3 .claude/skills/jira-fetch/scripts/jira_fetch.py attachments KKQA-69202
```

要点：
- 图片（jpg/png/gif/webp）下载后可直接读图。
- 视频下载后自动用 ffmpeg 抽 4 张均匀关键帧（`--video-frames N` 可调）；无 ffmpeg 时仅保留视频文件并提示。
- 下载目录已在 `.gitignore` 忽略（`/.claude/skills/jira-fetch/attachments/`），纯本地排查用。

### 场景 4：自定义 JQL

```bash
python3 .claude/skills/jira-fetch/scripts/jira_fetch.py jql "project = KKQA AND status = 修复中"
```

### 场景 5：被其他 skill 调用

其他 skill（如 mp-issue-fix-skill）获取 Issue 详情时：

```bash
python3 .claude/skills/jira-fetch/scripts/jira_fetch.py issue KKQA-69063 -o json
```

解析 JSON 中的 `summary`、`description`、`status` 等字段即可。

### 场景 6：领取 Bug（开始修复）

```bash
python3 .claude/skills/jira-fetch/scripts/jira_fetch.py start KKQA-69110 -m "开始修复，预计 1d"
```

执行后 Issue 从「等待修复」流转到「修复中」，并追加一条评论。

### 场景 6.5：自测通过移交 QA（`resolve`，备注必填）

```bash
python3 .claude/skills/jira-fetch/scripts/jira_fetch.py resolve KKQA-69110 -m "$(cat <<'EOF'
【问题原因】
app.js 太阳码 scene 解析后，未先于「最近景区自动切换」 setTourismOverride，
导致 tourism_area_id 被冷启动逻辑覆盖。

【修复】
- app.js: onLaunch 处理 scene 时立即 setTourismOverride
- utils/tourism-override.js: 抽出 priority 常量，提升优先级

【影响范围】
- 仅冷启动 + 太阳码场景
- 不影响 GPS 漫游切城防抖（仍需连续 ≥5s）

【自测结果】
1. 太阳码冷启动场景下景区上下文稳定保持景区 B ✅
2. 普通冷启动仍走「最近景区自动切换」 ✅
3. 单测 / E2E 全部通过 ✅
EOF
)"
```

执行后 Issue 从「自测中」流转到「已解决」，等 QA 同学验证。  
**`resolve` 不传 `-m` 会直接报错**（对应 Jira 弹窗的「请在备注中说明问题原因/影响范围」硬约束）。

### 场景 7：修完提交自测（推荐用 `done`）

```bash
python3 .claude/skills/jira-fetch/scripts/jira_fetch.py done KKQA-69110 -m "$(cat <<'EOF'
【修复说明】
- 根因：app.js 太阳码 scene 解析后未先于「最近景区自动切换」 setTourismOverride
- 修改：在 onLaunch 处理 scene 时立即写入 tourismOverride，并提升优先级
- 影响：通过太阳码进入景区 B 后稳定保持景区 B，不再被冷启动「最近景区」覆盖

【提交信息】
- Branch: fix/KKQA-69110-sun-code-scene-stable
- Commit: <will be filled by hook>
- 改动文件:
  - frontend-mini/app.js
  - frontend-mini/utils/tourism-override.js

【自测要点】
1. 太阳码冷启动场景下景区上下文稳定
2. 不影响 GPS 漫游切城防抖（仍需 ≥5s）
EOF
)"
```

执行后 Issue 从「修复中」流转到「自测中」并追加这条详细评论。

### 场景 8：通用流转 / 退回 / 延期

```bash
# 退回为「不是 bug」
python3 .claude/skills/jira-fetch/scripts/jira_fetch.py transition KKQA-69110 --alias reject -m "复测无法复现"

# 延期处理
python3 .claude/skills/jira-fetch/scripts/jira_fetch.py transition KKQA-69103 --alias defer -m "依赖后台改造，下个迭代修"

# 用 transition id 直接流转（最稳）
python3 .claude/skills/jira-fetch/scripts/jira_fetch.py transition KKQA-69110 --id 71
```

### 场景 9：单独追加评论（不改状态）

```bash
python3 .claude/skills/jira-fetch/scripts/jira_fetch.py comment KKQA-69110 -m "已合并到 release/v1.10"
```

### 场景 10：QA 验证通过（`confirm`）/ 验证不通过（`reopen`）

```bash
# QA 验证通过
python3 .claude/skills/jira-fetch/scripts/jira_fetch.py confirm KKQA-69110 -m "iOS / Android 各机型回归通过"

# QA 验证不通过：reopen（备注必填）
python3 .claude/skills/jira-fetch/scripts/jira_fetch.py reopen KKQA-69110 -m "iPhone 14 仍可复现，附视频 ..."
```

## KKQA 完整工作流

```
等待修复  ──(71 处理中)──▶  修复中  ──(231 自测)──▶  自测中  ──(241 已修复)──▶  已解决  ──(91 确认修复)──▶  已确认
   │                          │                                                │
   │                          ├─(111 延期处理)─▶ 延期修复                       └─(121 Reopen)─▶ 等待修复
   │                          │
   └─(221 不是bug)─▶ 待确认    └─(161 不是bug)─▶ 待确认
```

研发 → QA 主链路（粗体）：

| 阶段         | CLI 命令          | transition id | 备注必填 | 触发人 |
|--------------|-------------------|---------------|----------|--------|
| 领取 Bug     | `start`           | 71  (处理中)   | 否       | 研发   |
| 提交自测     | `done`            | 231 (自测)     | 推荐填   | 研发   |
| **自测通过** | **`resolve`**     | **241 (已修复)** | **是** | **研发** |
| QA 验证通过  | `confirm`         | 91  (确认修复) | 否       | QA     |
| QA 验证不通过| `reopen`          | 121 (Reopen)   | 是       | QA     |
| 不是 bug     | `--alias reject`  | 221 / 161     | 推荐填   | 任意   |
| 延期处理     | `--alias defer`   | 111 (延期处理) | 推荐填   | 研发   |

> 注意：Jira transition id 在不同 Issue Type / 工作流上可能不同。如果 `--alias` 找不到目标，先跑 `transitions <KEY>` 看实际可用项，再用 `--id` 精确指定。

> ⚠️ **`resolve` 一定要等到自测通过**。研发 commit 时只走到 `done`（自测中），自测人工通过后才手动跑 `resolve`。**不要把 `resolve` 接进 commit-msg 钩子**——那等于跳过自测直接关 Bug。

## 输出格式

**列表模式**（多条结果）：

```
key        | summary        | status | assignee | priority | issuetype | created    | updated
-----------|----------------|--------|----------|----------|-----------|------------|-----------
KKQA-69063 | 【祈愿定轨...  | 等待修复 | 呼日     | 重要     | 缺陷      | 2026-05-29 | 2026-05-29
```

**详情模式**（单条 issue）：

```
key: KKQA-69063
summary: 【祈愿定轨多选信息展示】...
status: 等待修复
assignee: 呼日
priority: 重要

--- description ---
【详细步骤】
1.打开祈愿bar
2.打开定向祈愿弹窗
...
```

**json 模式**（`-o json`）：原样输出 JSON 数组。

## 注意事项

- config.json 包含密码明文，确保已加入 .gitignore（已配置）
- Jira 地址 `https://jira.quickcan.com`，使用 REST API v2
- 认证方式为 Basic Auth（Base64 编码 username:password）
- 自建 Jira 使用自签名证书，脚本中已主动关闭证书校验（见 `SSL_CONTEXT`）
- 公司 Jira 使用中文状态（修复中、等待修复、已关闭等），默认排除已完结状态
- 如果请求失败，脚本输出 HTTP 状态码和错误信息（含 Jira 返回的 errorMessages）
- 单次最多取 50 条（可通过 `-n` 调大，Jira 上限通常 1000）

## 写入相关注意事项

- 写类命令是真实操作 Jira，**不可逆**。研发自测前请先用 `--dry-run` 演练一次
- `transition` 走的是工作流，权限不足会报 HTTP 403/404，请联系 Jira 管理员开权限
- 评论支持 Jira wiki 语法（`{code}`、`*粗体*`、`# 列表`、`h3.` 等）
- 推荐评论模板（中文详细版）：

  ```
  【修复说明】
  - 根因：<一句话根因>
  - 修改：<关键改动点>
  - 影响：<影响面 / 兼容性>

  【提交信息】
  - Branch: <分支>
  - Commit: <sha>
  - 改动文件:
    - <file 1>
    - <file 2>

  【自测要点】
  1. <验证步骤 1>
  2. <验证步骤 2>
  ```

## 自动化触发

本 skill 可以被以下方式自动触发：

1. **Git commit-msg 钩子** —— 见 `scripts/git-hooks/commit-msg`，commit message 含 `KKQA-xxxxx` 自动加评论；含 `fixes KKQA-xxxxx` 自动 `done`（流转到自测中）。安装方式：

   ```bash
   bash scripts/git-hooks/install.sh
   ```

2. **`mp-bugfix-close-skill`** —— `mp-issue-fix-skill` 修完后自动调用，做到「修完即闭环」。
