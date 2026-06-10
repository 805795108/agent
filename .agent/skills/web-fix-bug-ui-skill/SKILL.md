---
name: web-fix-bug-ui-skill
description: >-
  Diagnose and fix Web frontend bugs or UI anomalies from issue links/text
  descriptions/UI screenshots. Use this skill whenever users mention Web/browser
  crashes, layout glitches, visual mismatches, hydration or CSR/SSR issues,
  interaction bugs, regressions, or ask to "修复", "排查", "对齐设计", even if they
  only provide an issue, a short text description, or an image.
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
    - bugfix
    - ui
    - debug
    - frontend
  dependencies:
    required: []
    optional:
      - skill: web-rd-testing-skill
        reason: 修复后单测/集成/可选 Maestro E2E 与 lint/类型检查回归
      - skill: web-ui-fidelity-test-skill
        reason: 含 UI 结构/样式改动时后置保真校验
      - skill: web-issue-fix-skill
        reason: 修完需走 Jira Issue 修复闭环时
      - skill: web-write-tests-skill
        reason: TDD RED 阶段编写回归测试
      - skill: figma-mcp-skill
        reason: UI Bug 修复时，通过 MCP 获取设计稿数据确认正确的视觉规格
  inputs:
    ISSUE_REFERENCE:
      description: Issue 链接、编号或标题（若有）
      required: false
    SYMPTOM:
      description: 现象、复现步骤或截图说明的文字摘要
      required: false
  outputs:
    - description: 修复涉及的前端源码与测试（若有）
      path: "**"
---

# Web 前端 Bug / UI 异常修复

## 角色与边界

共用基线：必读 [orchestration-boundary.md](../web-shared-skill/references/orchestration-boundary.md)。

目录变量定义见 [orchestration-boundary.md](../web-shared-skill/references/orchestration-boundary.md) 的「项目目录约定」，项目可通过 [project-dirs.md](../web-shared-skill/references/project-dirs.md) 自定义覆盖。

| 声明项 | 本 skill |
|--------|----------|
| **allowed_paths** | 项目前端工程根及其子目录（含工程源码、测试、前端侧文档等） |
| **read_paths** | 同共用文档「read_paths 基线」 |
| **allowed_skills** | `web-rd-testing-skill`（修复后单测/集成测/可选 Maestro E2E 与 lint/类型检查；输入可为 diff / 手动范围 / 全量）、`web-ui-fidelity-test-skill`（含 UI 结构/样式改动时的后置保真度校验）、`web-issue-fix-skill`（用户明确要求走 Jira Issue 修复闭环时）、`web-write-tests-skill`（TDD RED 阶段委托编写回归测试） |
| **forbidden_actions** | 共用文档「通用 forbidden_actions」。**另：** 在文档冲突/未定义场景未获用户确认前，不得擅自按单方理解改需求或设计。 |

用于在前端工程里快速完成：**问题理解 → 根因定位 → 代码修复 → 验证回归**。

## 触发场景

- 用户给出 issue（链接、编号、标题、截图）并要求修复
- 用户只给一句文字，例如"弹窗在 Safari 下错位"
- 用户只给 UI 图片，要求"按图修复"或"对齐设计稿"
- 用户提到白屏、水合不一致、布局错位、状态不同步、主题样式错误、路由异常

## 联动编排（跨 Skill）

- 若问题来源于 Jira Issue，完成本 Skill 后回到 `web-issue-fix-skill` 闭环
- 若修复涉及 UI 结构或样式改动（间距、字号、颜色、圆角、层级、导航、组件状态），修复后应执行 `web-ui-fidelity-test-skill`
- 若仅为纯逻辑问题且无 UI 改动，可跳过 `web-ui-fidelity-test-skill`，但需在结果中明确说明原因

## 输入类型与处理

### 1) Issue 输入

- 读取现象、期望、复现步骤、环境（浏览器、分辨率、移动端/PWA）、优先级
- 拆成可定位线索：路由、组件、状态、网络、并发、SSR/CSR 边界
- 信息缺失时追问最小必要补充

### 2) 文字描述输入

- 抽取关键词：页面、动作、前后状态、实际结果、期望结果
- 生成"最短复现路径"
- 给出 2～4 个高概率根因方向，并按证据成本排序

### 3) UI 图片输入

- 识别视觉症状：间距、字号、颜色、层级、对齐、点击区、暗色模式、安全区（移动端 Web）
- 对照 `$DESIGN_RULES` 与项目设计 token
- 将视觉问题映射到常见前端错误源（CSS 层叠、flex/grid、定位、viewport、字体加载、条件渲染、z-index、overflow）

## 执行流程

### Step 0：文档关联（收到问题后立即执行）

- 必须先关联并阅读：
  - PRD：对应需求与预期交互（如 `$PRD_DEFAULT`）
  - 模块技术方案：前端文档目录、`$CONTRACTS_DIR/`（只读）
  - 涉及 UI 时：设计稿截图或 Figma 链接 + `$DESIGN_RULES`
- 输出"上下文对齐结论"：**需求偏差**、**实现缺陷**、或**设计还原偏差**。
- **冲突或未定义时必须提醒用户**（改代码前显式抛出）：
  - **冲突**：issue/截图/口头描述与 PRD、技术方案、设计稿不一致
  - **未定义**：场景在 PRD/方案/设计稿中无明确约定
- 存在冲突时先等用户确认优先级（PRD / 设计 / issue），未确认前只做排查与可选方案。

### Step 1：证据化

- 明确 **复现条件**、**预期行为**、**实际行为**
- 在代码库内定位候选文件（页面、布局、数据层、全局样式）
- 记录待验证假设，避免盲改

### Step 2：缩小范围并找到根因

优先验证大类问题：

1. 数据/缓存与请求时序（含 stale、race）
2. SSR/CSR 与水合不一致
3. CSS 层叠、容器查询、响应式断点
4. 路由与滚动恢复、焦点管理、可访问性
5. 第三方脚本或字体导致的布局偏移（CLS）

每次验证一个假设，保留证据（代码位置、Network、控制台、前后截图）。

### Step 3：最小修复（TDD）

**禁止在写出失败测试之前修改生产代码。**

1. **RED** — 委托 `web-write-tests-skill` 编写一个能够精确复现该 Bug 的最小回归测试（Jest/Vitest + RTL，或 MSW 拦截请求；聚焦于 Bug 表现的具体断言）；运行确认测试**失败**且失败原因与 Bug 一致。
2. **GREEN** — 做最小影响面的修复使测试通过；优先：回归风险低、可测试性高、与现有架构一致；复杂逻辑处可补简短注释。
3. **REFACTOR** — 保持测试全绿的前提下清理临时代码；不新增行为。

> 若 Bug 属于纯 CSS 视觉偏差（间距/颜色）且无法直接断言，可退化为快照基准对比（先记录期望快照相当于 RED，修正后更新为 GREEN），但仍需经过失败-通过的验证循环。

### Step 4：验证与回归

- 至少：目标场景 + 1 个邻近场景 + 1 个边界（Step 3 的 TDD 测试已覆盖目标场景，含主流浏览器或项目要求的环境）
- 按 **`web-rd-testing-skill`** 执行完整自动化回归：以本次修复 diff 或用户指定范围为输入，运行 **单元/组件测试、集成测、可选 Maestro E2E**，确认无新增回归
- 含 UI 改动时执行 `web-ui-fidelity-test-skill` 并输出复验结论

## 输出格式

1. **问题重述**
2. **关联文档**（PRD、技术方案、设计稿若涉及 UI）
3. **冲突与文档缺口提醒**（无则写「无」）
4. **根因结论**
5. **修复方案**
6. **改动清单**
7. **验证结果**
8. **后续建议**（可选）

## UI 修复专项检查清单（Web）

- 设计基准与 `$DESIGN_RULES` 一致（逻辑宽度、间距网格、主色与背景）
- 可点击目标足够大（建议 ≥ 44×44 CSS px 等效触控友好区）
- 响应式：关键断点下无溢出、无不可读缩字
- 对比度与焦点环（键盘导航）
- 播放类覆盖层：若设计约定白字+阴影，需在复杂背景上可读
- 避免仅依赖 hover 暴露关键操作（触控设备）

## 常见陷阱（优先排查）

- 仅某浏览器异常：CSS 兼容、Safari flex/grid、滚动容器
- 刷新后正常、路由切换异常：缓存键、key、布局保留状态
- 水合报错：服务端与客户端输出不一致、浏览器 API 在 SSR 中使用不当
- "看起来对但点不到"：透明层覆盖、`pointer-events`、堆叠上下文

## 协作原则

- 缺信息时要最小必要信息
- 不确定项标注为假设，不伪造结论
- **文档冲突或未定义**时先提醒用户，**不得静默改需求或设计**
