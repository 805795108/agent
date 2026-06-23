---
name: triage-discover
description: |
  Loop Engineering 的"发现任务"大脑（阶段 3，全自动循环入口）。定时（或事件）扫描
  GitHub issue / CI 失败 / 开放 PR / LOOP-STATE，按优先级与项目 skills 判断本轮该做什么，
  把决策写入 LOOP-STATE 的 backlog，再调度 loop-runner 执行并写回 PR/ticket/状态，
  次日读 LOOP-STATE 续跑。由 GitHub Actions cron 定时触发，也可在 IDE 会话中手动调用。
  当用户提到"发现任务"、"扫一遍待办"、"loop 巡检"、"每日 triage"、"discover work"、
  "run daily loop" 时触发。
domain: loop
dependencies:
  required:
    - skill: loop-state
      reason: 把发现的任务写入 backlog，读取 blocked/review 现状
  optional:
    - skill: loop-runner
      reason: 决策后调度执行就绪批次
    - skill: create-bug-issue
      reason: 把发现但未登记的问题落为 issue 入库
    - skill: defect-knowledge-base
      reason: 决策时参考历史缺陷热度，规避高频坑
inputs:
  - name: ITER_DIR
    required: false
  - name: DRY_RUN
    required: false
outputs:
  - 更新后的 LOOP-STATE.json（新增 backlog 项）+ 调度结果 + 写回的 PR/issue 评论
tags: [loop, triage, 发现任务, 定时, 全自动, automation]
---

# Triage Discover — 发现任务大脑

Loop Engineering 阶段 3 的入口：把"人每天来看一眼有什么要做"换成"系统每天自己看一眼并派活"。一次 tick 做的事：**扫描各信号源 → 按优先级决策 → 写入 backlog → 调度 loop-runner → 写回 → 留状态给下一轮**。

> 角色边界：本技能是**决策与编排**层，不写业务代码。所有实现交给 loop-runner → 子代理。本技能只读信号、写 LOOP-STATE、调度、写回评论。

## 触发方式

| 方式 | 适用 | 配置 |
|------|------|------|
| GitHub Actions cron | 团队级、每工作日早晨自动跑 | 见 [references/automation-setup.md](references/automation-setup.md) |
| IDE 会话手动触发 | 个人随时巡检 | 在 Qoder 中说"执行 triage-discover"（详见 automation-setup.md） |
| GitHub Action（事件） | 与阶段 2 的 loop-autofix.yml 互补，处理 issue/CI | 已有 `loop-autofix.yml`；本技能聚焦定时全量巡检 |
| 手动 | 随时人工触发一轮 | 直接调用本技能 |

## 执行流程

### Step 0：上下文

1. 解析 `ITER_DIR`（用户传入 → `.active-iteration` → 否则提示先 `start-iteration`）
2. `loop-state OP=status` 读取当前快照（backlog/doing/review/blocked/done、`config.max_parallel`）
3. `DRY_RUN=true` 时只输出决策不写状态、不调度（供巡检预览）

### Step 1：扫描信号源（只读）

并行收集，全部走只读 API / 命令：

| 信号源 | 采集方式 | 关注点 |
|--------|---------|--------|
| 新/开放 issue | `gh issue list --state open --json number,title,labels,createdAt` | `bug`/`enhancement`、`needs-triage`、`P0/P1`、未关联 PR 的 |
| CI 失败 | `gh run list --status failure --json name,headBranch,conclusion,url --limit 20` | main 或活跃分支上的失败、未被 loop-autofix 处理的 |
| 开放 PR | `gh pr list --state open --json number,title,labels,isDraft,statusCheckRollup` | `reviewing` 停滞、CI 红、draft 待补、合并冲突 |
| LOOP-STATE | `loop-state OP=status` | `blocked`（等决策）、`review`（等合并）、`backlog`（依赖是否已就绪） |

### Step 2：决策（按优先级排序）

对收集到的候选项排优先级，规则（高 → 低）：

1. **P0/安全/数据风险** issue 或 main 上的 CI 失败 —— 最高
2. `blocked` 中已被用户决策的冲突 —— 解除阻塞回 backlog
3. `review` 队列积压 —— 提醒人工合并（不自动合并）
4. `bug` issue（未关联修复 PR）—— 入 backlog 或交由阶段 2 的 loop-autofix
5. 当前迭代 `backlog` 中依赖已满足的任务 —— 派活
6. `enhancement` / 技术债 —— 低优先，容量有余才纳入

> 决策时参考 `defect-knowledge-base stats` 的热度：高频坑相关改动优先附上对应缺陷卡作为约束。容量受 `config.max_parallel` 限制——**超出 review 带宽的候选只入 backlog，不派活**（宁可积压也不超发）。

### Step 3：写入 backlog（经 loop-state）

对决定本轮处理的候选项：

- 已是当前迭代任务 → 确保 `status=backlog` 且依赖标注正确
- 是新 issue/CI 失败但无对应任务 → 用 `create-bug-issue` 登记（若尚无 issue），并在 LOOP-STATE 追加一个任务项（id 接续、`domain` 按受影响路径判定、`source` 指向 issue/复现说明、`goal_ref` 同 domain）
- `DRY_RUN` 时仅打印将要写入的项

### Step 4：调度 loop-runner

- 调用 `loop-runner`（传入 `ITER_DIR`），由它 `read-ready` 取就绪批次并执行 ①派活 ②交叉验证 ③/goal ④写回
- 全自动模式下 `config.auto_merge` 仍默认 `false`：loop-runner 把通过 /goal 的任务停在 `review`，等人工合并
- 阶段 2 的 `loop-autofix.yml` 已覆盖"CI/issue → draft PR"，本技能不重复派发同一目标（去重：同分支/同 issue 已有 autofix PR 则跳过）

### Step 5：写回与留痕

- 在处理的 issue/PR 上用 `gh` 评论本轮动作（"已纳入 loop backlog / 已起草 PR #x / 已标记 blocked 等决策"）
- `loop-state` 已在各流转点落盘；本技能额外在 LOOP-STATE 的 `log` 追加一条 tick 摘要
- 输出本轮巡检报告：

```
## Loop 巡检报告 — {date}

信号: issue {N} 开放 / CI 失败 {M} / 开放 PR {K} / backlog {B} / blocked {X} / review 待合并 {R}

本轮决策:
| 优先级 | 来源 | 动作 | 目标 |
|--------|------|------|------|
| P0 | issue #12 | 入 backlog + 派活 | Task-007 |
| - | CI 失败 feat-x | 交由 loop-autofix | PR #18(draft) |
| - | review 积压 | 提醒人工合并 | Task-002 |

容量: doing {d}/{max_parallel}  |  超发拦截: {未派活的候选数}
下一轮(次日)将续处理: {...}
人工待办: 合并 review_queue {R} 项 / 决策 blocked {X} 项
```

## 硬性约束

| # | 约束 | 说明 |
|---|------|------|
| 1 | 只决策不写码 | 实现全部下沉到 loop-runner → 子代理 |
| 2 | 容量受控 | 超出 `max_parallel`（review 带宽）的候选只入 backlog，不派活 |
| 3 | 不自动合并 | `auto_merge=false`，通过 /goal 的任务停在 review 等人工合并 |
| 4 | 去重 | 同 issue/分支已有 autofix PR 或已在 doing，则不重复派发 |
| 5 | 留痕 | 每轮决策写回 issue/PR 评论 + LOOP-STATE.log，保证下一轮可续 |
| 6 | DRY_RUN 安全 | 预览模式只读不写不调度 |
