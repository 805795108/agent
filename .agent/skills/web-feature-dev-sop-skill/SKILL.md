---
name: web-feature-dev-sop-skill
description: >-
  Execute end-to-end Web frontend page/feature delivery from design review to
  implementation, testing, and visual validation based on $SOP_FEATURE_DEV
  (or equivalent project SOP). ALWAYS start by verifying that the feature's Web
  technical design for this page/module is already written and sufficient; if not,
  STOP coding and switch to the design workflow first (use web-tech-design-skill
  with PRD + 截图/Figma). Use this skill whenever the user asks to implement a Web page/route
  by tech spec/SOP, fill in hooks/stores/components/tests, or ship a feature end-to-end—even
  when they skip mentioning "设计" or "技术方案".
license: MIT
metadata:
  author: kker
  version: "1.0"
  created: 2026-04-15
  last_reviewed: 2026-04-15
  review_interval_days: 90
  domain: web
  tags:
    - web
    - feature
    - sop
    - frontend
    - react
  dependencies:
    required:
      - skill: web-tech-design-skill
        reason: 步骤 0 门禁——页面/路由技术方案必须已就绪，缺失时需先补齐设计
      - skill: web-tech-design-validate-skill
        reason: 技术方案必须通过门禁校验（✅ Web 技术方案校验通过）后才允许进入实现
    optional:
      - skill: web-arch-doc-skill
        reason: 项目架构文档缺失时需先梳理架构文档体系
      - skill: web-rd-testing-skill
        reason: 交付前单测、集成测、可选 Maestro E2E 与 lint/类型检查
      - skill: web-ui-fidelity-test-skill
        reason: 用户要求或与设计稿保真度验收时
      - skill: web-write-tests-skill
        reason: TDD RED 阶段编写单元/集成/交互测试用例
      - skill: web-test-validate-skill
        reason: 步骤 6 测试覆盖完整性校验（react loop，最多 3 次）
      - skill: figma-mcp-skill
        reason: 步骤 1.2 从 Figma 设计稿提取精确设计 token（间距、颜色、字体、圆角等）和 UI 资源，作为开发实现的量化基准
      - skill: yapi-reader-skill
        reason: 开发中需要对齐后端接口定义时
  inputs:
    PAGE_OR_ROUTE:
      description: 页面或路由名称（如 /home、/profile）
      required: false
    PRD_PATH:
      description: 对齐用 PRD 路径
      required: false
      default: "$PRD_DEFAULT"
    TECH_DESIGN_PATH:
      description: 页面/模块技术方案文档路径（如 $DOCS_PAGES_DIR/{page}.md）
      required: false
      example: "$DOCS_PAGES_DIR/{page}.md"
  outputs:
    - description: 实现与测试相关源码（视任务而定）
      path: "**"
---

# Web 前端页面功能开发 SOP

## 角色与边界

共用基线（角色、目录、read_paths、通用禁止、回报）：必读 [orchestration-boundary.md](../web-shared-skill/references/orchestration-boundary.md)。

目录变量定义见 [orchestration-boundary.md](../web-shared-skill/references/orchestration-boundary.md) 的「项目目录约定」，项目可通过 [project-dirs.md](../web-shared-skill/references/project-dirs.md) 自定义覆盖。

| 声明项 | 本 skill |
|--------|----------|
| **allowed_paths** | 项目前端工程根及其子目录（含工程源码、测试、前端侧文档等） |
| **read_paths** | 同共用文档「read_paths 基线」 |
| **allowed_skills** | `web-rd-testing-skill`（模块单测、功能集成测、可选 Maestro E2E 与 lint/类型检查/构建验证；输入可为 diff / 手动范围 / 全量）；`web-ui-fidelity-test-skill`（视觉校验 / 用户要求保真度验收时）；`web-tech-design-skill`（**仅当**步骤 0 门禁未通过、需优先补全技术方案时）；`web-tech-design-validate-skill`（用户要求或与架构/PRD/设计稿 **交叉校验** 后再开发时）；`web-write-tests-skill`（TDD RED 阶段委托编写测试用例）；`web-test-validate-skill`（步骤 6 校验测试覆盖完整性）；`figma-mcp-skill`（步骤 1.2 提取设计稿精确数据与 UI 资源） |
| **forbidden_actions** | 共用文档「通用 forbidden_actions」。**另：** 在步骤 0 未通过且用户未书面确认承担风险时，不得进入状态层/UI/测试实现。 |

用于在 **页面级技术方案已就绪** 时，完成单页面或单路由从实现到验证的完整交付。
若技术方案缺失或明显不足以指导实现，**不得**默认"边做边想"；应先完成或补齐设计，再继续本 SOP 后续步骤。

> 🧩 **本项目（agent-demo）前端栈**：`agent-demo/frontend/`，Next.js 16 App Router（Server Component 默认、交互组件才 `"use client"`）· React 19 · TypeScript · Tailwind 4（CSS 变量主题）。数据/状态用 **TanStack Query + LangGraph SDK 单例（`getAPIClient()`）+ thread hooks**，用户设置走 `localStorage`（`core/settings/`）；**本项目前端无 Prisma / 无数据库 Server Actions 层**——下文涉及"数据获取层/状态层"时按 TanStack Query + LangGraph SDK 实现，API 经 Next.js Route Handlers 或后端 Gateway。测试：Vitest（单元/组件）+ Playwright（E2E）。编码规范见 `.qoder/rules/frontend-app.mdc`（即 `$DESIGN_RULES` / `$TECH_DESIGN_RULES`）。

## 触发场景

- 用户要求"按技术方案实现某个 Web 页面/路由"
- 用户要求"补全某页面的 hooks / 组件 / 状态 / 测试"
- 用户要求"按 SOP 完成前端功能开发并验证"

## 输入要求

- 页面或路由名称（例如 `/home`、`/profile`）
- 对应 PRD 条目（如 `$PRD_DEFAULT`）
- **页面/模块技术方案落盘路径**（约定示例：`$DOCS_PAGES_DIR/{page}.md`；若仓库采用其他约定，以用户或 `$TECH_DESIGN_RULES` 为准）

## 执行步骤

0. **技术方案设计门禁（必须先做；未通过则中断开发）**

   在开始任何实现（类型/模型、数据获取层、状态、UI 组件、测试）之前，完成下列检查并给出明确结论（通过 / 不通过）。

   **0.1 文档存在性**
   - 确认页面（或本次功能范围）对应的 **技术设计文档已在仓库中**（路径由用户指定或按项目约定检索）。
   - 若文件不存在、仅为口头描述、或仅有 PRD/设计稿而无 **Web 可实现粒度** 的说明 → **门禁不通过**。

   **0.2 可开发性最低标准（与后续步骤 1 对齐）**
   文档中应能据此直接开工，至少覆盖或等价覆盖：
   - 与 PRD 对应范围一致的需求边界（做/不做）
   - UI 区块与关键交互、必要动效或状态说明（含响应式/可访问性若有要求）
   - 状态矩阵或加载/空/错/成功等关键状态
   - 埋点或观测要求（若 PRD 有要求）
   - 计划新增或修改的 **源文件/模块清单**（或明确引用已有模块改造点）
   - 依赖的接口/数据流若在实现前必须冻结，文档中已有说明或指向契约只读结论

   若上述任一类信息 **大量缺失** 且无法从现有文档与只读契约中 **合理补全**（仍需主观编造架构/接口）→ **门禁不通过**。

   **0.3 与项目规范对齐**
   - 快速对照 `$TECH_DESIGN_RULES`（若存在）：文档性质应符合项目对技术方案的期望。
   - 若项目另有 `$SOP_FEATURE_DEV` 等 SOP，一并核对是否要求额外章节。
   - UI 与设计规范对齐 `$DESIGN_RULES`（及项目内 Tailwind/CSS 变量约定）。

   **0.4 不通过时的处理（硬中断）**
   - **停止** 本 Skill 中步骤 1 及之后的实现类工作。
   - 向用户输出：**门禁结论**、**缺失项清单**、**建议的 PRD/截图文件路径或 Figma 链接**。
   - **优先** 引导并执行 **`web-tech-design-skill`**（提供 PRD、截图文件路径或 Figma 链接、模式 `init`/`iterate` 与模块范围），产出或补齐页面/模块技术文档后，再重新从步骤 0 执行本 Skill。
   - 仅当用户 **书面明确** 接受在无完整技术方案下开发并自担返工风险时，才可记录该例外后继续；否则默认不进入编码。

## TDD 铁律（贯穿步骤 1–6）

```
禁止在写出失败测试之前编写任何生产代码。
```

实现每一段逻辑均遵循 **RED → GREEN → REFACTOR** 循环：
1. **RED** — 写一个描述期望行为的最小测试，运行确认它**失败**且失败原因正确（功能缺失而非语法错误）。
2. **GREEN** — 写最少的生产代码使测试通过；不超出测试要求的范围。
3. **REFACTOR** — 保持测试全绿的前提下消除重复、改善命名；不新增行为。

若某步骤中难以先写测试（纯 CSS 布局叶子组件等），可退化为"先写断言驱动的快照基准"，但这是例外而非默认。

---

1. **技术设计审查 → 提取 UI 实现清单**

   本步的目标不是"粗扫一遍技术方案"，而是**把技术方案拆解为可逐项勾选的 UI 实现清单**——后续每个开发步骤都要回查这份清单，确保没有遗漏。

   **1.1 通读技术方案，提取以下维度的条目**
   - **UI 区块与布局**：页面拆分了哪些区块、组件层级关系、响应式断点要求
   - **交互行为**：点击/滑动/输入等用户操作及其预期响应（含动效描述）
   - **状态矩阵**：每个区块的加载态、空态、错误态、成功态、禁用态等，逐一列出
   - **样式规格**：技术方案或设计稿中明确的间距、字号、颜色、圆角、阴影、层级等
   - **埋点/可观测性**：需要在 UI 层埋入的事件或指标
   - **文件/模块清单**：计划新增或修改的源文件路径

   **1.2 Figma/设计稿精确数据获取（有设计引用时必须执行）**
   若技术方案中包含 Figma 链接、设计截图文件路径或引用了 `$DESIGN_RULES`：
   - 调用 **`figma-mcp-skill`** 提取精确设计数据（布局结构、间距、颜色 token、字体、圆角、图标分类等）
   - 将提取到的设计 token 与技术方案中的样式描述合并，形成**量化的样式基准**（如 `padding: 16px`、`color: var(--primary-500)`），而非模糊描述
   - 若设计稿中存在 UI 图片资源（图标、按钮背景等），按 `figma-mcp-skill` 的资源分类流程处理导出

   **1.3 输出 UI 实现清单**
   将上述条目整理为结构化清单（可以在心智中维护，不必写文件），格式参考：
   ```
   □ [区块] 顶部导航栏 — 固定定位，高度 56px，背景 #FFFFFF，底部 1px 分割线 #E5E5E5
   □ [交互] 搜索框获取焦点时展开到全宽，300ms ease-in-out
   □ [状态] 列表空态 — 显示空态插画 + "暂无数据" 文案
   □ [埋点] 卡片点击 → track('card_click', { id })
   ...
   ```
   此清单贯穿后续步骤 3–7，每完成一个条目在心智中标记 ✓。

2. **基础设施检查**
   检查 API 客户端、类型、共享组件、路由、主题/CSS 变量、Mock 数据是否齐备；缺失先补齐。

3. **数据与状态层（TDD + 状态矩阵对齐）**
   - **RED**：委托 `web-write-tests-skill` 为每个数据行为（加载、分页、刷新、错误恢复、缓存失效等）编写单元测试（Jest/Vitest + Mock，或 MSW 拦截），运行确认失败。
   - **GREEN**：按项目约定（React Query / SWR、Zustand、Redux、Server Actions 等）写最少实现使测试通过。
   - **REFACTOR**：消除重复，保持测试全绿。
   每个状态分支独立走一次 RED-GREEN-REFACTOR，不要批量实现后补测试。

   **设计对齐检查点**：完成本步后，回查步骤 1 的 UI 实现清单中 `[状态]` 类条目——技术方案中列出的每一个状态分支（加载/空/错/成功/禁用等）是否都有对应的数据层支撑？缺失的状态在这里补齐，不要留到 UI 层。

4. **UI 组件开发（TDD + 逐组件设计对照）**

   本步是 UI 还原度的核心环节。每实现一个组件，都要回查步骤 1 提取的 UI 实现清单和设计数据，确保不遗漏细节。

   **4.1 开发流程**
   - 优先为有行为逻辑的组件（条件渲染、事件响应、状态驱动样式）委托 `web-write-tests-skill` 编写 RTL 交互测试，确认失败后再实现。
   - 纯视觉叶子组件可先实现后补快照基准（作为回归防护）。
   - 先叶子组件后组合组件；可复用模式放入共享组件库目录；保持向后兼容。

   **4.2 逐组件设计对齐（每个组件完成后必须执行）**
   每完成一个组件的实现，立即对照以下维度检查：
   - **结构**：DOM 层级是否与技术方案的组件拆分一致？是否遗漏了子元素（图标、徽标、分割线等）？
   - **样式**：间距、字号、颜色、圆角、阴影是否使用了步骤 1.2 提取的精确设计 token？避免"看起来差不多就行"的凭感觉写法——用具体数值或变量。
   - **交互**：技术方案中该组件涉及的交互行为（点击、悬浮、聚焦、长按等）是否全部实现？动效参数（时长、缓动函数）是否对齐？
   - **状态**：该组件的所有状态变体（技术方案状态矩阵中涉及的）是否都有对应渲染分支？
   - **响应式**：若技术方案要求多断点适配，是否已处理？

   发现遗漏时当场补齐，不要"先往后做回头再补"——经验表明回头补的遗漏率极高。

5. **页面/路由集成（含全局设计对齐）**

   组装布局、状态切换、导航与 SEO/元信息（若适用）；列表触底加载、空态/错误态行为正确。
   集成阶段若引入新的条件分支，应委托 `web-write-tests-skill` 补写对应集成测试（先失败再通过）。

   **页面级设计对齐检查点（集成完成后必须执行）**
   此时所有组件已组装到页面上，需要从页面整体视角做一次全面对照：
   - **布局与间距**：页面整体布局（header/content/footer、侧边栏等）是否与技术方案一致？各区块间的间距是否符合设计规格？
   - **交互流程完整性**：技术方案 §交互流程/流程图 中列出的所有用户操作路径，在集成后是否可以完整走通？逐条核对。
   - **状态矩阵覆盖**：拿出步骤 1 中的状态矩阵，逐行确认每个状态在页面上均有正确表现——这是遗漏率最高的环节。
   - **跨组件联动**：组件之间的数据/事件传递是否按技术方案的数据流设计实现？（如筛选器改变 → 列表刷新 → 空态展示）
   - **埋点**：步骤 1 中列出的 `[埋点]` 条目是否已全部埋入？

   将尚未勾选的清单条目在此补齐。如果发现需要回改某个组件，回到步骤 4 修改后再重新验证集成。

6. **测试与构建验证**
   步骤 3–5 中已通过 TDD 积累的测试构成主体；本步按 **`web-rd-testing-skill`** 补全：
   - 委托 **`web-test-validate-skill`** 校验测试覆盖完整性（react loop，最多 3 次）
   - 已由 TDD 覆盖的 **模块单元测试**（关键逻辑、数据层、组件/RTL）
   - **功能集成测试** 与 **可选 Maestro E2E**（Maestro）
   - 运行 `lint`、类型检查及相关测试命令，确认无新增问题与关键回归；输出 `web-rd-testing-skill` 要求的测试结论结构。

7. **视觉校验（推荐执行，有设计稿引用时应执行）**
   对照设计稿检查间距、字号、颜色、圆角、层级、响应式断点与交互可达性。

   - 有设计稿引用（Figma 链接或截图）时，执行 **`web-ui-fidelity-test-skill`** 做系统化逐项对比与修复
   - 即使不执行完整保真度校验，也应在浏览器中打开页面逐屏与设计稿/截图比对，确认步骤 1 UI 实现清单的所有条目已全部交付
   - 最终确认：步骤 1 提取的 UI 实现清单中是否还有未勾选项？有则补齐或在输出中标注为「已知差异」并说明原因

## 输出格式

**若步骤 0 未通过（中断）**
1. 门禁结论与缺失项
2. 拟采用的 PRD / 截图文件路径或 Figma 链接 / 模块范围（供设计 Skill 使用）
3. 下一步：执行 `web-tech-design-skill` 的明确动作说明（不写代码）

**若步骤 0 通过（正常交付）**
1. 问题/需求重述
2. 关联文档（PRD + 页面技术文档）
3. 实现方案（关键设计决策）
4. 改动文件清单
5. 测试与验证结果
6. UI 实现清单完成情况（全部完成 / 有遗留项及原因）
7. 风险与后续建议
