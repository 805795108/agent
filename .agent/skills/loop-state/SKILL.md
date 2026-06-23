---
name: loop-state
description: |
  Loop Engineering 的记忆脊柱（durable state spine）。统一管理 LOOP-STATE.json：
  loop 跨运行的唯一真相源，记录每个任务的生命周期状态（backlog/doing/review/done/blocked）、
  完成判据引用、worktree 归属、验证证据与下一步动作。
  提供初始化、从 task-overview.md / conflict.md 同步、状态流转、读取就绪批次等操作。
  当用户提到"初始化 loop 状态"、"同步 loop 状态"、"看 loop 进度"、"更新任务状态"、
  "loop state"、"读取就绪任务" 时触发，也由 loop-runner / triage-discover 在循环中自动调用。
domain: loop
dependencies:
  required: []
  optional:
    - skill: start-iteration
      reason: LOOP-STATE 绑定到一个迭代目录，迭代由 start-iteration 创建
    - skill: split-task
      reason: 任务列表从 split-task 产出的 task-overview.md 同步而来
inputs:
  - name: ITER_DIR
    required: false
  - name: OP
    required: false
outputs:
  - "{ITER_DIR}/LOOP-STATE.json"
tags: [loop, 状态机, 记忆脊柱, 编排, durable-state]
---

# Loop State — 记忆脊柱

Loop Engineering 的核心约定：**所有 loop 跨运行的状态都落盘在一个 JSON 文件里**，因为模型在两次运行之间会忘记一切（the agent forgets, the repo doesn't）。本技能定义 `LOOP-STATE.json` 的结构与读写协议，供 `loop-runner`、`triage-discover` 以及人工在循环中统一引用。

> 本技能只读写 `LOOP-STATE.json` 这一个状态文件，不修改任何源代码、合约或设计文档。

## 文件位置

每个迭代一个状态文件，路径固定为：

```
{ITER_DIR}/LOOP-STATE.json
```

其中 `{ITER_DIR}` 解析规则与其他服务端技能一致：

1. 用户显式传入 `ITER_DIR` → 使用该值
2. 否则读取 `ai-docs/.active-iteration` 内容 → 拼接为 `ai-docs/{内容}`
3. 文件不存在或为空 → 提示用户先运行 `start-iteration`

> 跨迭代/项目级的长期记忆（架构决策、踩坑）仍由 `dev_context/` 与 `defect-kb` 承担；LOOP-STATE 只持有**当前迭代的变动态状态**（什么做完了 / 什么在做 / 什么卡住了）。三者是引用关系，不重复存储。

## 状态机

```
        ┌──────────┐   派 maker+checker    ┌────────┐   /goal 通过   ┌────────┐   人工合并   ┌──────┐
        │ backlog  │ ───────────────────▶ │ doing  │ ────────────▶ │ review │ ──────────▶ │ done │
        └──────────┘                       └────────┘                └────────┘             └──────┘
             ▲                                  │                         │
             │   /goal 不通过(自动回炉)          │  发现权威源矛盾          │  review 打回
             └──────────────────────────────────┤◀────────┐              │
                                                 ▼         │              │
                                            ┌─────────┐    │              │
                                            │ blocked │◀───┴──────────────┘
                                            └─────────┘
                                       (写入 conflict.md，等人工决策后回到 backlog)
```

状态枚举：

| 状态 | 含义 | 谁负责推进 |
|------|------|-----------|
| `backlog` | 已识别、就绪可派活（依赖已满足） | triage-discover / split-task 同步入队 |
| `doing` | 已分配 worktree，maker/checker 执行中 | loop-runner |
| `review` | `/goal` 已通过，进入人工 review 队列待合并 | loop-runner 写入，人推进 |
| `done` | 已合并并完成 dev_context / defect-kb 沉淀 | 人/loop-runner |
| `blocked` | 权威源矛盾或依赖未就绪，已记录 conflict.md | 人工决策后回 backlog |

## LOOP-STATE.json 结构

```jsonc
{
  "iteration": "iter-001-backend-feature-dev",   // 迭代编号（与目录名一致）
  "base_sha": "300ee90",                          // 基线版本（来自 meta.md）
  "updated_at": "2026-06-22 11:40",               // 最近一次写入时间
  "config": {
    "max_parallel": 3,            // 并行上限（= review 带宽天花板，超出只入 backlog 不派活）
    "auto_merge": false           // 是否允许 loop 自动合并（默认 false，必须人工合并）
  },
  "tasks": [
    {
      "id": "Task-001",                           // 全局唯一任务号
      "domain": "backend",                        // backend | web（决定 maker/checker 与 /goal）
      "title": "用户模块",
      "source": "ai-docs/iter-001-.../tasks/task-001.md", // 任务规格文件（maker/checker 自行读取）
      "status": "backlog",                        // 状态机枚举
      "goal_ref": "backend",                      // 指向 project-config.md 中的 /goal 判据 key
      "depends_on": [],                           // 前置任务 id（拓扑依赖）
      "worktree": null,                           // 分配的 worktree 路径（doing 时填）
      "branch": null,                             // worktree 对应分支
      "evidence": [],                             // /goal 验证证据（命令 + 结果摘要）
      "blocker_ref": null,                        // 指向 conflict.md 中的 CONFLICT-{NNN}
      "pr": null,                                 // 关联 PR 号/URL（写回后填）
      "last_run": null,                           // 最近一次被 loop 处理的时间
      "next_action": "派 maker+checker"           // 人类可读的下一步
    }
  ],
  "review_queue": ["Task-002"],                    // status=review 的任务 id（人工合并队列）
  "log": [                                         // 追加式审计日志（每次状态流转一行）
    { "ts": "2026-06-22 11:40", "task": "Task-001", "from": "backlog", "to": "doing", "by": "loop-runner" }
  ]
}
```

## 操作（OP）

本技能按 `OP` 参数执行不同操作。所有写操作先读取现有文件、在内存中修改、再整体写回，并追加 `log` 条目与刷新 `updated_at`。

### OP = init

为当前迭代创建 `LOOP-STATE.json`（若已存在则不覆盖，改为提示用户用 `sync`）。

1. 解析 `ITER_DIR`，从 `{ITER_DIR}/meta.md` 读取迭代编号与基线版本
2. 写入空骨架：`tasks: []`、`review_queue: []`、`log: []`、默认 `config`
3. 若 `{ITER_DIR}/tasks/task-overview.md` 已存在，自动接着执行 `sync`

### OP = sync

从迭代产物同步任务清单（增量，不丢已有运行状态）：

1. 读取 `{ITER_DIR}/tasks/task-overview.md`，提取任务列表（id、title、所属模块、依赖拓扑、并行分组）
2. 对每个任务：
   - 新任务 → 以 `status: backlog` 追加，按模块推断 `domain`（落在 `backend/` 路径 → backend，落在 `frontend/` → web），`goal_ref` 取同 `domain`
   - 已存在任务 → 仅更新 `title` / `depends_on` / `source`，**保留 status / worktree / evidence / pr 等运行态字段**
3. 读取 `{ITER_DIR}/tasks/conflict.md`（若存在）：对每个**未决**的 `CONFLICT-{NNN}`，把其关联任务置为 `blocked` 并填 `blocker_ref`；已决策的冲突对应任务从 `blocked` 回到 `backlog`
4. 重算 `review_queue` = 所有 `status == review` 的任务 id

> domain 判定遵循 [triage.yml](../../../agent-demo/.github/workflows/triage.yml) 的 area 规则精神（路径前缀），与 CI 标签保持一致口径。

### OP = read-ready

返回"就绪可派活"的任务批次，供 loop-runner 消费：

1. 筛选 `status == backlog` 且 `depends_on` 全部为 `done` 的任务
2. 按 `task-overview.md` 的并行分组聚合为同一批，批大小不超过 `config.max_parallel` 减去当前 `doing` 数量
3. 同批内不得包含相互有共享文件冲突的任务（沿用 planned-development 的共享文件感知判断）
4. 输出批次任务清单（id + source + domain + goal_ref），**不改状态**（状态由 loop-runner 在真正派活时通过 `transition` 推进）

### OP = transition

推进单个任务状态：入参 `task`、`to`（目标状态）、可选 `worktree` / `branch` / `evidence` / `pr` / `blocker_ref`。

1. 校验流转合法性（见状态机；非法流转拒绝并提示）
2. 更新任务字段，追加 `log` 条目 `{ts, task, from, to, by}`
3. 若 `to == review` → 加入 `review_queue`；若 `to == done` 或离开 review → 从 `review_queue` 移除
4. 若 `to == blocked` → 要求 `blocker_ref` 非空（必须先写 conflict.md）

### OP = status（默认）

只读汇总，向用户输出当前 loop 快照：

```
## Loop 状态 — {iteration}（基线 {base_sha}）

并行上限: {max_parallel}  |  自动合并: {auto_merge}

| 状态 | 数量 | 任务 |
|------|------|------|
| backlog | N | Task-00x ... |
| doing | N | Task-00x(worktree) ... |
| review | N | Task-00x(PR #..) ... |
| blocked | N | Task-00x(CONFLICT-00x) ... |
| done | N | ... |

就绪可派活: {read-ready 结果}
待人工合并(review_queue): {...}
```

## 硬性约束

| # | 约束 | 说明 |
|---|------|------|
| 1 | 单一真相源 | 任务运行态只存 LOOP-STATE.json，不在别处重复维护；task-overview/conflict/dev_context 为引用 |
| 2 | 保留运行态 | `sync` 必须增量合并，绝不能用 task-overview 覆盖掉已有的 status/worktree/evidence/pr |
| 3 | 合法流转 | `transition` 必须遵守状态机，非法流转拒绝执行 |
| 4 | blocked 必有据 | 进入 blocked 必须有 `blocker_ref` 指向 conflict.md 的具体条目 |
| 5 | 不碰代码 | 本技能只读写状态文件，不修改源代码/合约/设计文档 |
| 6 | 追加日志 | 每次状态流转必须追加 `log`，便于中断恢复与审计 |
| 7 | 并行受控 | `read-ready` 返回的批次受 `max_parallel` 限制，并行度即 review 带宽天花板 |
