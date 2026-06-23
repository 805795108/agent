---
skill:
  name: orchestrator
  description: >-
    跨域 Skill 编排器。当用户输入「start」时启动。
    自动扫描所有 SKILL.md 构建域清单与依赖图，
    收集用户意图后路由到具体技能链，生成执行计划并逐步编排。
  version: "3.1"
  triggers:
    - "start"
---

# Skill 编排器

跨域技能发现与编排协议。用户输入 `start` 后激活，自动扫描项目中所有 SKILL.md 构建域与技能图谱，收集意图并动态编排执行。

## 编排总览

```
用户输入 start
    │
    ▼
Step 1: 域选择与技能发现
  扫描全部 SKILL.md → 按域分组 → 用户选择域 → 构建依赖图
    │
    ▼
Step 2: 需求收集与意图路由
  域感知引导 → 用户描述任务 → 匹配目标技能 → 依赖解析 → 用户确认
    │
    ▼
Step 3: 执行计划确认
  依赖拓扑动态生成 → 参数绑定 → 用户确认
    │
    ▼
Step 4: 逐步执行
  加载 skill → 参数校验 → 执行 → 产出检查 → 下一个
    │
    ▼
Step 5: 完成汇报
  执行报告 + 产出物清单 + 后续建议
```

---

## Step 1: 域选择与技能发现

用户输入 `start` 后启动，扫描 `.agent/skills/**/SKILL.md` 读取 frontmatter，
按 `domain` 字段分组构建域图谱（技能清单 + 依赖图 + React 对），
展示所有域供用户选择，输出所选域的完整图谱后进入 Step 2。

> - 完整协议：[domain-discovery.md](references/domain-discovery.md)
> - 域档案（每个域的覆盖范围 / 主入口 / 典型工作流 / React 对 / 跨域协作）：[domain-profiles.md](references/domain-profiles.md)
>
> 当前活跃域（计数以实际存在并声明 `domain` 的 SKILL.md 为准）：
> - `backend` — 服务端需求开发 SOP（**7 个 skill，已落地**；主链：start-iteration → prd → prd-opt → system-design-opt → split-task → planned-development）
> - `qa` — QA 自动化（**已落地 3 个**：jira-bug / create-bug-issue（含 claude 变体）；`domain-profiles.md` 中登记的 generate-testcases / validate-* / execute-tests 等为**规划中，skill 未落地**）
> - `web` — Web 前端（**已落地 10 个 + web-shared-skill 共享 reference**；自 cultural-tourism-game 移植并适配 agent-demo 栈；主链：web-arch-doc → web-tech-design ↺ web-tech-design-validate → web-feature-dev-sop → {web-write-tests ↺ web-test-validate, web-rd-testing, web-ui-fidelity-test}，Bug 支线 web-issue-fix → web-fix-bug-ui）
> - `loop` — Loop Engineering 编排层（**已落地 3 个**：loop-state（记忆脊柱）/ loop-runner（半自动循环执行器，封装 backend planned-development 与 web SOP）/ triage-discover（定时发现任务大脑）；在 backend/web 的 SOP 之上封一层自动循环，配合 `agent-demo/.github/workflows/loop-autofix.yml` 事件触发与 `.qoder/rules/loop-engineering.mdc` 红线）

---

## Step 2: 需求收集与意图路由

域确认后，从该域的 skill `description`、`tags`、「触发场景」中提取关键词引导用户输入任务描述，
匹配主目标技能，回溯 required/optional 依赖链，拓扑排序执行序列，从用户输入提取参数，
向用户展示路由结果并等待确认后进入 Step 3。

> 完整协议见 [intent-routing.md](references/intent-routing.md)

---

## Step 3: 执行计划确认

完全基于 Step 2 路由结果动态生成执行计划：拓扑排序技能序列 → 四级优先级参数绑定 →
产出链标注（前序 output 自动匹配后序 input）→ 向用户展示计划表并等待确认，
支持增删技能、修改参数、启用可选技能、取消编排。

> 完整协议见 [execution-plan.md](references/execution-plan.md)

---

## Step 4: 逐步执行

按计划表中的技能序列逐个执行：加载 SKILL.md → 参数校验 → 上下文准备 → 执行 → 产出检查。
支持 React 迭代循环（校验未通过时自动回传修正）和阶段间参数自动传递。

> 完整协议见 [skill-execution.md](references/skill-execution.md)

---

## Step 5: 完成汇报

所有 skill 执行完毕后输出执行报告（各 skill 状态 + 产出物清单 + 后续建议）。

> 完整协议见 [completion-report.md](references/completion-report.md)

---

## 核心原则

1. **自动发现** — 所有域和技能通过扫描 SKILL.md 自动发现，不依赖额外注册文件
2. **依赖驱动编排** — 从各 SKILL.md 的 `dependencies` 字段构建依赖图，自动推导执行顺序；声明 `react` 的校验 skill 与其 target 自动组成迭代循环
3. **域感知** — 不同域有不同工作模式（管道式 vs 事件驱动），编排策略随域适配
4. **渐进加载** — 扫描阶段只读 frontmatter 和关键章节，执行时才读取完整 SKILL.md
5. **三处确认** — 域选择、意图路由、执行计划三处均需用户确认后才继续
6. **参数透明** — 所有参数的值和来源（用户提供 / 默认值 / 前序产出）对用户可见
7. **容错恢复** — 任何步骤失败不影响已完成产出，支持从中断点恢复
8. **零配置扩展** — 新增 skill 只需在 `.agent/skills/` 下放置 SKILL.md 并在 frontmatter 中声明 `domain`，编排器自动发现并纳入对应域；未声明 `domain` 的 skill 不参与编排
