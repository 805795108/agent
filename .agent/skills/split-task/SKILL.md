---
name: split-task
description: |
  一键完成"检测变更 → 拆分任务 → 校验覆盖 → 自动修复"全流程编排。
  四个阶段由独立子 agent 执行（上下文隔离），阶段间通过文件传递信息。
  当用户提到"拆分任务"、"拆解任务"、"split tasks"、"生成开发任务"、"任务拆分"、"task breakdown"、
  "识别变更"、"变更检测"、"diff 合约"、"detect changes"、"校验任务"、"validate tasks" 时触发。
domain: backend
dependencies:
  required: [system-design-opt]
  optional: []
inputs:
  - name: ITER_DIR
    required: false
outputs:
  - "{ITER_DIR}/tasks/task-overview.md"
  - "{ITER_DIR}/tasks/task-*.md"
tags: [任务拆分, 变更检测, 覆盖校验, SOP, 服务端]
---

# 任务拆分全流程

> **交互纪律**：本技能受 [`../shared/interaction-protocol.md`](../shared/interaction-protocol.md) 约束。Step 0 参数确认、Phase 3 校验结果分流（接受 WARN / 进入 Phase 4 / 终止）等所有需要用户决策的节点，必须用 `AskQuestion` 询问并暂停执行，禁止使用隐含默认值。

检测变更 → 拆分任务 → 校验覆盖 → 修复（如需），一键完成。

## 参与者

| 角色 | 职责 |
|------|------|
| 编排者（本 Skill） | 共享初始化、门控判断、流程控制、用户交互 |
| Phase 1 子 agent（generalPurpose, fast） | 检测合约文档变更，生成 design-changes.md |
| Phase 2 子 agent（generalPurpose, 继承父模型） | 拆分变更为开发任务，生成 task-*.md + task-overview.md |
| Phase 3 子 agent（generalPurpose, 继承父模型） | 校验任务覆盖性，生成 validation-report.md |
| Phase 4 子 agent（generalPurpose, 继承父模型）（条件触发） | 修复校验发现的遗漏/重复问题 |
| 用户 | Step 0 确认参数 |

## 输入

| 参数 | 必选 | 说明 |
|------|------|------|
| `ITER_DIR` | 否 | 迭代目录路径（未传则从 `ai-docs/.active-iteration` 自动解析） |
| `BASE` | 否 | 基线版本（默认从 `meta.md` 读取） |
| `HEAD` | 否 | 目标版本（默认当前 HEAD） |

## 文件流转

```
Phase 1                     Phase 2                      Phase 3                 Phase 4
detect                      split                        validate                fix
  │                           │                            │                       │
  ├→ design-changes.md ──→    ├→ task-*.md ───────────→    ├→ validation-       ─→ ├→ 修改 task-*.md
  │                           ├→ task-overview.md ──→     │   report.md            ├→ 修改 task-overview.md
  │                           │                           │                       │
                                                          ↑                       │
                                                          └───── 重新校验 ←────────┘
```

## 参考文档

| 文档 | 路径 | 用途 |
|------|------|------|
| Phase 1 指令 | `.agent/skills/split-task/phase-detect-changes.md` | 子 agent 执行的变更检测流程 |
| Phase 2 指令 | `.agent/skills/split-task/phase-split-tasks.md` | 子 agent 执行的任务拆分流程 |
| Phase 3 指令 | `.agent/skills/split-task/phase-validate-tasks.md` | 子 agent 执行的校验流程 |

---

## Step 0: 共享初始化（编排层执行）

### 0a. 解析迭代上下文

1. 若用户显式传入 `ITER_DIR` → 使用该值
2. 否则读取 `ai-docs/.active-iteration` 文件内容 → 拼接为 `ai-docs/{内容}`
3. 若文件不存在或为空 → **终止流程**，提示用户先执行 `start-iteration` 技能

解析成功后，从 `{ITER_DIR}/meta.md` 读取：
- `基线版本` 字段作为 `BASE`（用户显式传入时以用户值为准）
- 其他迭代元信息

### 0b. 前置门禁

检查 `{ITER_DIR}/prd-changes.md` 是否存在：
- 存在 → 继续
- **不存在 → 终止流程**，提示用户先执行 `system-design-opt` 技能生成 `prd-changes.md`

### 0c. 确认参数

向用户展示参数：

> 即将执行任务拆分全流程，请确认参数：
>
> | 参数 | 值 |
> |------|-----|
> | 迭代目录 | `{ITER_DIR}` |
> | 基线版本 | `{BASE}` |
> | 目标版本 | `{HEAD}` |
> | PRD 变更 | `{ITER_DIR}/prd-changes.md` |
>
> 流程：Phase 1 检测变更 → Phase 2 拆分任务 → Phase 3 校验覆盖 → Phase 4 修复（如需）

等待用户确认后继续。

---

## Phase 1: 检测合约文档变更

### 1a. 启动子 agent

```
Task subagent_type="generalPurpose" model="fast"

请读取技能指令文件 .agent/skills/split-task/phase-detect-changes.md 并严格按其流程执行。

参数：
- BASE: {BASE}
- HEAD: {HEAD}
- ITER_DIR: {ITER_DIR}
- PRD_CHANGES: {ITER_DIR}/prd-changes.md
- OUTPUT_PATH: {ITER_DIR}/design-changes.md

返回：变更文件统计（N 个文件有变更）+ 各文件变更数。
```

### 1b. 门控

| 条件 | 动作 |
|------|------|
| design-changes.md 存在且变更数 > 0 | 继续 Phase 2 |
| design-changes.md 存在但所有文件均"无变更" | 告知用户无合约变更，**流程结束** |
| 文件不存在或子 agent 失败 | **终止流程**，告知用户排查 |

> ✅ `Phase 1 完成 — N 个文件有变更，共 M 条变更项`

---

## Phase 2: 拆分变更为开发任务

### 2a. 启动子 agent

```
Task subagent_type="generalPurpose"

请读取技能指令文件 .agent/skills/split-task/phase-split-tasks.md 并严格按其流程执行。

参数：
- ITER_DIR: {ITER_DIR}
- CHANGE_REPORT_PATH: {ITER_DIR}/design-changes.md
- OUTPUT_DIR: {ITER_DIR}/tasks/

返回：任务总数 + 并行分组信息。
```

### 2b. 门控

| 条件 | 动作 |
|------|------|
| task-*.md 文件数 > 0 且 task-overview.md 存在 | 继续 Phase 3 |
| 无文件生成或子 agent 失败 | **终止流程**，告知用户排查 |

> ✅ `Phase 2 完成 — 共 N 个 Task，可分 K 批并行执行`

---

## Phase 3: 校验任务覆盖性

### 3a. 启动子 agent

```
Task subagent_type="generalPurpose"

请读取技能指令文件 .agent/skills/split-task/phase-validate-tasks.md 并严格按其流程执行。

参数：
- ITER_DIR: {ITER_DIR}
- PRD_BASE: {BASE}
- PRD_HEAD: {HEAD}

返回：校验总结（技术覆盖 PASS/FAIL + 需求覆盖 PASS/WARN/FAIL）+ 可自动修复项数 + 需上游修复项数。
```

### 3b. 门控

| 条件 | 动作 |
|------|------|
| 技术覆盖 PASS 且 需求覆盖 PASS | **流程结束**，汇报成功 |
| 需求覆盖 WARN（部分覆盖） | 询问用户是否接受，接受则结束，否则进入 Phase 4 |
| 存在可自动修复项 | 进入 Phase 4 |
| 仅存在需上游修复项（无可自动修复项） | **终止**，输出上游问题清单给用户 |

**失败原因分流**：

| 失败类型 | 可自动修复 | 处置 |
|---------|----------|------|
| Task 拆分遗漏（design-changes 有但 task 没覆盖） | 是 | Phase 4 修复 |
| 非法重复覆盖 | 是 | Phase 4 修复 |
| PRD 完全缺失 — 合约文档遗漏 | 否 | 终止，建议补充合约后重新执行 |
| PRD 完全缺失 — design-changes 遗漏 | 否 | 终止，建议重新执行 |

> 📋 `Phase 3 完成 — 技术覆盖: {PASS/FAIL}，需求覆盖: {PASS/WARN/FAIL}`

---

## Phase 4: 修复任务（条件触发，最多 2 轮）

### 4a. 启动修复子 agent

```
Task subagent_type="generalPurpose"

你是任务拆分修复代理。基于校验报告修复任务文件中的遗漏和重复问题。

输入：
- ITER_DIR: {ITER_DIR}
- VALIDATION_REPORT: {ITER_DIR}/tasks/validation-report.md
- CHANGE_REPORT: {ITER_DIR}/design-changes.md
- TASK_DIR: {ITER_DIR}/tasks/

执行要求：
1. 读取 VALIDATION_REPORT，提取"三、修复行动清单 > 可自动修复"中的所有行动项
2. 对每个遗漏项：
   a. 读取 CHANGE_REPORT 中对应的变更详情
   b. 判断应归入哪个已有 Task（参照变更报告的模块归属和 Task 的所属模块）
   c. 若无合适的已有 Task → 创建新的 task-{NNN}.md（编号接续已有最大编号）
   d. 修改 Task 文件：在"变更来源"中添加遗漏的变更项，在"需求详情"中补充对应的合约/Schema/规则片段
3. 对每个非法重复项：
   a. 保留 owner Task 中的变更项，从非 owner Task 中移除
   b. 若移除后某 Task 变更来源为空 → 删除该 Task 文件
4. 更新 task-overview.md（任务列表、并行分组、覆盖性自检结果、依赖拓扑）
5. 不修改 design-changes.md 和 validation-report.md

返回：修复数（遗漏补充 N 项 + 重复消除 M 项）+ 修改的文件清单。
```

### 4b. 修复后门控

修复完成后，**自动回到 Phase 3** 重新校验。

| 条件 | 动作 |
|------|------|
| 当前轮次 ≤ 2 且修复数 > 0 | 回到 Phase 3 重新校验 |
| 当前轮次 > 2 | **终止**，输出剩余问题清单给用户 |
| 修复数 = 0（无法修复更多） | **终止**，输出剩余问题清单给用户 |

> 🔧 `Phase 4 第 {R} 轮修复 — 补充 {N} 项遗漏，消除 {M} 项重复`

---

## 最终汇报

流程结束时（无论成功或终止），向用户汇报：

```
## 任务拆分全流程完成

| 阶段 | 状态 | 产出 |
|------|------|------|
| Phase 1: 检测变更 | ✅/❌ | {ITER_DIR}/design-changes.md |
| Phase 2: 拆分任务 | ✅/❌ | {ITER_DIR}/tasks/task-*.md (N 个) |
| Phase 3: 校验覆盖 | ✅/❌ | {ITER_DIR}/tasks/validation-report.md |
| Phase 4: 修复 | ✅/⏭️/❌ | {修复摘要或"无需修复"或"部分修复"} |

下一步：执行 `planned-development` 技能按任务开发。
```

---

## 约束

| # | 约束 | 说明 |
|---|------|------|
| 1 | 子 agent 调度 | 所有 Phase 必须通过 Task 工具调度子 agent（`subagent_type: "generalPurpose"`），Phase 1 使用 `model: "fast"`，Phase 2/3/4 继承父模型。编排层禁止执行变更检测/任务拆分/校验逻辑 |
| 2 | 上下文隔离 | 子 agent 间不传递执行结论，只传文件路径和参数 |
| 3 | 文件传递 | Phase 间信息仅通过约定路径的 markdown 文件传递 |
| 4 | 修复上限 | Phase 4 最多 2 轮，超过则终止并报告 |
| 5 | 不可跳过 | Phase 1→2→3 顺序执行，不可跳过任何阶段 |
| 6 | 只读合约 | 整个流程不修改任何合约或设计文档（API 合约 / DB Schema / 系统设计 / 业务规则，路径见 `shared/project-config.md`） |
| 7 | 不自动修复上游问题 | PRD/合约缺失属于上游问题，必须终止并提示用户 |
| 8 | 编排层不做业务逻辑 | 编排层只负责参数传递、文件存在性门控、流程控制，不分析变更内容、不拆分任务、不校验覆盖 |
