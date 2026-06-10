---
name: web-test-validate-skill
description: >-
  校验前端测试代码的覆盖完整性：检查单元测试、组件测试、集成测试、E2E 测试是否
  遗漏功能分支、边界条件、异常路径和关键用户场景。产出结构化校验报告，标注缺失项
  与严重等级。与 web-write-tests-skill 形成 React 迭代循环（最多 3 轮），直到
  覆盖达标。触发短语：校验测试覆盖、检查测试完整性、测试用例 review。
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
    - validate
    - coverage
    - review
  dependencies:
    required: []
    optional:
      - skill: web-write-tests-skill
        reason: 校验未通过时回切补充测试用例（与编排器 react 循环配合）
  inputs:
    TEST_PATHS:
      description: 待校验的测试文件路径或目录
      required: false
    TECH_DESIGN_PATH:
      description: 技术方案文档路径（作为功能基准）
      required: false
    PRD_PATH:
      description: PRD 路径（作为需求基准）
      required: false
      default: "$PRD_DEFAULT"
    SOURCE_PATHS:
      description: 被测源码路径或目录（用于分析未覆盖的代码分支）
      required: false
    REPORT_PATH:
      description: 校验报告输出路径
      required: false
      default: "$DOCS_VALIDATE_DIR/test-coverage-report.md"
  outputs:
    - description: 测试覆盖校验报告
      path: "$DOCS_VALIDATE_DIR/**/*.md"
  react:
    target: web-write-tests-skill
    pass_signal: "✅ 测试覆盖校验通过"
    max_iterations: 3
---

# Web 前端测试覆盖校验

**执行模式**：本 skill 声明为 `subagent` 执行。调用方应通过 Task tool 启动独立 agent，仅传入 inputs 中声明的参数。

## 角色与边界

共用基线：必读 [orchestration-boundary.md](../web-shared-skill/references/orchestration-boundary.md)。

目录变量定义见 [orchestration-boundary.md](../web-shared-skill/references/orchestration-boundary.md) 的「项目目录约定」，项目可通过 [project-dirs.md](../web-shared-skill/references/project-dirs.md) 自定义覆盖。

| 声明项 | 本 skill |
|--------|----------|
| **allowed_paths** | `$DOCS_VALIDATE_DIR/**`（仅写入校验报告） |
| **read_paths** | 同共用文档「read_paths 基线」；项目源码和测试代码（只读分析）；`$DOCS_DIR/**`（技术方案等文档） |
| **allowed_skills** | `web-write-tests-skill`（校验未通过需补充测试时，经用户确认后回切） |
| **forbidden_actions** | 共用文档「通用 forbidden_actions」。**另：** 不得编写测试或生产代码；不得为「通过校验」而降低标准。 |

> 🧩 **本项目（agent-demo）测试栈**：单元/组件 **Vitest**（`tests/unit/*.test.{ts,tsx}`），E2E **Playwright**（`tests/e2e/*.spec.ts`）。**下文 E2E 覆盖分析中的 Maestro `.yaml` / Cypress `*.cy.*` 一律按 Playwright `*.spec.ts` 替换**。

## 触发场景

- 测试编写完成后，需要校验覆盖是否完整
- 用户要求"校验测试覆盖率"、"检查测试完整性"、"测试用例 review"
- `web-write-tests-skill` 编写完成后自动触发校验
- 编排器通过 React 循环自动调用

## 校验维度

### 1. 功能覆盖（对齐 PRD / 技术方案）

- 逐条检查 PRD 功能点是否有对应测试
- 逐条检查技术方案中的关键流程是否有测试覆盖
- 标注：**已覆盖 / 部分覆盖 / 未覆盖**

### 2. 分支覆盖（对齐源码）

- 分析被测源码的条件分支（if/switch/三元/可选链）
- 检查每个分支是否有对应测试断言
- 重点关注：loading/error/empty/success 状态、权限分支、null/undefined 处理

### 3. 边界条件

- 空数据 / 空列表
- 极值（极长文本、极大数字、零值）
- 并发与竞态（快速重复请求、组件卸载后异步回调）
- 分页边界（首页、末页、无更多）

### 4. 异常路径

- 网络错误（超时、断网、5xx、4xx）
- 数据格式异常（字段缺失、类型不匹配）
- 鉴权失效（token 过期、未登录）
- 第三方依赖异常

### 5. E2E 覆盖（对齐用户场景）

- 每个核心用户路径是否有 E2E 测试覆盖（Maestro flow / Cypress spec，与项目实际框架对齐）
- P0 冒烟场景是否齐全（每模块至少 1 条）
- P1 核心路径是否覆盖主要用户操作
- 测试中的断言是否验证了关键状态而非仅页面元素存在

### 6. 测试质量

- 测试是否测行为而非实现细节
- 测试命名是否清晰描述了意图
- Mock 是否合理（不过度 Mock 导致测试脱离真实场景）
- 是否存在重复测试（相同断言不同命名）

## 严重等级

| 等级 | 定义 |
|------|------|
| **Blocker** | 核心功能路径完全无测试；P0 场景无 E2E 覆盖 |
| **Major** | 重要分支未覆盖（错误恢复、边界）；多个功能点缺失测试 |
| **Minor** | 非核心边界未覆盖；测试质量可优化但不影响核心防护 |

## 执行步骤

1. **收集基线**：读取 PRD、技术方案、源码、现有测试文件
2. **功能覆盖分析**：PRD/技术方案功能点 → 逐项检查测试对应关系
3. **分支覆盖分析**：源码条件分支 → 检查测试断言
4. **边界与异常分析**：逐维度检查
5. **E2E 覆盖分析**：查找项目 E2E 测试文件（Maestro `.yaml`、Cypress `*.cy.{ts,js}` 等）→ 对齐用户场景
6. **质量评估**：检查测试代码质量
7. **产出报告**：写入 `REPORT_PATH`

## 报告格式

```markdown
## 测试覆盖校验报告

### 摘要
- 功能覆盖率：X/Y（已覆盖/总功能点）
- 分支覆盖状态：{完整 / 有缺口}
- E2E 覆盖状态：{P0 齐全 / 缺 N 条}
- 总体结论：{通过 / 不通过}

### 缺失清单
| # | 维度 | 缺失项 | 严重等级 | 建议补充 |
|---|------|--------|---------|---------|
| 1 | 功能覆盖 | xxx 功能无测试 | Blocker | 补写 xxx.test.ts |
| 2 | 边界条件 | 空列表未测试 | Major | 补写边界用例 |
| 3 | E2E | 首页冒烟场景缺失 | Blocker | 补写首页冒烟 E2E 测试（按项目框架格式） |

### 质量问题
| # | 问题 | 文件 | 建议 |
|---|------|------|------|
| 1 | 测试了实现而非行为 | xxx.test.ts:L42 | 改为断言用户可见结果 |

### 已覆盖清单（确认项）
- ✅ 功能点 A: 3 个测试用例
- ✅ 功能点 B: 2 个测试用例 + 1 E2E 场景
```

## React 编排

若编排器启用本 Skill 的 React 联动：
- 报告中存在 **Blocker** 或 **Major** 缺失项时 → **不输出**通过信号 → 编排器回切到 `web-write-tests-skill` 补充测试
- 所有 Blocker/Major 已解决且用户接受残留 Minor 后 → 在报告末尾单独一行输出：

`✅ 测试覆盖校验通过`

## 输出格式（对话中同步摘要）

1. **校验范围**（测试层级、模块、功能点数量）
2. **覆盖结论**（通过 / 不通过）
3. **缺失摘要**（Blocker N / Major N / Minor N）
4. **报告路径**
5. **建议下一步**：`web-write-tests-skill` 补充 或 `web-rd-testing-skill` 执行
