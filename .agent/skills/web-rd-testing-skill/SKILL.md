---
name: web-rd-testing-skill
description: >-
  Execute (ONLY) structured Web frontend R&D testing: run existing module unit
  tests (Jest/Vitest etc.), integration tests, and optional end-to-end tests
  (framework-adaptive: Maestro / Cypress). Scope from code diff,
  manual input (paths, npm scripts, patterns), or full default suites. Use when
  implementing or fixing frontend code, validating PRs, or when another skill
  delegates Web test execution. Does NOT write new test cases — test authoring
  is handled by web-write-tests-skill. Design fidelity against screenshots/Figma
  is web-ui-fidelity-test-skill — this skill is automated test execution and
  lint/tsc, not design extract-compare.
license: MIT
metadata:
  author: kker
  version: "1.0"
  created: 2026-04-15
  last_reviewed: 2026-04-15
  review_interval_days: 90
  execution_mode: subagent
  domain: web
  tags:
    - web
    - testing
    - jest
    - vitest
    - cypress
    - e2e
  dependencies:
    required: []
    optional:
      - skill: web-ui-fidelity-test-skill
        reason: 自动化测试通过后仍需设计稿像素级保真验收时
  inputs:
    SCOPE:
      description: 测试范围类别 diff | manual | full
      required: false
    DIFF_OR_PATHS:
      description: git diff 文本、变更文件列表或手动指定的 npm script/路径/pattern
      required: false
  outputs:
    - description: 测试执行结果与配置变更（若有）
      path: "**"
---

# Web 前端研发测试

**执行模式**：本 skill 声明为 `subagent` 执行。调用方应通过 Task tool 启动独立 agent，仅传入 inputs 中声明的参数。

**核心定位**：本 skill 只负责执行已有测试与构建验证。不编写新测试用例、不补充测试覆盖。如需编写测试，应由 `web-write-tests-skill` 负责。

> 🧩 **本项目（agent-demo）执行命令**：单元/组件 `pnpm test`（Vitest）、E2E `pnpm test:e2e`（Playwright）、Lint `pnpm lint`、类型检查 `pnpm typecheck`、全量 `pnpm check`，工作目录 `agent-demo/frontend/`。**下文 Maestro / Cypress 命令一律按上述 Vitest + Playwright 命令替换**；框架自适应时以 `agent-demo/frontend/package.json` 实际脚本为准。

## 角色与边界

共用基线：必读 [orchestration-boundary.md](../web-shared-skill/references/orchestration-boundary.md)。

目录变量定义见 [orchestration-boundary.md](../web-shared-skill/references/orchestration-boundary.md) 的「项目目录约定」，项目可通过 [project-dirs.md](../web-shared-skill/references/project-dirs.md) 自定义覆盖。

| 声明项 | 本 skill |
|--------|----------|
| **allowed_paths** | 项目前端工程根及其子目录（含源码、测试、文档） |
| **read_paths** | `$PRD_DIR/**`、`$CONTRACTS_DIR/**`（只读，不改契约主文档）、`$DEV_CONTEXT_DIR/**`、`$DESIGN_RULES` 所在目录及相关规则文件；**不**承担设计稿提取对比职责（见共用文档「read_paths 例外」） |
| **allowed_skills** | `web-ui-fidelity-test-skill`（仅当用户或上游任务要求在自动化测试之外做 **设计稿像素级保真** 复验时） |
| **forbidden_actions** | 共用文档「通用 forbidden_actions」。**另：** ① 不得编写新测试用例或新增测试文件；② 不得把本 Skill 当作设计稿对齐唯一手段（应改用 `web-ui-fidelity-test-skill`）。 |

**与设计稿保真度**：「对齐设计稿 / 截图级还原」由 **`web-ui-fidelity-test-skill`** 负责。本 Skill 的 **端到端（E2E）自动化采用项目已有框架**（Maestro / Cypress，优先检测 `package.json`），用于可脚本化功能/回归；不替代设计稿提取对比。

## 触发场景

- 功能开发 SOP、Bug 修复、Issue→PR 流程中需要 **补测试 / 跑测试 / 出测试结论**（前端工程）
- 用户提供 **git diff**、**手动指定范围**（路径、`npm run test -- <pattern>`、场景），或要求 **全量/默认测试套件**
- 用户明确要求 **单测、组件测、集成测、E2E** 中的任一层级或组合

## 输入模式（必选其一或组合）

### 1) 代码 Diff

- 从 diff 解析变更文件路径，映射到 **包、Vitest/Jest 项目、路由或组件目录**。
- **单元/组件测试**：优先为变更的 hooks、纯函数、store、可测组件逻辑补充或运行测试；与 DOM 强相关时用 RTL 等 **项目已有** 方式。
- **集成 / E2E**：若 diff 涉及 API + 状态 + 路由协作，运行或补充 **MSW、RTL** 等集成测；端到端路径通过 **项目已有 E2E 框架** 扩展或执行，与仓库已有测试文件、测试目录约定一致。
- **范围**：默认 **与 diff 强相关** 的测试目标 + 项目约定冒烟；除非用户要求全量。

### 2) 手动输入

- 用户给出：文件路径、包名、`pnpm test`/`npm test` 参数、场景描述、用例 ID 等。
- 将输入 **显式记录** 为本次「测试范围」，再按下面层级执行。

### 3) 全量 / 默认套件

- 无 diff 或用户要求「全量」「CI 同款」时：执行 `package.json` / CI 中的 **标准命令**（如 `pnpm test`、`npx cypress run`、`maestro test` 或项目封装的 `npm run test:e2e`）。
- 若全量过慢，先与用户确认是否 **分层**（先单测再 E2E）。

## 测试层级

### A. 模块单元测试（默认应做）

- **Jest / Vitest** 等；hooks、纯函数、store、工具函数；组件内可抽离逻辑。
- **覆盖重点**：成功、失败、分页、刷新、边界与错误恢复（与业务相关时）。

### B. 功能集成测试（按变更与风险启用）

- API + 状态 + 路由 的组合测试；**MSW、RTL** 等 **项目已有** 方式（与 E2E 分层：集成留在单测/组件测栈，全链路走 E2E 框架）。
- **原则**：不引入与现有栈冲突的新框架；优先扩展现有模式。

### C. E2E 测试（框架自适应，可选）

- **框架选择**：优先采用项目已配置的 E2E 框架（通过 Step 2 扫描 `package.json` 和测试目录检测）。
  - **Maestro**：`maestro test` 或项目脚本；flow 文件放在项目约定目录（如 `$E2E_DIR/`、`tests/e2e/`），遵循现有 Maestro 配置。
  - **Cypress**：`npx cypress run` 或项目封装脚本（`npm run test:e2e`）；spec 文件放在 `cypress/e2e/` 或项目约定目录。
- **何时做**：用户显式要求、Issue 要求 E2E、或回归风险高且仓库已配置 E2E 框架。
- **新增 E2E**：若仓库尚无 E2E 框架，仅在用户明确要求落地 E2E 时，询问用户首选框架后初始化配置与基础用例，并与现有 `package.json` 脚本对齐。
- **不做**：把本层当作「设计稿保真」唯一手段 — 设计对齐走 **`web-ui-fidelity-test-skill`**。

## 执行步骤（建议顺序）

1. **确认范围**：归类输入为 diff / 手动 / 全量。
2. **读取项目约定**：扫描前端根目录 README、CI、`package.json`、E2E 框架配置（`cypress.config.*`、Maestro 配置）等，确定 **实际可用的测试框架与执行命令**。
3. **单元/组件测试**：运行与范围匹配的测试；修复失败用例直至通过或记录阻塞原因。
4. **集成测**：按变更影响运行子集；无基础设施则在报告中标注缺口。
5. **E2E（可选）**：仅在用户或任务要求时执行；根据 Step 2 检测到的框架，运行 `maestro test`、`npx cypress run` 或项目封装脚本；记录环境信息。
6. **静态检查与构建**：按项目习惯串联 `lint`、类型检查与测试命令。
7. **输出结论**：见「输出格式」。

## 与其它 Skill 的协作

- **`web-feature-dev-sop-skill`**：实现完成后由本 Skill 承接单测、集成、可选 E2E 与 lint/tsc。
- **`web-fix-bug-ui-skill`**：修复后的自动化回归由本 Skill 执行；像素保真另走 **`web-ui-fidelity-test-skill`**。
- **`web-issue-fix-skill`**：Issue 修复流程中由本 Skill 给出测试结论。

## 输出格式

1. **范围**：输入类型（diff / 手动 / 全量）及具体范围摘要
2. **执行的命令与目标**：实际运行的 lint/tsc/测试命令（可抄录关键一行）
3. **分层结果**：单元/组件 / 集成 / E2E（若执行；标注使用的框架）各自通过与否
4. **新增或修改的测试**：文件与用例意图简述
5. **未覆盖与风险**：已知缺口、需人工或保真 Skill 补充项
6. **与设计保真分工**：是否已触发或建议触发 **`web-ui-fidelity-test-skill`**
