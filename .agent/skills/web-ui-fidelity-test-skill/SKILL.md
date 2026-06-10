---
name: web-ui-fidelity-test-skill
description: >-
  Verify and fix Web frontend UI fidelity against 截图/Figma designs with a strict
  extract-compare-fix-validate-report workflow.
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
    - ui
    - fidelity
    - figma
    - design
  dependencies:
    required: []
    optional:
      - skill: web-fix-bug-ui-skill
        reason: 差异属功能/状态/逻辑时先修复再回本 Skill 复验
      - skill: figma-mcp-skill
        reason: UI 保真度校验时，通过 MCP 获取设计稿精确数据作为基准（替代截图）
  inputs:
    TARGET_ROUTE:
      description: 目标路由或设计稿节点/帧标识
      required: false
    PEN_REFERENCE:
      description: 设计稿截图或 Figma 链接
      required: false
  outputs:
    - description: 为对齐设计而修改的前端实现与样式文件
      path: "**"
---

# Web 前端 UI 保真度校验与修复

**执行模式**：本 skill 声明为 `subagent` 执行。调用方应通过 Task tool 启动独立 agent，仅传入 inputs 中声明的参数。

## 角色与边界

共用基线：必读 [orchestration-boundary.md](../web-shared-skill/references/orchestration-boundary.md)。
目录变量定义见 [orchestration-boundary.md](../web-shared-skill/references/orchestration-boundary.md) 的「项目目录约定」，项目可通过 [project-dirs.md](../web-shared-skill/references/project-dirs.md) 自定义覆盖。

| 声明项 | 本 skill |
|--------|----------|
| **allowed_paths** | 项目前端工程根及其子目录（保真度修复仅限前端实现相关文件及 `$DOCS_DIR/**` 若需记录结论） |
| **read_paths** | 同共用文档「read_paths 基线」；如需对齐接口展示可只读 `$CONTRACTS_DIR/**`（**不得**改契约） |
| **allowed_skills** | `web-fix-bug-ui-skill`（差异判定为功能/状态/逻辑问题时回切，修复后再回到本 Skill 复验） |
| **forbidden_actions** | 共用文档「通用 forbidden_actions」。**另：** 不得在设计稿未定义处擅自新增界面元素。 |

用于逐页面/路由对比截图/Figma 与 Web 实现（React/Vue 等），完成差异定位、修复与报告。

## 触发场景

- 用户要求"Web UI 校验/还原度/对齐设计稿"
- 用户给出页面截图并要求按设计修复
- 用户要求输出页面 UI 保真度报告

## 联动编排（跨 Skill）

- 常作为 `web-fix-bug-ui-skill` 的后置校验
- 可作为 `web-issue-fix-skill` 的 UI 复验步骤
- 若差异来自功能逻辑而非纯样式，回切 `web-fix-bug-ui-skill` 后再回到本 Skill 复验

## 执行步骤

1. **提取设计规范**
   获取设计稿截图与规格，提取结构、尺寸、间距、颜色、字体、圆角、图标等参数。

2. **逐项对比代码**
   对照组件与样式实现：DOM/组件结构、导航/页头、padding/margin、字体、颜色、圆角、图标、Tab/底部栏、分割线、响应式断点。

3. **实施修复**
   先结构后样式；不新增设计稿不存在元素；将重复样式沉淀到 token（CSS 变量、Tailwind 主题扩展或项目约定方式）。

4. **视觉验证**
   在浏览器中打开目标路由（含项目要求的分辨率/设备模拟），截图与设计稿对比；必要时多浏览器 spot check。

5. **输出报告**
   记录设计规格、问题清单、修复方式、改动文件、复验结果与剩余风险。

## 修复原则

- 最小影响面，不做无关重构
- 系统/库组件不满足设计时封装项目内组件
- 尺寸与间距优先走统一 token，减少魔法数字

## 输出格式

1. 页面与设计节点信息
2. 差异清单（设计值 vs 代码值）
3. 修复说明与改动文件
4. 二次校验结果
5. 未修复项与原因
