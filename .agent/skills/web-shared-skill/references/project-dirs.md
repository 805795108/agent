# 项目目录自定义

本文件用于覆盖 `orchestration-boundary.md` 中定义的默认目录变量。
各项目可根据实际目录结构修改下表中的值；未声明的变量回退到默认值。

> **本项目（agent-demo）已适配**：前端代码在 `agent-demo/frontend/`（Next.js 16 · React 19 · Tailwind 4 · LangGraph SDK · TanStack Query），单元/组件测试用 **Vitest**（`pnpm test`），E2E 用 **Playwright**（`pnpm test:e2e`，`tests/e2e/`）。PRD 复用 backend 域 SOP（`start-iteration` + `prd`）产出的 `docs/prd/`。

```yaml
# PRD 需求文档（与 backend 域 SOP 的 prd / prd-opt 共享同一产物）
PRD_DIR: docs/prd
PRD_DEFAULT: docs/prd/prd.md

# API 契约文档（只读）
CONTRACTS_DIR: agent-demo/contracts

# 开发上下文文档（read-dev-context / write-dev-context 使用）
DEV_CONTEXT_DIR: dev_context

# 设计规范 / 前端编码规范规则文件
DESIGN_RULES: .qoder/rules/frontend-app.mdc

# 前端技术文档根目录
DOCS_DIR: docs/frontend

# 页面/模块级技术方案目录
DOCS_PAGES_DIR: docs/frontend/pages

# 校验报告目录
DOCS_VALIDATE_DIR: docs/frontend/validate-report

# 系统架构文档目录
DOCS_ARCH_DIR: docs/frontend/architecture

# 技术方案编写规范（沿用前端编码规范）
TECH_DESIGN_RULES: .qoder/rules/frontend-app.mdc

# 功能开发 SOP 文件
SOP_FEATURE_DEV: docs/frontend/sop-feature-dev.md

# E2E 测试目录（本项目用 Playwright）
E2E_DIR: agent-demo/frontend/tests/e2e
```
