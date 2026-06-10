---
name: web-write-tests-skill
description: >-
  编写前端测试代码：单元测试（Jest/Vitest）、组件交互测试（RTL）、集成测试（MSW）、
  E2E 测试（框架自适应：Maestro / Cypress）。本 skill 是 TDD RED 阶段——
  编写的测试应当在功能未实现或 Bug 未修复时失败。不编写生产代码、不实现功能、不修复 Bug。
  编写完成后交由 web-rd-testing-skill 执行，交由 web-test-validate-skill 校验覆盖完整性。
  触发短语：写测试、补测试、生成单测、生成 E2E、TDD、测试先行。
license: MIT
metadata:
  author: kker
  version: "1.0"
  created: 2026-04-16
  last_reviewed: 2026-04-16
  review_interval_days: 90
  execution_mode: subagent
  domain: web
  tags:
    - web
    - testing
    - tdd
    - unit-test
    - integration-test
    - e2e
    - jest
    - cypress
    - test-writing
  dependencies:
    required: []
    optional:
      - skill: web-rd-testing-skill
        reason: 编写后委托执行以验证 RED 状态（测试确实失败）
      - skill: web-test-validate-skill
        reason: 编写后校验覆盖完整性（边界、功能、场景不遗漏）
  inputs:
    SCOPE:
      description: 测试层级 unit | integration | e2e | all
      required: false
      default: "unit"
    TARGET_PATHS:
      description: 目标源码路径、变更文件列表或 git diff
      required: false
    TECH_DESIGN_PATH:
      description: 技术方案文档路径（如 $DOCS_PAGES_DIR/{module}.md）
      required: false
    PRD_PATH:
      description: PRD 路径
      required: false
      default: "$PRD_DEFAULT"
    BUG_CONTEXT:
      description: Bug 复现上下文（仅 web-fix-bug-ui-skill 委托时使用：根因、复现条件、期望行为）
      required: false
    TEST_FRAMEWORK:
      description: E2E 测试框架 maestro | cypress | auto-detect
      required: false
      default: "auto-detect"
  outputs:
    - description: 新增或修改的测试源码
      path: "**/*.test.{ts,tsx,js,jsx}"
    - description: 新增或修改的 E2E 测试文件（SCOPE 含 e2e 时）
      path: "$E2E_DIR/**/*.{yaml,yml,ts,js}"
---

# Web 前端测试编写（TDD RED 阶段）

**执行模式**：本 skill 声明为 `subagent` 执行。调用方应通过 Task tool 启动独立 agent，仅传入 inputs 中声明的参数。

**核心定位**：本 skill 只负责编写测试代码。不编写生产代码、不实现功能、不修复 Bug。测试应当在目标功能未实现或 Bug 未修复时失败（RED 状态）。

> 🧩 **本项目（agent-demo）测试栈**：单元/组件测试用 **Vitest + React Testing Library**（`pnpm test`，文件 `*.test.{ts,tsx}` 放 `agent-demo/frontend/tests/unit/` 镜像 `src/`）；E2E 用 **Playwright**（`pnpm test:e2e`，spec 放 `agent-demo/frontend/tests/e2e/`，通过 `page.route()` mock 后端）。**下文出现的 Maestro / Cypress 示例一律按 Vitest（单元/组件）+ Playwright（E2E）替换**；框架自适应时优先从 `agent-demo/frontend/package.json` 检测到 `vitest` / `@playwright/test`。

## 角色与边界

共用基线：必读 [orchestration-boundary.md](../web-shared-skill/references/orchestration-boundary.md)。

目录变量定义见 [orchestration-boundary.md](../web-shared-skill/references/orchestration-boundary.md) 的「项目目录约定」，项目可通过 [project-dirs.md](../web-shared-skill/references/project-dirs.md) 自定义覆盖。

| 声明项 | 本 skill |
|--------|----------|
| **allowed_paths** | 项目前端工程根及其子目录（源码、测试、`$E2E_DIR/**`） |
| **read_paths** | 同共用文档「read_paths 基线」；项目源码（只读分析接口契约与组件结构） |
| **allowed_skills** | `web-rd-testing-skill`（编写后可委托执行验证 RED 状态）、`web-test-validate-skill`（编写后校验覆盖完整性） |
| **forbidden_actions** | 共用文档「通用 forbidden_actions」。**另：** ① 不得编写生产代码（组件、hooks、store 的功能实现）；② 不得修复 Bug；③ 不得修改已有生产代码的行为 |

允许的生产代码修改仅限于：
- 为让测试编译通过而添加的最小桩代码（空方法签名、接口声明等）
- SCOPE=e2e 时为元素添加 `data-testid` 属性

两者均不改变业务逻辑。

## 测试层级

### A. 单元测试（默认）

目标：hooks / store / 纯函数 / 工具函数 / 组件内可抽离逻辑的独立行为验证。

编写规范：
- 使用 Jest / Vitest 框架
- 通过 Mock / MSW 注入依赖，隔离网络和外部状态
- 每个测试方法验证一个行为点，命名格式 `test<行为>_<条件>_<预期>` 或 `it('should ...')`

覆盖维度（按优先级）：
1. 成功路径（数据正常加载、状态正确更新）
2. 失败与错误恢复（网络错误、解码错误、业务错误码）
3. 分页与加载更多（首页 / 追加页 / 无更多 / 并发防护）
4. 刷新与重试（下拉刷新重置、错误后重试）
5. 边界条件（空数据、null/undefined、极大/极小值）
6. 用户交互（登录门控、乐观更新与回滚、表单校验）

### B. 组件交互测试

目标：有行为逻辑的组件（条件渲染、事件响应、状态驱动）的 DOM 交互验证。

- 使用 RTL（React Testing Library）或项目已有的组件测试方案
- 测试用户可见行为而非内部实现细节
- 覆盖：渲染状态（loading/error/empty/success）、事件触发、条件渲染分支

### C. 集成测试

目标：多组件 / 多模块协作的数据流端到端验证（不含浏览器渲染）。

- 组件 + Store + API 的联动
- 跨模块通信（状态同步、事件传播）
- 使用 MSW 模拟 API 响应

### D. E2E 测试（框架自适应）

目标：用户可见的关键路径端到端验证（含浏览器渲染和真实交互）。

执行框架由 Step 1.5 检测结果（`TEST_FRAMEWORK`）决定：

**Maestro（移动端 / 已配置 Maestro 的项目）**

| 约定 | 值 |
|------|-----|
| flow 根目录 | `$E2E_DIR/` |
| 目录结构 | `{module}/TC-{MODULE}-{NNN}.yaml` |
| 命名规则 | `TC-{MODULE大写}-{三位编号}`，如 `TC-HOME-001` |

产出：YAML flow 文件，放入 `$E2E_DIR/`。

**Cypress**

| 约定 | 值 |
|------|-----|
| 测试目录 | `cypress/e2e/` 或项目已有的 spec 目录（如 `cypress/integration/`） |
| 文件命名 | `{module}.cy.ts` |
| 命名规则 | `describe('模块名') → it('场景描述')` |

产出：TypeScript / JavaScript spec 文件，放入项目约定的 Cypress 目录。

覆盖策略（与框架无关）：
- **P0 冒烟**：页面加载 → 关键元素可见（每个模块至少 1 条）
- **P1 核心路径**：完整用户场景（如：首页 → 点击卡片 → 详情页 → 操作）
- **P2 扩展**：非主流程但重要的交互（搜索、收藏、评论、表单）

`data-testid` 补充：编写 E2E 测试时，如果发现源码中目标元素缺少 `data-testid`，需要在源码中补充。这是 E2E 编写中唯一允许的生产代码修改。

## 执行步骤

### Step 1：理解目标

| 输入来源 | 动作 |
|---------|------|
| `TECH_DESIGN_PATH` 提供 | 读取技术方案，提取接口契约、状态矩阵、文件清单 |
| `TARGET_PATHS` 提供 | 读取目标源码，分析类型、导出接口、公开方法 |
| `BUG_CONTEXT` 提供 | 理解 Bug 根因和复现条件，设计精确复现测试 |
| 以上均未提供 | 从 `PRD_PATH` 和已有代码推断测试目标 |

### Step 1.5：测试基础设施检测

在确认范围前，检测项目实际安装的测试框架，避免编写出无法运行的测试代码。

**执行条件**：始终执行（不依赖 SCOPE）。

**检测流程**：

1. 读取项目前端根目录的 `package.json`，检查 `dependencies` 和 `devDependencies`。

2. **单元测试框架检测**（SCOPE 含 unit 或 all 时重点关注）：

   | 检测条件 | 结论 |
   |---------|------|
   | `devDependencies` 含 `jest` 或 `@jest/core` | 使用 Jest |
   | `devDependencies` 含 `vitest` | 使用 Vitest |
   | 两者均无 | ⚠️ 缺少单元测试框架（见下方引导） |

   **缺失引导**：若 Jest 和 Vitest 均未在 `devDependencies` 中找到，输出安装建议并暂停等待用户确认：
   ```
   ⚠️ 未检测到单元测试框架。如需单元测试支持，建议安装：
     npm install --save-dev jest @types/jest ts-jest
     或（Vitest）
     npm install --save-dev vitest
   请确认安装后继续，或调整 SCOPE 排除 unit。
   ```
   用户确认后继续；若用户选择不安装，则从 SCOPE 中移除 unit 层级。

3. **E2E 框架检测**（SCOPE 含 e2e 或 all 时，或 `TEST_FRAMEWORK=auto-detect` 时）：

   | 检测条件 | 结论 |
   |---------|------|
   | `devDependencies` 含 `cypress` | 使用 Cypress |
   | `$E2E_DIR/` 目录存在且含 `.yaml` 或 `.yml` 文件 | 使用 Maestro |
   | 以上均无 | 无已配置的 E2E 框架，提示用户选择或跳过 E2E |

   检测结果记录为内部变量 `DETECTED_E2E_FRAMEWORK`，在 Step 4 的 Section D 中使用。
   若 `TEST_FRAMEWORK` 输入不是 `auto-detect`，则以输入值为准，跳过检测。

4. **检测结论输出**（对话中可见）：
   ```
   [基础设施检测]
   - 单元测试框架：{Jest / Vitest / ⚠️ 未检测到}
   - E2E 框架：{Cypress / Maestro / ⚠️ 未配置}
   ```

### Step 2：确认测试范围

根据 `SCOPE`、目标模块和 Step 1.5 检测结果确定要编写的测试层级。若 Step 1.5 检测到框架缺失且用户未安装，需相应调整可执行的层级范围。

### Step 3：检查已有测试

在编写前检查目标模块是否已有测试文件：存在 → 追加；不存在 → 新建。

### Step 4：编写测试（RED）

关键原则：
- 测试应当**失败**（尚未实现或 Bug 尚未修复）
- 编译必须通过（unit / integration）
- 一个测试一个行为
- 遵循项目已有测试模式
- 使用 Step 1.5 检测到的框架编写，而非硬编码假设

### Step 5：验证 RED 状态（可选）

如果上游 skill 要求验证 RED 状态，委托 `web-rd-testing-skill` 执行新编写的测试，确认测试能编译且执行后失败，失败原因正确。

## Bug 回归测试编写（web-fix-bug-ui-skill 委托时）

当 `BUG_CONTEXT` 输入存在时：
1. 从 Bug 根因和复现条件中提取可断言的行为
2. 编写一个精确复现 Bug 的测试方法
3. 测试应当在 Bug 未修复时失败，修复后通过
4. 如果 Bug 是纯视觉问题无法直接断言，可用快照基准对比方式

## 与其它 Skill 的协作

| 上游 Skill | 协作方式 |
|-----------|---------|
| `web-feature-dev-sop-skill` | 功能开发的 TDD RED 阶段：委托本 skill 编写测试 → `web-rd-testing-skill` 验证 RED → feature-dev-sop 实现 GREEN |
| `web-fix-bug-ui-skill` | Bug 修复的 TDD RED 阶段：委托本 skill 编写回归测试 → `web-rd-testing-skill` 验证 RED → fix-bug-ui 实现 GREEN |
| `web-rd-testing-skill` | 下游执行：本 skill 编写的测试由 rd-testing 负责执行和回归验证 |
| `web-test-validate-skill` | 下游校验：本 skill 编写的测试由 test-validate 校验覆盖完整性 |

## 输出格式

1. **测试范围**：层级（unit / integration / e2e）与目标模块
2. **新增/修改的测试文件**：文件路径与每个测试方法的意图简述
3. **桩代码**（如有）：为编译通过而添加的最小桩，供上游 skill 替换为真实实现
4. **RED 验证结果**（如执行）：测试失败数及失败原因确认
5. **覆盖缺口**：已知但未覆盖的场景（供 `web-test-validate-skill` 进一步校验）
