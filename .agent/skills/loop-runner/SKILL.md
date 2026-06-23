---
name: loop-runner
description: |
  Loop Engineering 的半自动循环执行器（the loop that prompts the agent）。
  读取 LOOP-STATE.json 的就绪任务批次，为每个任务开独立 worktree，派 maker 子代理实现、
  派 checker 子代理独立验证（maker≠checker），过 /goal 完成判据后合并回集成分支、
  沉淀 dev_context/defect-kb、更新状态进入人工 review 队列，再取下一批，直到无就绪任务。
  支持 backend 与 web 两个域。当用户提到"跑 loop"、"执行 loop"、"loop 开跑"、"按 loop 开发"、
  "run loop"、"start loop run" 时触发，也由 triage-discover / GitHub Actions cron 在定时/事件循环中调用。
domain: loop
dependencies:
  required:
    - skill: loop-state
      reason: 读写记忆脊柱，取就绪批次、流转任务状态
  optional:
    - skill: planned-development
      reason: backend 域单 Task 的 ①TDD→②场景测试→③Check→④收尾 流水线由其在 Loop/worktree 模式执行
    - skill: web-feature-dev-sop-skill
      reason: web 域单 Task 的实现链路
    - skill: web-test-validate-skill
      reason: web 域 checker 的测试覆盖完整性校验
    - skill: web-ui-fidelity-test-skill
      reason: web 域有设计稿引用时的视觉保真校验
    - skill: write-dev-context
      reason: 任务完成后强制沉淀关键决策（comprehension debt 防控）
    - skill: defect-knowledge-base
      reason: 命中坑时强制落缺陷卡，开工前 Auto-RAG 检索
inputs:
  - name: ITER_DIR
    required: false
  - name: MAX_PARALLEL
    required: false
outputs:
  - 合并到集成分支 loop/{ITER_NAME} 的代码 + 更新后的 LOOP-STATE.json + dev_context/defect-kb 记录
tags: [loop, 编排, worktree, maker-checker, 半自动, durable-state]
---

# Loop Runner — 半自动循环执行器

> **交互纪律**：本技能受 [`../shared/interaction-protocol.md`](../shared/interaction-protocol.md) 约束。批次确认、`/goal` 不通过的处置、人工 review/合并、`auto_merge` 切换等需要用户决策的节点，必须用 `AskQuestion` 询问并暂停，禁止隐含默认值。

Loop Engineering 的执行体。把人从"逐轮 prompt agent"中解放出来，改为"设计一个反复戳 agent 的循环"。一轮（tick）做的事：**发现就绪任务 → 隔离派活 → 交叉验证 → 过门禁 → 写回状态 → 取下一批**。人退居 review 闸口（review 带宽即并行天花板）。

## 循环总览

```
读 LOOP-STATE ──► read-ready 取就绪批次（≤ max_parallel）
      ▲                         │
      │                         ▼
      │              对批次内每个 Task（可并行）:
      │                ① 开 worktree（loop-state transition → doing）
      │                ② 派 maker 实现（域分发）
      │                ③ 派 checker 独立验证（maker≠checker）
      │                ④ /goal 门禁
      │                     ├─ 通过 → 合并集成分支 + 沉淀 + transition → review
      │                     └─ 不通过 → 回炉 backlog / 冲突则 blocked
      │                         │
      └─────── 还有就绪任务? ◀───┘
                   │ 否
                   ▼
            人工 review_queue → 合并集成分支到主干（auto_merge=false）→ 完成报告
```

## Step 0：初始化与上下文

1. 解析 `ITER_DIR`（用户传入 → `ai-docs/.active-iteration` → 否则提示先 `start-iteration`）
2. 通过 `loop-state`：若 `LOOP-STATE.json` 不存在 → `OP=init`；存在 → `OP=sync`（从 `task-overview.md` / `conflict.md` 增量同步，保留运行态）
3. 读取 `config.max_parallel`（用户传入 `MAX_PARALLEL` 时覆盖并写回）
4. 读取 `meta.md` 的基线版本 `BASE_SHA`；确保集成分支存在：
   ```bash
   git rev-parse --verify "loop/${ITER_NAME}" 2>/dev/null || git branch "loop/${ITER_NAME}" "${BASE_SHA}"
   ```
5. `loop-state OP=status` 展示当前快照，向用户确认开跑（哪些 Task、并行度、是否 `auto_merge`）

## Step 1：取就绪批次

调用 `loop-state OP=read-ready`：

- 返回 `status==backlog` 且 `depends_on` 全 `done` 的任务
- 批大小 = `max_parallel - 当前 doing 数`
- 同批内无共享文件交集（共享文件感知，见 planned-development）
- 若返回空且无 `doing` 任务 → 跳到 Step 4（收尾）

## Step 2：批次内逐 Task 隔离派活（可并行）

对批次内每个 Task，**通过 Task 工具调度子代理**（编排层自身禁止写代码）。同批 Task 各开独立 worktree，可并行推进。

### 2a. 开 worktree + 置 doing

```bash
WT_DIR=".worktrees/${ITER_NAME}/task-${NNN}"
git worktree add -b "task/${ITER_NAME}/${NNN}" "${WT_DIR}" "loop/${ITER_NAME}"
```
`loop-state OP=transition task=Task-{NNN} to=doing worktree=${WT_DIR} branch=task/${ITER_NAME}/${NNN}`

### 2b. 开工前 Auto-RAG（防重复踩坑）

调用 `defect-knowledge-base` 的 search，对 Task 标题/模块检索历史缺陷卡，把命中的修复策略作为 maker 的背景约束（命中即注入，零命中则跳过）。

### 2c. 域分发：maker（实现）

| domain | maker 执行体 | 调度方式 |
|--------|-------------|---------|
| `backend` | `planned-development`（Loop/worktree 模式，单 Task）→ 内部 ①`${TDD_AGENT}` ②`${DELIVER_TEST_AGENT}` | Task 工具调 `tdd-developer` / `write-deliver-test`，工作目录限定 `${WT_DIR}` |
| `web` | `web-feature-dev-sop-skill`（步骤 0 门禁 → TDD 实现 → 集成） | Task 工具调 `generalPurpose` 执行该 SOP，工作目录限定 `${WT_DIR}` |

maker prompt 严格使用模板，仅替换 worktree 内的 task 文件路径，**禁止预消化** task 内容（子代理自读）。

> backend 单 Task 的完整 ①②③④ 由 `planned-development`（Loop/worktree 基底）执行。web 域没有等价内层执行器，其单 Task 流水线（maker/checker/goal/收尾，与 backend 对称）见 [references/web-domain-pipeline.md](references/web-domain-pipeline.md)。

### 2d. 域分发：checker（独立验证，maker≠checker）

**强制**：checker 必须是与 maker 上下文隔离的**不同**子代理，独立读取 task、独立运行验证、独立判断，禁止自评。

| domain | checker 执行体 |
|--------|---------------|
| `backend` | `check-reviewer`（对比 task 变更项 ↔ 代码/单测/场景测试，跑 lint+pytest+冒烟，输出"可合并/不可合并"） |
| `web` | `web-test-validate-skill`（测试覆盖完整性，react loop ≤3）+ 有设计稿引用时 `web-ui-fidelity-test-skill`（视觉保真） |

## Step 3：/goal 门禁与落地

checker 完成后，编排层对照 [`../shared/project-config.md`](../shared/project-config.md) 中对应 `goal_ref` 的**完成判据逐条核对**：

### 通过（全部判据满足）

1. 在 worktree 提交任务分支，合并回集成分支并跑跨 Task 回归（见 planned-development ④ Worktree 基底），回收 worktree
2. `write-dev-context` 沉淀本 Task 关键决策（强制）
3. 命中坑/失败尝试 → `defect-knowledge-base` 落缺陷卡（强制）
4. `loop-state OP=transition task=Task-{NNN} to=review evidence=[命令+结果摘要]`（任务进入人工 review 队列）

### 不通过

- **质量缺陷**（测试失败 / Critical / 覆盖不足）→ 通过 Task 工具回调对应 maker 子代理修复（backend: tdd-developer/write-deliver-test；web: web-feature-dev-sop），最多 2 轮；2 轮仍不过 → `transition to=backlog` 并在报告中标注，回收/保留 worktree 由用户决定
- **权威源矛盾**（合约/PRD/跨 Task）→ 写 `conflict.md` 的 `CONFLICT-{NNN}` → `transition to=blocked blocker_ref=CONFLICT-{NNN}` → `AskQuestion` 等用户决策

> `/goal` 是**硬闸**：未全绿不得进入 `review`，更不得合并到主干。

## Step 4：人工 review 闸口与收尾

批次处理完后：

1. `loop-state OP=status` 展示 `review_queue`（已过 `/goal`、待人工合并的 Task）
2. `auto_merge == false`（默认）→ 用 `AskQuestion` 请用户 review 集成分支 `loop/${ITER_NAME}` 并决定：合并到主干 / 继续下一批 / 暂停
3. 用户确认合并的 Task → `transition to=done`（人推进），从 `review_queue` 移除
4. 若仍有就绪任务 → 回 Step 1 取下一批；否则输出完成报告

> 并行度与 review 带宽挂钩：`max_parallel` 是 review 能消化的上限。loop 越快越需要硬测试门禁 + 人工闸口，否则只会更快积累 comprehension debt。

## 完成报告

```
## Loop 运行完成 — {ITER_NAME}

集成分支: loop/{ITER_NAME}（基线 {BASE_SHA}）
本次处理批次数: K  |  并行上限: {max_parallel}

| Task | domain | maker | checker | /goal | 状态 | PR/沉淀 |
|------|--------|-------|---------|-------|------|---------|
| Task-001 | backend | ✅ | ✅ 0 Critical | ✅ 6/6 | done | dev_context✓ |
| Task-002 | web | ✅ | ⚠️ 1 轮修复 | ✅ 5/5 | review | 待合并 |
| Task-003 | backend | — | — | — | blocked | CONFLICT-001 |

待人工合并(review_queue): [...]
被阻塞(blocked): [... 指向 conflict.md]
沉淀: dev_context N 条 / defect-kb M 张
下一步: [继续下一批 / 处理 blocked / 全部完成]
```

## 硬性约束

| # | 约束 | 说明 |
|---|------|------|
| 1 | maker≠checker | 实现与验证必须是上下文隔离的不同子代理，禁止自评 |
| 2 | worktree 隔离 | 每个 Task 独立 worktree 派活，完成即合并+回收 |
| 3 | 并行受控 | 同时 `doing` 的 Task 数 ≤ `config.max_parallel`（review 带宽天花板） |
| 4 | /goal 硬闸 | 完成判据未全绿不得进 review_queue / 不得合并主干 |
| 5 | 人工合并闸口 | `auto_merge=false` 时合并到主干必须人工确认 |
| 6 | 强制沉淀 | 每个 done 任务必须 `write-dev-context`；命中坑必须 `defect-kb` 落卡 |
| 7 | 编排层禁写 | 所有实现/修复/测试经 Task 工具调子代理，编排层只读结果、控流程、写 LOOP-STATE |
| 8 | 状态落盘 | 每次状态变化经 `loop-state transition` 写 `LOOP-STATE.json`，支持中断恢复 |
| 9 | 冲突必记录 | 权威源矛盾写 conflict.md 并 blocked，等用户决策 |
