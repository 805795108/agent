---
name: web-issue-fix-skill
description: >-
  Web 前端 Issue 修复工作流。支持从 Jira 链接、口头描述、截图或其他 skill 输入
  Bug 信息，完成问题分析、本地修复与测试验证。触发短语包括：修复 Issue、Jira 链接
  修复、按截图修复、修 Bug 并验证。
license: MIT
metadata:
  author: kker
  version: "2.0"
  created: 2026-04-15
  last_reviewed: 2026-04-15
  review_interval_days: 90
  domain: web
  tags:
    - web
    - jira
    - issue
    - bugfix
  dependencies:
    required:
      - skill: web-fix-bug-ui-skill
        reason: Bug/UI 类 Issue 的分析与修复主路径，Issue 修复流程必须委托本 skill 完成实际诊断与代码修复
    optional:
      - skill: web-rd-testing-skill
        reason: 修复后 lint/类型检查、单测/集成/可选 Maestro E2E 结论
      - skill: web-ui-fidelity-test-skill
        reason: UI 类 Issue 修复后与设计稿复验
  inputs:
    ISSUE_URL:
      description: Jira Issue 链接（如 https://jira.example.com/browse/PROJ-123）
      required: false
    ISSUE_KEY:
      description: Jira Issue Key（如 PROJ-123，与链接二选一或同时提供）
      required: false
    SYMPTOM:
      description: 口头描述、截图说明或其他 skill 传入的 Bug 上下文
      required: false
  outputs:
    - description: 修复涉及的前端源码与测试
      path: "**"
---

# Web 前端 Issue 修复工作流

## 角色与边界

共用基线：必读 [orchestration-boundary.md](../web-shared-skill/references/orchestration-boundary.md)。

目录变量定义见 [orchestration-boundary.md](../web-shared-skill/references/orchestration-boundary.md) 的「项目目录约定」，项目可通过 [project-dirs.md](../web-shared-skill/references/project-dirs.md) 自定义覆盖。

| 声明项 | 本 skill |
|--------|----------|
| **allowed_paths** | 项目前端工程根及其子目录（Issue 修复涉及的源码、测试、前端侧文档等） |
| **read_paths** | 同共用文档「read_paths 基线」；Jira Issue 信息按工具规范只读 |
| **allowed_skills** | `web-fix-bug-ui-skill`（分析修复主路径）、`web-rd-testing-skill`（lint/类型检查与单测/集成/可选 Maestro E2E）、`web-ui-fidelity-test-skill`（UI 类 Issue 修复后复验） |
| **forbidden_actions** | 共用文档「通用 forbidden_actions」 |

## 触发场景

- 用户提供 **Jira 链接**并要求修复前端 Issue
- 用户给出 **Jira Issue Key**（如 `PROJ-123`）并要求修复
- 用户 **口头描述** Bug 现象或提供 **截图**，要求排查修复
- 其他 skill（如 `web-fix-bug-ui-skill`）将 Bug 上下文传入本 Skill

## 输入类型

### 1) Jira Issue

- 通过 Jira 链接或 Issue Key 获取：标题、描述、复现步骤、优先级、附件（截图/视频）
- 提取可定位线索：页面/路由、组件、操作步骤、预期与实际行为
- 信息缺失时追问最小必要补充

### 2) 口头描述 / 截图

- 从文字中抽取关键词：页面、动作、前后状态、实际结果、期望结果
- 从截图中识别视觉症状
- 生成"最短复现路径"与高概率根因方向

### 3) 其他 Skill 传入

- 接收 `web-fix-bug-ui-skill` 或编排器传递的 Bug 上下文（根因、复现条件、期望行为）
- 直接进入修复流程，跳过信息收集步骤

## 联动编排（跨 Skill）

- 崩溃、交互异常、布局错位、视觉不一致时，优先联动 `web-fix-bug-ui-skill`
- UI 改动（样式、布局、组件状态）时，修复完成后应联动 `web-ui-fidelity-test-skill`
- 同时含功能缺陷与视觉偏差时，顺序建议：
  1. `web-fix-bug-ui-skill`（功能与逻辑）
  2. `web-ui-fidelity-test-skill`（UI 对齐与复验）

## 执行步骤

1. **获取 Issue 信息**
   从 Jira 链接/Key 读取 Issue 详情，或从口头描述/截图中提取关键信息。确认：复现路径、预期行为、实际行为、优先级。

2. **本地分析与修复**
   在前端工程目录定位根因并实施最小修复；必要时补充测试。UI 类问题按联动规则执行 `web-fix-bug-ui-skill`。

3. **测试验证**
   按 **`web-rd-testing-skill`** 执行：以修复 diff 或用户指定范围为输入，运行 **lint、类型检查、单测/集成/可选 Maestro E2E**，确保无新增回归。若涉及 UI，追加 `web-ui-fidelity-test-skill` 并记录复验结论。

## 质量要求

- 修复范围最小化，不混入无关改动
- 不跳过测试与验证结论
- 修复结果需关联原始 Issue（Jira Key 或链接）

## 输出格式

1. **Issue 摘要**（Jira Key、标题、复现条件）
2. **根因结论**
3. **修复方案与改动文件**
4. **测试验证结果**
