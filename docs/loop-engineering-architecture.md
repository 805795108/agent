# Loop Engineering 技术架构文档

> 版本: 1.0 ｜ 更新: 2026-06-22 ｜ 范围: agent-demo 仓库（前端 + 后端 + CI + Skills 编排层）

## 1. 概述

### 1.1 是什么

Loop Engineering 是在现有 **Harness Engineering** 之上封装的一层自动化工程循环。它关注的不是"如何给单个 Agent 写好 prompt"，而是"如何设计一个会持续**发现任务 → 分配 → 执行 → 验证 → 记录 → 进入下一轮**的系统"。工程师的角色从 *prompting the agent* 上移为 *designing the loop that prompts the agent*。

三层关系：

```
Prompt Engineering   →  给 Agent 写好每一句指令（单次任务）
Harness Engineering  →  给单个 Agent 搭运行环境（rules / 测试命令 / hooks / skills / MCP）
Loop  Engineering    →  在 Harness 之上让系统自驱动（定时发现 / 隔离并行 / 交叉验证 / 长期状态）
```

### 1.2 核心设计原则

| 原则 | 落地 |
|------|------|
| **不替代 SOP，而是包住 SOP** | 现有 backend / web SOP 不改写，作为 loop 内 maker/checker 执行的"内容" |
| **单一记忆脊柱** | 每个迭代一个 `LOOP-STATE.json` 作为跨运行唯一真相源 |
| **maker ≠ checker** | 实现与验证由上下文隔离的不同子代理完成，禁止自评 |
| **人是闸口** | review 带宽是真正天花板，并行度受控，默认人工合并 |
| **全用现成原语** | GitHub Actions cron/事件、Rules（always_on）、Sub-agents、`git worktree`，不引入新框架 |

### 1.3 设计目标 / 非目标

- 目标: 把"人逐轮 start SOP"升级为"系统自驱动循环"；可分阶段、可回退；越自动越守门禁。
- 非目标: 不追求"无人值守全自动合并"；不替换团队既有 SOP / CI / Issue 流程；不引入外部编排框架。

## 2. 六大组件映射（现状 → 落地）

| 组件 | 落地实现 | 关键文件 |
|------|---------|---------|
| ① Automations（定时/事件触发） | 事件: `loop-autofix.yml`；定时: `loop-triage.yml`(cron) + IDE 手动触发 `triage-discover` | `agent-demo/.github/workflows/loop-autofix.yml`、`loop-triage.yml`、`.agent/skills/triage-discover/` |
| ② Worktrees（并行隔离） | `planned-development` 新增 worktree 隔离基底，每 Task 独立 checkout | `.agent/skills/planned-development/SKILL.md` |
| ③ Skills（项目知识） | 既有 30+ skills + 新 `loop` 域 3 个 | `.agent/skills/**` |
| ④ Plugins/Connectors | GitHub（gh/Actions）+ MCP（Figma/钉钉/GitLens）+ jira skills | `.github/`、MCP catalog |
| ⑤ Sub-agents（maker/checker） | backend: tdd-developer / write-deliver-test / check-reviewer；web: web-feature-dev-sop / web-test-validate / web-ui-fidelity | `.qoder/agents/**`、`.agent/skills/web-*` |
| ⑥ Memory（长期状态） | 变动态: `LOOP-STATE.json`；长期: `dev_context/` + `defect-kb` | `ai-docs/{iter}/LOOP-STATE.json` 等 |

## 3. 整体架构

```mermaid
flowchart TD
  subgraph triggerLayer [触发层 Automations]
    cron["GitHub Actions cron<br/>loop-triage.yml 定时"]
    ghEvent["GitHub 事件<br/>CI 失败 / 新 bug issue"]
    manual["人工触发"]
  end

  subgraph brain [发现与编排层 loop domain]
    discover["triage-discover<br/>扫 issue/CI/PR/STATE<br/>排优先级 → 写 backlog"]
    runner["loop-runner<br/>取就绪批次 → 开 worktree<br/>过 /goal → 写回 → 下一批"]
    autofix["loop-autofix.yml<br/>事件级起草 DRAFT PR"]
  end

  state[("LOOP-STATE.json<br/>记忆脊柱<br/>backlog/doing/review/blocked/done")]

  subgraph exec [执行层 worktree 隔离]
    maker["maker 子代理<br/>backend: planned-development<br/>web: web-feature-dev-sop"]
    checker["checker 子代理<br/>backend: check-reviewer<br/>web: web-test-validate/ui-fidelity"]
    gate{"/goal 完成判据<br/>project-config.md"}
  end

  subgraph memory [长期记忆]
    devctx["dev_context/"]
    defectkb["defect-kb"]
  end

  human["人工 review 闸口<br/>合并集成分支到 main"]

  cron --> discover
  manual --> discover
  ghEvent --> autofix
  discover --> state
  state --> runner
  runner --> maker --> gate
  runner --> checker --> gate
  gate -->|通过| writeback["写回 PR / 更新 STATE=review"]
  gate -->|不通过| state
  writeback --> devctx
  writeback --> defectkb
  writeback --> human
  autofix --> human
  human --> state
```

## 4. 核心组件详解

### 4.1 LOOP-STATE 记忆脊柱（`loop-state` 技能）

文件: `.agent/skills/loop-state/SKILL.md`；数据: `ai-docs/{iter}/LOOP-STATE.json`

模型在两次运行之间会忘记一切，所以**状态必须落盘**（the agent forgets, the repo doesn't）。LOOP-STATE 只持有当前迭代的**变动态**；跨迭代的架构决策/踩坑由 `dev_context/` 与 `defect-kb` 承担，三者是引用关系不重复。

状态机:

```mermaid
stateDiagram-v2
  [*] --> backlog
  backlog --> doing: 派 maker+checker（开 worktree）
  doing --> review: /goal 通过（合并+沉淀）
  doing --> backlog: /goal 不通过（回炉）
  review --> done: 人工合并
  review --> backlog: review 打回
  doing --> blocked: 权威源矛盾（写 conflict.md）
  backlog --> blocked: 依赖未就绪
  blocked --> backlog: 用户决策后解除
  done --> [*]
```

核心字段: `iteration` / `base_sha` / `config{max_parallel, auto_merge}` / `tasks[]{id,domain,status,goal_ref,depends_on,worktree,evidence,blocker_ref,pr}` / `review_queue` / `log[]`。

操作: `init` / `sync`（从 task-overview/conflict 增量同步，保留运行态） / `read-ready`（取就绪批次，受 max_parallel 限制） / `transition`（合法流转 + 追加 log） / `status`（只读快照）。

### 4.2 loop-runner 半自动循环执行器

文件: `.agent/skills/loop-runner/SKILL.md`（+ `references/web-domain-pipeline.md`）

一次 tick: 读 STATE → `read-ready` 取批次 → 每 Task 开 worktree（→doing）→ defect-kb Auto-RAG → 派 maker 实现 → 派 checker 独立验证 → 过 `/goal` → 合并集成分支 + `write-dev-context` + defect-kb 落卡 → `transition→review` → 人工 review 闸口 → 下一批。

域分发:

| domain | maker | checker | /goal |
|--------|-------|---------|-------|
| backend | `planned-development`（Loop/worktree 基底，内部 tdd-developer + write-deliver-test） | `check-reviewer` | `goal_ref=backend` |
| web | `web-feature-dev-sop-skill` | `web-test-validate-skill` + `web-ui-fidelity-test-skill` | `goal_ref=web` |

### 4.3 triage-discover 发现任务大脑

文件: `.agent/skills/triage-discover/SKILL.md`（+ `references/automation-setup.md`）

阶段 3 全自动入口。扫 issue/CI/PR/STATE → 排优先级（P0/安全 > 解阻塞 > review 积压 > bug > 就绪 backlog > 增强）→ 写 backlog（必要时 `create-bug-issue` 入库）→ 调 loop-runner → 写回 issue/PR 评论 + STATE.log。容量受 `max_parallel` 限制，超发只入 backlog。

### 4.4 planned-development 的 worktree 隔离基底

文件: `.agent/skills/planned-development/SKILL.md`

两种执行基底互斥:
- 单分支检查点（默认/独立调用）: 串行，`git commit` 检查点。
- Worktree 隔离（Loop 模式）: 每 Task 一个 `git worktree`，从集成分支 `loop/{ITER_NAME}` 派生；①②③ 流水线不变，④ 收尾改为 worktree 提交 → 合并回集成分支 → 跨 Task 回归 → 回收 worktree；同并行分组、无共享文件交集的 Task 可并行（≤ max_parallel）。

### 4.5 /goal 完成判据

文件: `.agent/skills/shared/project-config.md`

由 checker 独立逐条核对，**全绿才放行**，证据写入 `evidence`：
- backend: `ruff check app/` + `pytest` 全绿 + 变更项 100% 覆盖 + 合约一致 + 审查零 Critical/Important + DB 脚本同步。
- web: `pnpm check` + `pnpm test` + `pnpm test:e2e` 全绿 + 覆盖完整 + UI 清单全交付（有设计稿时 ui-fidelity 通过）。

### 4.6 loop-autofix 事件触发

文件: `agent-demo/.github/workflows/loop-autofix.yml`

- CI 失败（workflow_run conclusion=failure，非 main）→ 在失败分支起草 DRAFT PR。
- 新 bug issue（opened/labeled）→ 起草 DRAFT PR 关联 issue。
- 修前 defect-kb Auto-RAG；修后跑 `/goal` 命令，全绿才开 PR；产出一律 DRAFT，人工合并；`skip-autofix` 标签可跳过。
- 依赖 secret `ANTHROPIC_API_KEY`（Claude Code agent）+ `GITHUB_TOKEN`。

## 5. 触发层（三种互补）

```mermaid
flowchart LR
  subgraph mem [同一记忆脊柱 LOOP-STATE]
  end
  ev["事件级 loop-autofix.yml<br/>CI失败/新issue → draft PR"] --> mem
  sch["定时级 triage-discover<br/>cron / IDE手动 全量巡检"] --> mem
  man["手动 loop-runner/discover"] --> mem
  mem --> nextDay["次日读 STATE 续跑"]
```

- 事件级: 实时响应单点失败/新问题，快但局部。
- 定时级: 每日全量盘点、排优先级、续跑积压、提醒人工合并，慢但全局。
- 通过 LOOP-STATE + "同 issue/分支去重" 协同，不重复派发。

## 6. 典型时序（半自动一轮）

```mermaid
sequenceDiagram
  participant U as 人/触发器
  participant R as loop-runner
  participant S as LOOP-STATE
  participant M as maker 子代理
  participant C as checker 子代理
  U->>R: 开跑（ITER_DIR, max_parallel）
  R->>S: read-ready 取批次
  S-->>R: [Task-001, Task-002]
  loop 批次内每 Task（可并行）
    R->>R: git worktree add（→ doing）
    R->>S: transition doing
    R->>M: 派活（worktree 内实现）
    M-->>R: 完成 + 变更清单
    R->>C: 独立验证（maker≠checker）
    C-->>R: /goal 逐条结论 + 证据
    alt 全绿
      R->>R: 合并集成分支 + 回归 + 回收 worktree
      R->>S: transition review（evidence）
    else 不通过
      R->>S: transition backlog（回炉）
    end
  end
  R->>U: 完成报告（review_queue 待合并）
  U->>S: 人工合并 → transition done
```

## 7. 质量门禁与红线

文件: `.qoder/rules/loop-engineering.mdc`（`alwaysApply`，带前提守卫，仅 loop 场景生效）

四条红线 + 收尾约束:
1. `/goal` 是硬闸（不全绿不进 review/不合并）。
2. maker ≠ checker（上下文隔离，禁止自评）。
3. 并行度 = review 带宽天花板（超发只入 backlog）。
4. 人工合并闸口 + 强制沉淀（每个 done 必 `write-dev-context`；命中坑必 defect-kb 落卡）。
- 收尾: worktree 隔离、状态落盘、冲突必记录、编排层禁写、最小化修复（遵守 `no-regression-introduction`）。

> 设计依据: loop 越自动化越需要明确的测试、review、质量标准与边界控制，否则只会更快产生低质量代码、积累 comprehension debt。

## 8. 文件清单（产出物）

新增:
- `.agent/skills/loop-state/SKILL.md`
- `.agent/skills/loop-runner/SKILL.md` + `references/web-domain-pipeline.md`
- `.agent/skills/triage-discover/SKILL.md` + `references/automation-setup.md`
- `agent-demo/.github/workflows/loop-autofix.yml`
- `agent-demo/.github/workflows/loop-triage.yml`
- `.qoder/rules/loop-engineering.mdc`
- `ai-docs/{iter}/LOOP-STATE.json`（运行时数据）

改造:
- `.agent/skills/shared/project-config.md`（测试命令 + `/goal` 判据）
- `.agent/skills/planned-development/SKILL.md`（worktree 隔离基底）
- `.agent/skills/orchestrator/SKILL.md`（注册 `loop` 域）
- `agent-demo/.github/labels.yml`（`skip-autofix` 标签）

## 9. 安全与权限

- Secrets: `ANTHROPIC_API_KEY`（仅 GitHub Actions 用）；`GITHUB_TOKEN`（默认提供）。
- 事件触发产出一律 DRAFT PR，禁止直接 push main；`skip-autofix` 可逐 PR/issue 关闭。
- 编排层（loop-runner/triage-discover）只读结果、控流程、写状态，所有代码改动经子代理；遵守现有 `no-regression-introduction` 与最小化修复。

## 10. 分阶段演进路线

| 阶段 | 内容 | 风险 | 状态 |
|------|------|------|------|
| 0 | LOOP-STATE 记忆脊柱 + `/goal` 判据 | 零 | 已落地 |
| 1 | worktree 并行半自动 loop（loop-runner，人按按钮） | 低 | 已落地 |
| 2 | 事件触发 loop（CI/issue → draft PR） | 中 | 已落地（待配 secret 启用） |
| 3 | 定时全自动 loop（triage-discover + GitHub Actions cron） | 中高 | 已落地（待配 secret 启用） |

每阶段独立可回退，阶段 N 不依赖 N+1，随时可停在半自动。

## 11. 扩展点

- 新增域: 在 `.agent/skills/` 放 SKILL.md 并声明 `domain`，orchestrator 自动发现；在 `project-config.md` 加该域的 maker/checker 与 `/goal`。
- 新增触发: 在 `loop-autofix.yml` 加 workflow_run/issues 之外的事件，或新增 `loop-triage.yml` 的 cron 策略。
- 新增连接器: 通过 MCP（Linear/Slack/Sentry 等）接入更多信号源给 triage-discover。
- 调参旋钮: `LOOP-STATE.config.max_parallel`（review 带宽）与 `auto_merge` 是唯二需要团队共识的人工旋钮。

## 12. 参考

- Addy Osmani, *Loop Engineering* — https://addyosmani.com/blog/loop-engineering/
- 迁移方案: 已适配 Qoder 环境（GitHub Actions cron + Rules always_on）
