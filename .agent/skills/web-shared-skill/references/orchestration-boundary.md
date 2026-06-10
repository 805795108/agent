# Web skills — 编排边界（共用）

执行任一 `web-*` skill 时：**先读本文件**，再对照该 skill 的 `SKILL.md` 中 **本 skill 声明项** 表格（`allowed_paths` / `read_paths` 差异 / `allowed_skills` / 本 skill 追加禁止项）。

## 角色与编排对齐

- **角色**：`web`（前端实现职责），由本仓库 `.agent/skills/orchestrator/` 编排（输入 `start` 进入）。
- 执行前核对 `allowed_paths` / `allowed_skills`，执行后核对变更文件与 skill 调用是否越界。

## 自动更新（本项目已禁用）

> 🔒 **本项目（agent-demo）不启用 skill-market 自动更新**。原 web 域依赖内网仓库 `git@codeup.aliyun.com:.../skill-market.git` 做 `auto_update`，移植到本仓库后该机制**不适用且不可达**，已统一关闭（各 `assets/config.json` 的 `auto_update` 置为 `false`）。

执行任一 `web-*` skill 时**跳过更新检查**，直接使用当前仓库内的版本，从该 skill 正文的第一步开始执行。如需升级，由人工同步对应文件，**不要**在 SOP 执行中 `git clone` 任何外部 skill 仓库。

## 项目目录约定

下表定义 web-* skill 体系中所有共用目录变量的 **默认值**。各项目可在 `project-dirs.md`（同目录下 `../web-shared-skill/references/project-dirs.md`）中覆盖任意变量。

当 `project-dirs.md` 存在时，以其中的值为准；不存在或某变量未声明时，回退到下表默认值。

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `$PRD_DIR` | `prd/specs` | PRD 需求文档存放目录 |
| `$PRD_DEFAULT` | `prd/specs/prd.md` | 默认 PRD 文件路径 |
| `$CONTRACTS_DIR` | `contracts` | API 契约文档目录（只读） |
| `$DEV_CONTEXT_DIR` | `dev_context` | 开发上下文文档目录 |
| `$DESIGN_RULES` | `.cursor/rules/design.mdc` | 设计规范规则文件路径 |
| `$DOCS_DIR` | `docs` | 技术文档根目录（技术方案、校验报告等） |
| `$DOCS_PAGES_DIR` | `docs/pages` | 页面/模块级技术方案目录 |
| `$DOCS_VALIDATE_DIR` | `docs/validate-report` | 技术方案校验报告目录 |
| `$DOCS_ARCH_DIR` | `docs/architecture` | 系统架构文档目录 |
| `$TECH_DESIGN_RULES` | `docs/tech-design-rules.md` | 技术方案编写规范文件 |
| `$SOP_FEATURE_DEV` | `docs/sop-feature-dev.md` | 功能开发 SOP 文件 |
| `$E2E_DIR` | `e2e/flows` | E2E 测试目录（本项目用 Playwright，已在 project-dirs.md 覆盖为 `agent-demo/frontend/tests/e2e`） |

> **Skill 正文中使用 `$变量名` 引用上述目录**。执行时应将变量替换为实际值（优先 project-dirs.md 覆盖值，其次默认值）。

## read_paths 基线（实现 / 修复 / 校验 / Issue 类）

除非某 skill 的表格或下节 **例外** 另有说明，否则通常包含：

- `$PRD_DIR/**`
- `$CONTRACTS_DIR/**`（**只读**；**不得**修改契约主文档）
- `$DEV_CONTEXT_DIR/**`
- `$DESIGN_RULES` 所在目录及相关规则文件
- **设计稿**：支持截图文件或 Figma 链接作为设计输入

涉及 **GitHub Issue** 时：按工具规范 **只读** Issue/评论（如 GitHub MCP）。

## read_paths 例外

- **`web-rd-testing-skill`**：以自动化测试与构建验证为主；**不**承担设计稿提取对比职责；read_paths 见该 skill 表格。
- **`web-arch-doc-skill`**：只读分析项目源码，产出写入 `$DOCS_DIR/**`，不修改业务代码。
- **`web-tech-design-skill`**：依赖 `web-arch-doc-skill` 的产出；先产出 `$DOCS_DIR/designs/**` 草案，且**必须先通过** `web-tech-design-validate-skill` 自校验（报告含 `✅ Web 技术方案校验通过`）后，才允许提交人工 Review；人工 Review 通过并获合并授权后，才可增量写入架构/模块文档体系。
- **`web-write-tests-skill`**：只编写测试代码（TDD RED），不编写生产代码。
- **`web-test-validate-skill`**：只读校验测试覆盖完整性，产出报告。

## 通用 forbidden_actions

下列行为 **默认禁止**（**除非**用户显式授权，或该 skill 正文/表格对某条另有明确例外）：

- 修改 `$CONTRACTS_DIR` 下的契约主文档
- 跨目录顺手修复、无关重构
- 调用 **未列入** 该 skill `allowed_skills` 的其他 skill

## 回报约定

按 **「角色（web）/ 变更文件 / 使用 skill / 风险」** 四段输出。
