---
name: web-tech-design-validate-skill
description: >-
  Validate Web frontend technical design docs: architecture consistency, PRD/
  截图/Figma alignment, requirement coverage. Check **document structure and AI-only
  estimation** against fe-tech-doc-aligned outline (see web-tech-design-skill
  references/tech-doc-structure). Optional: test/server design cross-checks.
  Produces severitized report; react loop with web-tech-design-skill. Triggers:
  技术方案校验、门禁、与 PRD 对齐、方案 review。
license: MIT
metadata:
  author: kker
  version: "1.1"
  created: 2026-04-15
  last_reviewed: 2026-04-15
  review_interval_days: 90
  domain: web
  tags:
    - web
    - tech-design
    - validate
    - review
    - prd
    - architecture
    - frontend
  dependencies:
    required:
      - skill: web-tech-design-skill
        reason: 校验对象为技术方案文档，必须由 web-tech-design-skill 产出后才可执行校验（react 循环对端）
    optional: []
  inputs:
    PRD_PATH:
      description: 作为需求权威基准的 PRD 路径
      required: true
      default: "$PRD_DEFAULT"
    SYSTEM_ARCH_DESIGN_PATH:
      description: 整体前端系统架构或基线文档路径（如路由/渲染/数据层分层说明）
      required: false
      example: "$DOCS_ARCH_DIR/system.md"
    MODULE_TECH_DESIGN_PATH:
      description: 待校验的模块/路由技术方案路径（可多个，逗号分隔）
      required: false
    MODULE_SCOPE:
      description: 本次校验覆盖的路由/模块/需求范围（若未给具体文件路径时用）
      required: false
    PEN_REFERENCE:
      description: 用于 UI/交互对齐的截图文件路径或 Figma 链接（可选）
      required: false
    CLIENT_TEST_DESIGN_PATH:
      description: 可选 — 测试侧技术方案（用例边界、Maestro 范围、Mock 策略）路径
      required: false
    SERVER_TECH_DESIGN_PATH:
      description: 可选 — 服务端技术方案路径，用于 BFF/API、错误模型等交叉校验
      required: false
    EXTRA_REFERENCE_PATHS:
      description: 可选 — 其他参与多方校验的文档路径，逗号分隔
      required: false
    REPORT_PATH:
      description: 校验报告 Markdown 输出路径
      required: false
      default: "$DOCS_VALIDATE_DIR/web-tech-design-validate-report.md"
  outputs:
    - description: 结构化校验报告（严重等级、矛盾/缺失/待确认项、是否建议进入开发）
      path: "$DOCS_VALIDATE_DIR/**/*.md"
  react:
    target: web-tech-design-skill
    pass_signal: "✅ Web 技术方案校验通过"
    max_iterations: 3
---

# Web 前端技术方案校验（系统架构 · 模块方案 · PRD · 设计稿）

## 角色与边界

执行本 Skill 时以只读校验为主，**仅**写入校验报告与 `allowed_paths` 内文档。共用基线：必读 [orchestration-boundary.md](../web-shared-skill/references/orchestration-boundary.md)。
目录变量定义见 [orchestration-boundary.md](../web-shared-skill/references/orchestration-boundary.md) 的「项目目录约定」，项目可通过 [project-dirs.md](../web-shared-skill/references/project-dirs.md) 自定义覆盖。

| 声明项 | 本 skill |
|--------|----------|
| **allowed_paths** | 项目前端工程根及其子目录（读技术文档；**写入**仅限 `$DOCS_VALIDATE_DIR/**` 及用户显式指定的报告路径） |
| **read_paths** | 同共用文档「read_paths 基线」 |
| **allowed_skills** | `web-tech-design-skill`（校验未通过需修订方案时，经用户确认后回切） |
| **forbidden_actions** | 共用文档「通用 forbidden_actions」。**另：** 不得为「通过校验」而编造 PRD/设计稿/架构内容；在 Blocker 未处理时不得宣称「已覆盖全部需求」。 |

**回报**：按「角色（web）/ 变更文件（报告路径）/ 使用 skill / 风险」四段输出。

**文档形态对照**：校验技术方案正文时，必读 [expected-doc-quality.md](references/expected-doc-quality.md)（与 `fe-tech-doc-creator` / `web-tech-design-skill` 的 `tech-doc-structure` 对齐的 **章节完整性** 与 **仅 AI 编码估时** 口径）。

## 触发场景

- 前端系统架构与模块/路由技术方案已写出，需 **门禁式评审** 再进入开发
- 用户要求「技术方案校验 / 与 PRD 对齐 / 与截图/Figma 一致 / 架构一致性」
- 已提供 **测试方案 / 服务端方案**，需 **多方交叉** 输出统一结论

## P0 — 最低门禁（必须执行并写入报告）

对 **模块技术方案** 与 **整体系统架构设计**、**PRD**、**设计稿（截图或 Figma，若范围涉及 UI）** 做交叉检查，结论须显式写出 **通过 / 不通过**（不通过须列 Blocker）。

1. **与系统架构一致**
   - 路由/渲染策略、数据层、组件分层、样式与主题等 **不得** 与系统架构文档 **矛盾**。
   - 架构文档对模块方案的强制条目（SSR/CSR 边界、错误处理、可访问性基线等）**不得缺失** 且无合理等价说明。

2. **完整性（不缺少）**
   - 对照 `$TECH_DESIGN_RULES`（若存在）及架构文档中的必含章节，检查是否 **缺块**（如无状态矩阵、无文件清单、无 API 依赖说明等）。
   - PRD 中本模块范围内条目须在模块方案中有 **映射**；明显无落点视为缺失。

3. **与 PRD、设计稿不冲突**
   - 与 **PRD** 在范围、交互、埋点、响应式等方面 **冲突** → Blocker/Major 并引用 PRD 位置。
   - 与 **截图/Figma** 关键 UI 区块/主路径 **冲突** → 标出；设计稿未定义处标「待确认」。

4. **需求覆盖**
   - 列出相关 **需求点/验收点**，逐项 **已覆盖 / 部分 / 未覆盖 / 明确排除**（排除须与 PRD 非范围一致）。
   - **未覆盖** 且无正当排除 → P0 **不通过**。

5. **文档结构与可执行性（对齐 fe-tech-doc-creator）**
   - 对照 [expected-doc-quality.md](references/expected-doc-quality.md)：是否具备文档信息、§1 需求整理、§2 技术方案、§3 相关代码位置、§4 具体代码修改、§5 注意事项；缺 **整块** 或 §3～§4 无路径级修改说明 → **Major**（缺 §1/§2 核心 → **Blocker**）。
   - 方案对比：若触发 fe-tech 对比条件却无对比表且未说明「无需对比」→ **Major**。

6. **AI 编码估时（§6）**
   - 须存在 **「AI 编码估时」** 主表（任务级 + 乐观/最可能/悲观或等价）。**完全无估时章节** → **Blocker**（若用户/团队强制要求工时）。
   - **仅以传统人力开发/人天为唯一主表、无 AI 编码主表** → **Major**。

## P1 — 可选多方校验（在提供输入时执行）

当用户提供 **`CLIENT_TEST_DESIGN_PATH`**、**`SERVER_TECH_DESIGN_PATH`** 或 **`EXTRA_REFERENCE_PATHS`** 时，在报告中增加 **「交叉矩阵」**：

| 维度 | 检查要点 |
|------|----------|
| **× 测试方案** | 用例与主路径/异常路径一致；Maestro 范围与关键路由一致；Mock 与接口假设一致 |
| **× 服务端方案** | 接口形态、错误与分页、鉴权与前端数据流描述一致 |
| **× 其他文档** | 可比对断言 → 一致 / 矛盾 / 无法判定 |

未提供可选输入时，报告中注明 **未执行** 对应交叉校验。

## 执行步骤

1. **收集基线**
   解析输入路径与 `MODULE_SCOPE`；必要时获取设计稿截图与规格。

2. **P0 逐项核对**
   记录证据（章节、PRD 段落、设计节点）；文档结构与 §6 估时按 **expected-doc-quality** 执行第 5、6 项。

3. **P1 多方核对（若有）**
   填充交叉矩阵。

4. **严重等级**
   Blocker / Major / Minor（定义同 iOS 校验 Skill）。

5. **产出报告**
   写入 `REPORT_PATH` 或 `$DOCS_VALIDATE_DIR/` 下带标识的文件名。

6. **React 编排**
   P0 通过且用户接受残留风险后，在报告末尾 **单独一行** 输出 **`✅ Web 技术方案校验通过`**；未通过则不输出该行。

## 输出格式（对话中同步摘要）

1. **校验范围**
2. **P0 结论**
3. **需求覆盖摘要**
4. **报告路径**
5. **建议下一步**：`web-tech-design-skill` 修订或 `web-feature-dev-sop-skill`
