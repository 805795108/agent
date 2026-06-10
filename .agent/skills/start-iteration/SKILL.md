---
name: start-iteration
description: |
  开启需求迭代（SOP 入口）：在 ai-docs/ 下创建迭代工作目录、记录基线 Git 版本并激活为当前迭代，
  后续所有服务端 SOP 技能（PRD 生成/优化、系统设计优化、任务拆分、按计划开发）的产物自动归入此目录。
  触发词："开启迭代"、"新建迭代"、"开始需求"、"新需求"、"start iteration"。
domain: backend
dependencies:
  required: []
  optional: []
inputs:
  - name: DESCRIPTION
    required: true
  - name: BASE
    required: false
outputs:
  - ai-docs/iter-{NNN}-{desc}/meta.md
  - ai-docs/.active-iteration
tags: [迭代, SOP, 服务端, 入口]
---

# 开启需求迭代

> **交互纪律**：本技能受 [`../shared/interaction-protocol.md`](../shared/interaction-protocol.md) 约束。`DESCRIPTION` 缺失、`BASE` 待确认、目录覆盖确认等所有需要用户回答的节点必须用 `AskQuestion` 询问并暂停执行，禁止使用隐含默认值。

在 `ai-docs/` 下创建迭代工作目录，记录基线 Git 版本，激活为当前迭代。后续所有技能（PRD 优化、系统设计优化、变更检测、任务拆分、任务校验、按计划开发）的生成文档将自动归入此迭代目录。

## 输入

| 参数 | 必选 | 说明 |
|------|------|------|
| `DESCRIPTION` | 是 | 迭代简述（英文 kebab-case，如 `user-auth-refactor`） |
| `BASE` | 否 | 基线版本（commit SHA / tag / branch）。默认为当前 `HEAD` |

缺少 `DESCRIPTION` 时询问用户。若用户给出中文描述，协助转换为 kebab-case 英文。

## 执行步骤

### Step 1: 收集参数并确认

1. 扫描 `ai-docs/` 下已有的 `iter-*` 目录，取最大序号 +1，三位零填充：

```bash
mkdir -p ai-docs

LAST_SEQ=$(ls -d ai-docs/iter-* 2>/dev/null | sed 's/.*iter-\([0-9]*\).*/\1/' | sort -n | tail -1)
NEXT_SEQ=$(printf "%03d" $(( ${LAST_SEQ:-0} + 1 )))
```

2. 获取默认基线版本：

```bash
DEFAULT_BASE=$(git rev-parse --short HEAD)
```

3. 向用户展示参数并等待确认：

> 即将创建迭代，请确认以下参数：
>
> | 参数 | 值 |
> |------|-----|
> | 迭代编号 | iter-{NEXT_SEQ}-{DESCRIPTION} |
> | 基线版本 | {DEFAULT_BASE}（当前 HEAD） |
>
> 如需调整基线版本，请指定 commit SHA / tag / branch；否则回复确认。

4. 用户指定 `BASE` 时验证并使用，未指定则使用默认值：

```bash
# 用户指定时
BASE_SHA=$(git rev-parse --verify "${BASE}")
# 未指定时
BASE_SHA=$(git rev-parse HEAD)
```

### Step 2: 创建迭代目录与元信息

```bash
ITER_NAME="iter-${NEXT_SEQ}-${DESCRIPTION}"
ITER_DIR="ai-docs/${ITER_NAME}"
CREATED_AT=$(date '+%Y-%m-%d %H:%M')

mkdir -p "${ITER_DIR}"
```

写入 `{ITER_DIR}/meta.md`：

```markdown
# 迭代元信息

| 属性 | 值 |
|------|-----|
| 迭代编号 | {ITER_NAME} |
| 基线版本 | {BASE_SHA} |
| 创建时间 | {CREATED_AT} |
| 状态 | active |
| 描述 | {用户输入的原始描述} |
```

### Step 3: 激活迭代

将迭代目录名写入 `.active-iteration`，使后续技能自动发现：

```bash
echo "${ITER_NAME}" > ai-docs/.active-iteration
```

### Step 4: 确认

向用户输出：

> 迭代已创建并激活
> - 目录: `{ITER_DIR}`
> - 基线: `{BASE_SHA 短哈希}`
> - 后续技能将自动使用此迭代目录

---

## 迭代目录结构预览

迭代创建后为空目录，后续技能执行时自动按需创建子目录：

```
ai-docs/{ITER_NAME}/
├── meta.md                  # 本技能创建
├── prd-changes.md           # system-design-opt 覆盖生成
├── design-changes.md         # split-task Phase 1 覆盖生成
├── to-clean.md              # system-design-opt 追加写入
├── prd-opt/                 # prd-optimization 创建
│   └── round-{yyyyMMddHHmm}/
├── system-opt/              # system-design-opt 创建
│   └── round-{yyyyMMddHHmm}/
└── tasks/                   # split-task Phase 2 创建
    ├── task-overview.md
    ├── task-*.md
    ├── validation-report.md # split-task Phase 3 创建
    └── conflict.md          # planned-development 创建
```

---

## 迭代上下文解析约定（供其他技能引用）

所有下游技能在 Step 0 统一执行以下解析逻辑，获取 `ITER_DIR`：

1. 若用户显式传入 `ITER_DIR` → 使用该值
2. 否则读取 `ai-docs/.active-iteration` 文件内容 → 拼接为 `ai-docs/{内容}`
3. 若文件不存在或为空 → 提示用户先运行 `start-iteration` 技能

解析成功后，从 `{ITER_DIR}/meta.md` 读取迭代元信息（`基线版本` 字段即为 `BASE_SHA`）。

---

## 约束

| # | 约束 | 说明 |
|---|------|------|
| 1 | 描述格式 | 必须是英文 kebab-case（如 `user-auth`），不含中文或空格 |
| 2 | 不覆盖已有迭代 | 序号自动递增，不复用已有编号 |
| 3 | 单活跃迭代 | `.active-iteration` 只指向一个迭代，新建时自动切换 |
| 4 | 不修改代码 | 本技能只创建目录和元信息文件，不修改任何代码或文档 |
| 5 | 不创建子目录 | 子目录由各下游技能按需创建，本技能只创建迭代根目录和 meta.md |
