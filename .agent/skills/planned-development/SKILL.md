---
name: planned-development
description: |
  按计划批量执行开发任务的编排技能。读取 task-overview.md 中的任务列表和依赖拓扑，对每个任务按顺序执行三阶段流水线（TDD 开发 → 场景测试编写 → Check 审查），全部任务完成后执行一次交付测试验证。
  内置防冲突机制：逐 Task Git 检查点 + 即时回归 + 共享文件感知。
  当用户提到"按计划开发"、"批量执行任务"、"执行开发计划"、"run plan"、"execute tasks"、"按任务开发"、"跑任务"时触发。
domain: backend
dependencies:
  required: [split-task]
  optional: []
inputs:
  - name: ITER_DIR
    required: false
outputs:
  - 代码实现 + 单元/场景测试 + Check 审查报告
tags: [按计划开发, TDD, 任务执行, 交付测试, SOP, 服务端]
---

# 按计划开发

> **交互纪律**：本技能受 [`../shared/interaction-protocol.md`](../shared/interaction-protocol.md) 约束。所有需要用户决策的环节（执行计划确认、冲突决策、跳过失败 Task 与否、是否继续运行交付测试等）必须用 `AskQuestion` 询问并暂停执行，禁止使用隐含默认值。

读取 `task-overview.md`，按依赖拓扑排序后逐个执行每个 Task 的三阶段流水线（TDD → 场景测试 → Check 审查），全部完成后运行交付测试。

> **项目配置**：本技能依赖 `.agent/skills/shared/project-config.md` 中的命令/路径/子代理占位符。下文出现的子代理名（`tdd-developer` / `write-deliver-test` / `check-reviewer`）为默认值，对应配置项 `${TDD_AGENT}` / `${DELIVER_TEST_AGENT}` / `${CHECK_AGENT}`：若项目自定义了不同名称，应在调度子代理时按配置替换。命令占位符 `${UNIT_TEST_CMD}` / `${UNIT_TEST_CWD}` / `${DELIVER_TEST_CMD}` / `${DELIVER_TEST_REPORT_DIR}` 同样从配置读取；未配置项会按"默认行为"或"跳过并警告"处理（见各阶段说明）。

## 启动前置条件

### 迭代上下文解析

1. 若用户显式传入 `ITER_DIR` → 使用该值
2. 否则读取 `ai-docs/.active-iteration` 文件内容 → 拼接为 `ai-docs/{内容}`
3. 若文件不存在或为空 → 无迭代上下文，`task-overview.md` 路径必须由用户提供

有迭代上下文时：
- `task-overview.md` 默认路径为 `{ITER_DIR}/tasks/task-overview.md`
- `BASE_SHA` 从 `{ITER_DIR}/meta.md` 的 `基线版本` 字段读取
- `conflict.md` 路径为 `{ITER_DIR}/tasks/conflict.md`

**无迭代上下文且用户未提供 task-overview.md 路径时询问：**

> "请提供 task-overview.md 的路径（如 `ai-docs/iter-001-xxx/tasks/task-overview.md`）。"

## 冲突记录机制

开发过程中发现**权威源之间的决策矛盾**时，记录到 `{ITER_DIR}/tasks/conflict.md`（与 `task-overview.md` 同目录）并暂停询问用户。

**什么算冲突（需记录）**：两个权威源对同一事项给出了不兼容的结论，AI 无法判断谁对。判断时可参照 `prd-changes.md`（若已读取）中的需求意图辅助判定是否为真冲突。
- 例：task 文件要求返回 `200`，合约定义为 `201`
- 例：Task A 和 Task B 对同一字段定义互斥行为
- 例：PRD 描述与 task 规格存在无法调和的歧义

**什么不算冲突（直接解决）**：
- 实现 bug（字段漏写、逻辑分支遗漏） → 就地修复
- 表述差异但意图一致 → 按上下文理解执行
- 明显可推导的缺省（task 未写但合约/PRD 有唯一答案） → 按权威源补全

**conflict.md 格式：**

```markdown
## CONFLICT-{NNN}
- **任务**: Task-{NNN}: [描述]
- **矛盾**: [A 源说 X] vs [B 源说 Y]，引用文件路径
- **用户决策**: [留空]
```

**规则**：编号全局递增，发现冲突立即追加（不覆盖）。冲突未决策前暂停当前 Task，等用户指示后继续。

## 工作流程

### 阶段一：解析任务总览 & 记录基线版本

1. **获取 Git 基线版本**：
   - 有迭代上下文时：从 `{ITER_DIR}/meta.md` 读取 `基线版本` 字段作为 `BASE_SHA`
   - 无迭代上下文时：使用当前 HEAD 作为基线
   ```bash
   # 有迭代上下文时从 meta.md 读取；无迭代上下文时：
   BASE_SHA=$(git rev-parse HEAD)
   ```
   将 `BASE_SHA` 保存为全局变量，后续阶段二的 Check 审查和场景测试子代理均需使用。

2. 完整阅读 `task-overview.md`
3. 若 `{ITER_DIR}/prd-changes.md` 存在，读取并记录 PRD 需求变更清单，供后续冲突判定时参照 PRD 意图
4. 提取以下信息：
   - **任务列表**：每个 Task 的编号、文件名、描述、所属模块
   - **依赖拓扑**：Task 间的依赖关系，用于确定执行顺序
   - **任务目录**：task 文件所在目录（从 overview 文件路径推导）
4. 生成执行计划并展示给用户确认

**执行计划格式：**

```
## 执行计划

任务总览: [task-overview.md 路径]
任务总数: N 个
任务目录: [目录路径]
Git 基线: [BASE_SHA 短哈希]

### 执行顺序（按依赖拓扑排序）

1. [ ] Task 001: [描述] → TDD → write-deliver-test → Check → 检查点
2. [ ] Task 002: [描述] → TDD → write-deliver-test → Check → 检查点
3. [ ] Task 010: [描述]（依赖 Task 001, 002）→ TDD → write-deliver-test → Check → 检查点
   ...

### 收尾
- [ ] 全量交付测试验证
```

**等待用户确认后再执行。** 用户可以：
- 调整执行顺序
- 跳过某些 Task
- 只执行部分 Task（如 "先做 task-001 到 task-003"）

### 阶段一-B：执行基底选择（单分支 vs Worktree 隔离）

本技能支持两种执行基底，**互斥**，在阶段一确认执行计划时一并确认：

| 基底 | 触发条件 | 隔离粒度 | 并行 | ④ 收尾机制 |
|------|---------|---------|------|-----------|
| **单分支检查点**（默认/独立调用） | 用户未启用 Loop 模式 | 当前分支串行 | 否 | `git commit` 检查点 |
| **Worktree 隔离**（Loop 模式） | 由 `loop-runner` 调用，或用户显式要求"并行/worktree/loop 模式"，或迭代目录存在 `LOOP-STATE.json` | 每 Task 独立 `git worktree` | 是（受 `max_parallel` 限制） | worktree 合并回集成分支 |

> 两种基底的 ①②③ 三阶段流水线**完全一致**，只有"代码在哪个 checkout 上跑"和"④ 如何落地变更"不同。下文凡标注「Loop 模式」的内容仅在 Worktree 隔离基底下生效。

#### Worktree 隔离基底（Loop 模式）

**核心原则**：每个 Task（或同一并行分组的每个 Task）在**独立的 git worktree** 中执行，maker 与 checker 子代理都在该 worktree 的 checkout 上工作，彼此不踩文件。这是 Loop Engineering "Worktrees so two agents working in parallel don't step on each other" 的落地。

**集成分支约定**：所有 Task 的 worktree 从 `BASE_SHA` 派生，完成后合并回**集成分支**（默认 `loop/{ITER_NAME}`；若由 loop-runner 传入则用其指定分支）。集成分支最终由人工 review 后并入主干。

**每个 Task 开工前**（替代单分支模式的 `TASK_START_SHA` 记录）：

```bash
# 集成分支只创建一次（首个 Task 前）
git rev-parse --verify "loop/${ITER_NAME}" 2>/dev/null || git branch "loop/${ITER_NAME}" "${BASE_SHA}"

# 每个 Task 一个 worktree + 任务分支，从集成分支派生
WT_DIR=".worktrees/${ITER_NAME}/task-${NNN}"
git worktree add -b "task/${ITER_NAME}/${NNN}" "${WT_DIR}" "loop/${ITER_NAME}"
```

> 子代理调度时，在 prompt 的路径变量中使用 worktree 内的 task 文件路径与工作目录，使 maker/checker 的所有读写都发生在 `${WT_DIR}` 内（`isolation: worktree` 的等价落地）。`${UNIT_TEST_CWD}` 等命令需相对 `${WT_DIR}` 解析。

**并行批次**：`task-overview.md` 已给出并行分组。同一分组内、无共享文件交集的 Task 可**同时**各开一个 worktree 并行跑 ①②③，并行度上限 = `LOOP-STATE.json` 的 `config.max_parallel`（默认 3）。跨分组仍按依赖拓扑串行。编排层为每个并行 Task 维护独立的 `{WT_DIR, branch, start_sha}` 记录。

**LOOP-STATE 联动**：进入 Loop 模式时，每次状态变化通过 `loop-state` 技能的 `transition` 操作落盘：
- 开 worktree 派活 → `transition task=Task-{NNN} to=doing worktree={WT_DIR} branch=...`
- ③ 通过且 ④ 合并完成 → `transition task=Task-{NNN} to=review evidence=...`（证据为 `/goal` 验证命令与结果）
- 发现权威源矛盾 → 写 conflict.md 后 `transition to=blocked blocker_ref=CONFLICT-{NNN}`

### 阶段二：逐 Task 执行三阶段流水线

对每个 Task，按严格顺序执行三个**独立**子代理，完成后执行收尾保护：

```
┌──────────────────────────────────────────────────────────────────┐
│  Task-{NNN}                                                      │
│                                                                  │
│  ① TDD 开发  ──→  ② 场景测试  ──→  ③ Check 审查  ──→  ④ 收尾   │
│  (tdd-developer)  (write-deliver-test) (check-reviewer)  (编排层) │
│       ↑                  ↑                    │         ├ commit  │
│       │             Bug回调①修复          发现问题？     ├ 变更记录 │
│       │                                  No → ④        └ 回归    │
│       │                                  Yes                     │
│       │                                   ↓                      │
│       └──── 子代理修复回调 ←── 子代理修复(≤2轮) → 验证 → 重新③    │
│                                                                  │
│  前一阶段通过后才进入下一阶段                                       │
│  各子代理独立获取证据、独立判断（上下文隔离）                        │
└──────────────────────────────────────────────────────────────────┘
```

> **上下文隔离原则**：子代理之间不传递执行结论（通过/失败/发现的问题）。每个子代理独立读取 task 文件、独立运行验证、独立得出判断。编排层只传递 task 文件路径和 BASE_SHA。**唯一例外**：当前 Task 与已完成的前序 Task 存在共享文件时，编排层可将前序 Task 的**变更文件清单**（纯路径列表，不含结论）注入 ① TDD 的 prompt，使子代理修改共享文件时主动避免覆盖。

> **顺序设计理由**：先写场景测试再做 Check 审查，使 Check 能够同时审查实现代码、单元测试和场景测试三部分，一次性发现所有质量问题，避免审查后再补测试导致的二次审查。

> **调度机制（强制）**：所有子代理**必须通过 Task 工具**调度（`subagent_type` 参数指定代理类型）。编排层（主 Agent）自身**禁止执行开发、测试编写或代码修复**，只负责解析子代理返回结果、分类处置和控制流程。违反此规则会导致上下文污染和质量失控。

#### ① TDD 开发（tdd-developer 子代理）

**使用 Task 工具**调用子代理（`subagent_type: "tdd-developer"`）。**prompt 必须原样使用以下模板**（仅替换路径变量），**禁止**追加 task 文件内容摘要、关键步骤、字段定义、注意事项等预消化信息——子代理会自行读取 task 文件：

```
用 TDD 方式开发 {task_dir}/task-{NNN}.md

注意：不要自行创建 git commit，只负责开发和确保测试通过。

完成后请额外返回：
1. 所有修改的文件清单（路径列表）
2. 是否发现权威源之间的矛盾（冲突描述，无则说"无"）
```

**共享文件感知注入**：若本 Task 的预期变更文件与前序 Task 的实际变更文件有交集（从 ④ 记录的变更清单中查询），在 prompt 末尾追加（这是条件性追加，不是预消化）：

```
⚠️ 以下文件已被前序 Task 变更，修改时先阅读当前状态，追加而非覆盖：
- {file_a}（被 Task-001 修改）
- {file_b}（被 Task-001 修改）
修改后运行 ${UNIT_TEST_CMD} 确认未破坏前序变更。
```

> 占位符说明：`${UNIT_TEST_CMD}` 来自 `shared/project-config.md`；若未配置则改为提示子代理"运行项目单元测试"，由子代理自行选择命令。

**通过标准（常规 Task）：**
- 全量测试通过（零失败）
- 变更来源全部实现
- Spec Compliance Review 全部通过

**通过标准（清理型 Task — 含"清理操作"章节或 `TC-` 编号）：**
- 全量测试通过（零失败）
- 清理操作全部完成
- 已移除逻辑的测试已同步移除/修改；仍存在逻辑的测试未被误删
- **不新增测试用例**

**未通过处理：**
- 若测试失败 → 修复后重新验证
- 若有遗漏 → 补充实现后重新验证
- **若发现权威源矛盾** → 记录到 `conflict.md` → 暂停等用户决策

#### ② 场景测试编写（write-deliver-test 子代理）

TDD 完成后，**使用 Task 工具**调用子代理（`subagent_type: "write-deliver-test"`）。**prompt 必须原样使用以下模板**（仅替换路径/SHA 变量），**禁止**追加 task 文件内容摘要：

```
帮我写场景测试 {task_dir}/task-{NNN}.md，基线版本: {BASE_SHA}
```

**通过标准（常规 Task）：**
- 变更项覆盖度 100%（不涉及接口表现的可跳过）
- 所有接口都有 Contract 测试
- 写接口有 Side-effect 测试

**通过标准（清理型 Task）：**
- 已移除逻辑的场景测试已同步清理（移除整脚本或删除相关断言）
- 仍存在逻辑的场景测试保持完好
- **不新增**任何场景测试脚本

**运行时失败处理 — 快速失败回调：**

场景测试编写过程中如发现实现 bug（接口返回非预期状态码或字段缺失），不等到 Check 阶段才暴露：

```
场景测试运行失败（实现 bug）→ write-deliver-test 子代理输出失败报告:
  ├─ 明确失败的 Endpoint、预期 vs 实际响应
  └─ 编排层通过 Task 工具调用 tdd-developer 子代理修复业务代码
      → ${TDD_AGENT} 子代理内部执行 ${UNIT_TEST_CMD} 验证修复无回归
      → 编排层重新通过 Task 工具调用 ${DELIVER_TEST_AGENT} 子代理运行失败的场景测试
      → 继续完成剩余场景测试编写
```

> **回调范围限制**：仅修复场景测试暴露的实现 bug，不扩大开发范围。回调修复必须通过 Task 工具调用 tdd-developer 子代理执行，编排层禁止直接改代码。若问题涉及合约定义冲突或方案矛盾，记录到 `conflict.md` 后暂停询问用户。

#### ③ Check 审查（check-reviewer 子代理）

场景测试编写完成后，**使用 Task 工具**调用子代理（`subagent_type: "check-reviewer"`）。**prompt 必须原样使用以下模板**（仅替换路径/SHA 变量），**禁止**追加 task 文件内容摘要：

```
帮我 check {task_dir}/task-{NNN}.md 的实现，基线版本: {BASE_SHA}
```

> **审查范围**：Check 不仅审查业务实现代码，还同时审查 TDD 阶段产出的单元测试和场景测试阶段产出的 Deliver-Test 测试脚本，确保代码 + 单测 + 场景测试三者的质量和一致性。

**通过标准：**
- 零 Critical 问题
- 零 Important 问题（或用户确认可接受）
- 变更项覆盖率 100%
- 合约一致性全部通过
- 单测质量达标（覆盖核心分支、断言有效）
- 场景测试质量达标（覆盖全部接口表现、断言精确）

**未通过处理 — 失败修复闭环（最多 2 轮）：**

```
Check 发现问题 → 编排层分类处置（编排层自身禁止改代码）:
  ├─ Critical（代码/测试缺陷）
  │   ├─ 业务代码/单测缺陷 → Task 工具调用 tdd-developer 子代理修复
  │   └─ 场景测试脚本缺陷 → Task 工具调用 write-deliver-test 子代理修复
  │   → 按修复范围执行验证（见下表）→ 重新调用 Check
  ├─ Important → 展示给用户 → 用户决定修复/接受
  │   ├─ 决定修复 → 同 Critical 修复流程（通过子代理执行）
  │   └─ 决定接受 → 记录为已知风险，流水线完成
  ├─ 方案冲突（合约/PRD/跨Task矛盾）→ 记录到 conflict.md → 暂停等用户决策
  └─ Minor → 记录，流水线完成
```

**修复后验证范围（按修复内容分级）：**

| 修复内容 | 验证动作 |
|---------|---------|
| 仅改场景/E2E 测试脚本 | 脚本语法检查（如 `bash -n` / `tsc --noEmit` / 框架自带 dry-run） |
| 改了单元测试 | `${UNIT_TEST_CMD}` |
| 改了业务代码（影响单个接口） | `${UNIT_TEST_CMD}` + 重跑关联场景测试 |
| 改了业务代码（影响多个接口/模块） | `${UNIT_TEST_CMD}` + 全量 `${DELIVER_TEST_CMD}` |

**修复轮次上限：2 轮**

```
第 1 轮: Check 不通过 → 调用子代理修复（按缺陷类型选 tdd-developer 或 write-deliver-test）→ 验证 → 重新 Check
第 2 轮: 仍不通过 → 再调用子代理修复 → 验证 → 重新 Check
超过 2 轮仍不通过 → 暂停，展示所有残留问题给用户:
  a) 用户手动介入修复 → 重新 Check（不计入自动轮次）
  b) 标记为已知风险，继续下一个 Task
  c) 终止整个计划
```

#### ④ 收尾保护（编排层执行，每个 Task 三阶段通过后）

每个 Task 的 ①②③ 全部通过后，编排层在进入下一个 Task 前执行。**按执行基底分两种落地**：

**单分支检查点基底（默认）：**

```bash
# A. 记录变更文件清单（存入编排层内存，供后续 Task 的共享文件感知查询）
git diff --name-only {TASK_START_SHA}..HEAD

# B. Git 检查点
git add -A && git commit -m "checkpoint: Task-{NNN} 完成 — [Task 描述]"

# C. 即时回归验证（${UNIT_TEST_CWD} / ${UNIT_TEST_CMD} 见 shared/project-config.md）
cd ${UNIT_TEST_CWD} && ${UNIT_TEST_CMD}
```

**Worktree 隔离基底（Loop 模式）：**

```bash
# A. 在 worktree 内记录变更清单 + 提交任务分支
cd ${WT_DIR}
git diff --name-only {TASK_START_SHA}..HEAD          # start_sha = 开工时集成分支 HEAD
git add -A && git commit -m "Task-${NNN} 完成 — [Task 描述]"

# B. 在 worktree 内先跑即时回归，确保自身绿
cd ${WT_DIR}/${UNIT_TEST_CWD#agent-demo/} && ${UNIT_TEST_CMD}   # 路径相对 worktree 解析

# C. 合并回集成分支（在主工作树执行，--no-ff 保留 Task 边界）
cd <主工作树根>
git merge --no-ff "task/${ITER_NAME}/${NNN}" -m "merge: Task-${NNN}"

# D. 合并后跨 Task 回归（集成分支上跑全量单测）
cd ${UNIT_TEST_CWD} && ${UNIT_TEST_CMD}

# E. 回收 worktree（清理自身 checkout）
git worktree remove "${WT_DIR}"
```

> 合并冲突按"共享文件感知"处理：冲突文件必然是前序 Task 已改的共享文件，调用 ${TDD_AGENT} 在集成分支上消解冲突并重跑回归，禁止编排层手动改代码。回收 worktree 后通过 `loop-state transition to=review` 落盘。

> 若 `${UNIT_TEST_CMD}` 未配置，跳过回归步并在汇报中标注"未执行即时回归（缺少单测命令）"，建议补全配置。

**回归通过** → 单分支模式更新 `TASK_START_SHA = HEAD`；Loop 模式更新该 Task 的集成分支基点，进入下一个 Task（或并行批次的下一批）。

**回归失败** → 根据失败测试归属定位：
- 属于当前 Task → 调用 ${TDD_AGENT} 修复 → 重跑 `${UNIT_TEST_CMD}`
- 属于前序 Task（跨 Task 回归） → 对比变更清单找交集文件 → 调用 ${TDD_AGENT} 修复（prompt 注明"不得破坏当前 Task 的功能"） → 重跑
- 修复超 2 轮仍失败 → `git revert` 回退到检查点前 → 记录到 `conflict.md` → 暂停询问用户

---

### 阶段三：全量交付测试（跨 Task 回归验证）

所有 Task 完成后，执行全量交付测试，验证多个 Task 的代码组合后无回归。

> **`${DELIVER_TEST_CMD}` 应为自包含脚本**：理想情况下自动完成依赖准备（基础设施启动、编译打包、服务拉起）→ 执行全部场景/E2E 测试 → 生成报告 → 清理。编排层**直接运行该命令**，禁止手动检查服务状态或自行启动服务。
>
> 若 `${DELIVER_TEST_CMD}` 未配置，本阶段跳过并在汇报中标注"未执行全量交付测试"。

```bash
# 命令耗时通常 5-10 分钟，必须后台运行（block_until_ms: 0）并轮询终端输出
${DELIVER_TEST_CMD}
```

测试完成后结果报告位于 `${DELIVER_TEST_REPORT_DIR}` 下（参见项目配置）。

**验证点：**
- 所有场景/E2E 测试通过
- 无跨 Task 回归（Task B 的变更未破坏 Task A 的测试）

**失败定位流程：**
1. 根据失败的测试名 → 定位到对应 Task
2. 用 `git log {BASE_SHA}..HEAD --oneline` 查看变更历史
3. 通过 Task 工具调用对应子代理修复（业务代码/单测 → ${TDD_AGENT}，场景/E2E 测试 → ${DELIVER_TEST_AGENT}）→ 重新运行失败的用例（无需全量重跑）
4. 修复确认后再跑一次全量 `${DELIVER_TEST_CMD}` 确保无回归

### 阶段三-B：to-clean 完成标记（可选）

若迭代目录下存在 `{ITER_DIR}/to-clean.md` 且本轮执行了"文档清理 Task"：

1. 读取 `to-clean.md`
2. 对照已完成的清理 Task 的变更来源，将对应的待清理项从"待清理"表移入"已完成"表
3. 若所有待清理项均已完成，在文件顶部追加 `> ✅ 全部清理完成 — {日期}`

### 阶段四：输出总结报告

```
## 开发计划执行完成

任务总览: [路径]
Git 基线: [BASE_SHA]
执行时间: [开始时间] → [结束时间]

### 任务执行结果

| # | Task | TDD | 场景测试 | Check | ④ 回归 | 状态 |
|---|------|-----|---------|-------|-------|------|
| 1 | Task 001: [描述] | ✅ N 个行为 | ✅ N 个断言 | ✅ 0 Critical | ✅ | 完成 |
| 2 | Task 002: [描述] | ✅ N 个行为 | ✅ N 个断言 | ⚠️ 1 Minor | ⚠️ 修复1轮 | 完成 |
| ... |

### 交付测试结果

- 场景脚本总数: N 个
- 通过: N 个
- 失败: N 个
- 断言总数: N 个

### 方案冲突记录

- 冲突总数: N 个
- 已决策: N 个
- 待决策: N 个
- 详见: [{plan_dir}/conflict.md]

### 文档清理结果

- to-clean 总项数: N 项
- 已完成: N 项
- 未完成: N 项（列出原因）

### 遗留问题

[如有 Minor 问题、已知限制、回退的 Task 或未决策的冲突，列出]
```

## 执行规则

- **串行 / 并行**：
  - 单分支基底 → **严格串行**，一个 Task 的 ①②③④ 全部完成后再开始下一个。
  - Worktree 隔离基底（Loop 模式）→ 同一并行分组内、无共享文件交集的 Task 可**并行**（各自独立 worktree），并行度 ≤ `config.max_parallel`；跨分组按依赖拓扑串行。每个并行 Task 仍各自完整走 ①②③④。
- 每个 Task 完成一个阶段后立即更新 todo 状态（精确到阶段级）；Loop 模式同时通过 `loop-state transition` 落盘到 `LOOP-STATE.json`
- 若某个 Task 阻塞（如依赖未就绪），跳过并标记，继续执行下一个 Task
- **编排层内存**：维护每个 Task 的 `{start_sha, checkpoint_sha/branch, worktree, modified_files}` 记录，用于共享文件感知注入（① prompt）、回归/合并冲突定位（④）和总结报告

## 任务状态机

每个 Task 的 todo 采用**阶段级状态**，精确追踪到子阶段：

```
pending → tdd_in_progress → tdd_done → test_in_progress → test_done → check_in_progress → guard_phase → completed
                 ↓                 ↑          ↓                              ↓                   ↓
              tdd_failed           │    test_fix_pending               check_fixing(N)     regression_failed
                 ↓                 │     (回调①修复)                        ↓                   ↓
          conflict_blocked         └──────┘                    N≤2 → 验证 → check_in_progress  定位修复 → guard_phase
          (方案冲突暂停)                                        N>2 → check_escalated          超限 → reverted(已回滚)

任何阶段均可进入 → conflict_blocked（发现方案冲突）→ 用户决策后恢复到冲突前阶段
```

**修复/保护相关状态说明：**

| 状态 | 含义 |
|------|------|
| `test_fix_pending` | 场景测试发现实现 bug，等待回调 tdd-developer 修复 |
| `check_fixing(N)` | Check 发现问题，正在执行第 N 轮修复（N=1 或 2） |
| `check_escalated` | 超过 2 轮自动修复仍未通过，已上报用户决策 |
| `guard_phase` | ④ 收尾保护执行中（Git 检查点 + 即时回归） |
| `regression_failed` | ④ 即时回归发现跨 Task 回归，正在定位修复 |
| `reverted` | 回归修复超限，已 git revert 回退，等待用户决策 |
| `conflict_blocked` | 发现权威源矛盾，已记录到 conflict.md，等待用户决策 |

**todo 命名规范：** `Task-{NNN}: [描述] — [{阶段状态}]`

示例：
```
- [x] Task 001: 用户模块 — [completed]
- [ ] Task 002: 订单模块 — [test_in_progress]
- [ ] Task 003: 评论模块 — [pending]
```

## 中断与恢复

如果执行过程中被中断：
1. 检查 todo 列表中每个 Task 的**阶段级状态**；Loop 模式下优先读取 `LOOP-STATE.json`（`loop-state` OP=status）作为权威恢复源
2. 对已完成的 Task，用 Git 检查点恢复变更文件清单（`git diff --name-only` 对比检查点 SHA）；Loop 模式下用 `git worktree list` 找出残留 worktree，对照 LOOP-STATE 中 `status==doing` 的任务判断是否需要清理或续跑
3. 从上次未完成的**阶段**继续（如 `tdd_done` → 从 ② 场景测试开始，`test_done` → 从 ③ Check 开始，`guard_phase` → 重新执行 ④ 收尾保护）
4. 已完成的阶段不重复执行

## 硬性约束

| 约束 | 说明 |
|------|------|
| **严格顺序** | 每个 Task 必须 ①→②→③→④ 顺序执行，不可跳过或调换（并行批次中每个 Task 各自遵守此顺序） |
| **门控通过** | 前一阶段未通过不能进入下一阶段 |
| **Worktree 隔离** | Loop 模式下每个 Task 在独立 `git worktree` 执行，maker/checker 都在该 checkout 工作；完成后合并回集成分支并回收 worktree，禁止多个 Task 共用同一 checkout |
| **并行受控** | 并行度 ≤ `LOOP-STATE.json` 的 `config.max_parallel`（即 review 带宽天花板），且同批 Task 无共享文件交集 |
| **状态落盘** | Loop 模式下每次状态流转必须经 `loop-state transition` 写入 `LOOP-STATE.json`，便于中断恢复 |
| **编排层禁写** | 编排层（主 Agent）**禁止直接修改**源代码、单元测试或场景测试脚本。所有开发和修复必须通过 Task 工具调用子代理（tdd-developer / write-deliver-test）执行。编排层只负责读取结果、分类处置和流程控制 |
| **Task 工具调度** | 所有子代理调用**必须使用 Task 工具**并指定 `subagent_type`（tdd-developer / write-deliver-test / check-reviewer），不可用其他方式替代 |
| **上下文隔离** | 子代理之间不传递执行结论，保持独立判断。唯一例外：可传递前序 Task 的变更文件清单（纯路径列表） |
| **检查点必做** | 每个 Task 通过后必须执行 ④ 收尾保护（Git commit + 即时回归），不可跳过 |
| **回归必过** | ④ 回归失败必须定位修复后才能继续；修复超 2 轮 → git revert 回退 + 记录 conflict.md |
| **用户确认** | 执行计划必须用户确认，Check 的 Important 问题必须用户决策 |
| **冲突必记录** | 权威源之间的决策矛盾必须写入 `conflict.md` 并暂停；表述差异、可推导缺省、实现 bug 不算冲突，直接解决 |
| **中文提交** | 所有 git commit message 使用中文 |
| **prompt 不膨胀** | 子代理 prompt 严格使用模板原文，禁止追加 task 文件的摘要、步骤、字段等预消化内容。子代理内置 task 解析能力，预消化会引入偏见、丢失细节、浪费 token |
