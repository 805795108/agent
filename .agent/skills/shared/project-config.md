# 项目配置

> 本文件定义项目级占位符，供 Skill 编排层和子代理统一引用。
> 修改本文件后，所有引用此配置的 Skill 将自动使用新值。

## 子代理名称

| 占位符 | 值 | 说明 |
|--------|-----|------|
| `${TDD_AGENT}` | `tdd-developer` | TDD 开发子代理（`.qoder/agents/tdd.md`） |
| `${DELIVER_TEST_AGENT}` | `write-deliver-test` | 场景测试编写子代理（`.qoder/agents/write-deliver-test.md`） |
| `${CHECK_AGENT}` | `check-reviewer` | 需求合规审查子代理（`.qoder/agents/check.md`） |

## 测试命令

### 后端（backend 域）

| 占位符 | 值 | 说明 |
|--------|-----|------|
| `${UNIT_TEST_CMD}` | `uv run pytest` | 单元测试命令 |
| `${UNIT_TEST_CWD}` | `agent-demo/backend` | 单元测试工作目录（项目根目录的相对路径） |
| `${LINT_CMD}` | `uv run ruff check app/` | 静态检查命令 |
| `${DELIVER_TEST_CMD}` | `uv run pytest` | 交付/场景测试命令。当前项目无独立交付测试脚本，场景测试通过 pytest 执行（与单测同命令，全量运行） |
| `${DELIVER_TEST_CWD}` | `agent-demo/backend` | 交付测试工作目录 |
| `${DELIVER_TEST_REPORT_DIR}` | （未配置） | 交付测试报告目录（pytest 默认 stdout，无独立报告目录） |

### 前端（web 域）

| 占位符 | 值 | 说明 |
|--------|-----|------|
| `${WEB_UNIT_TEST_CMD}` | `pnpm test` | 单元/组件测试（Vitest，`tests/unit/`） |
| `${WEB_E2E_TEST_CMD}` | `pnpm test:e2e` | E2E 测试（Playwright/Chromium，`tests/e2e/`） |
| `${WEB_CHECK_CMD}` | `pnpm check` | lint + 类型检查（`eslint . && tsc --noEmit`） |
| `${WEB_TEST_CWD}` | `agent-demo/frontend` | 前端测试工作目录 |

## 文档路径

| 占位符 | 值 | 说明 |
|--------|-----|------|
| `${PRD_PATH}` | `docs/prd/` | 产品需求文档目录 |
| `${API_CONTRACT_PATH}` | `contracts/` | API 合约目录 |
| `${DB_SCHEMA_PATH}` | （按实际项目） | 数据库 Schema 文件 |
| `${BUSINESS_RULES_PATH}` | （按实际项目） | 业务规则文档 |
| `${SYSTEM_DESIGN_PATH}` | （按实际项目） | 系统设计文档 |

## 编码规范路径

| 占位符 | 值 | 说明 |
|--------|-----|------|
| `${CODING_CONV}` | `.qoder/rules/backend-fastapi.mdc` | 后端编码规范 |
| `${ARCHITECT_CONV}` | `.qoder/rules/backend-architect.mdc` | 架构师规范 |
| `${PRODUCT_MGR_CONV}` | `.qoder/rules/product-manager.mdc` | 产品经理规范 |

## 完成判据（/goal）

> Loop Engineering 的可验证终态。`loop-runner` 在任务进入 `review` 前必须逐条核对对应 `domain` 的判据，**全部通过才允许进 review_queue / 合并**，任一不通过则任务回炉（`review`/`doing` → `backlog`）。判据由 **checker 子代理**（maker≠checker）独立验证，禁止 maker 自评。

### `goal_ref = backend`

| # | 判据 | 验证方式 |
|---|------|---------|
| 1 | 静态检查通过 | `${LINT_CMD}`（`uv run ruff check app/`）零错误 |
| 2 | 全量测试通过 | `${UNIT_TEST_CMD}`（`uv run pytest`）零失败 |
| 3 | 变更项 100% 覆盖 | check-reviewer 报告"变更项覆盖度" = N/N |
| 4 | 合约一致 | Controller/DTO/VO 与 task 内联合约一致，check-reviewer "合约一致性"全通过 |
| 5 | 审查零 Critical / 零 Important | check-reviewer 审查结论"可合并"（默认不可合并，需压倒性证据翻转） |
| 6 | DB 脚本同步 | 涉及 schema 变更时 DDL 与测试 schema 已同步 |

### `goal_ref = web`

| # | 判据 | 验证方式 |
|---|------|---------|
| 1 | lint + 类型检查通过 | `${WEB_CHECK_CMD}`（`pnpm check`）零错误 |
| 2 | 单元/组件测试通过 | `${WEB_UNIT_TEST_CMD}`（`pnpm test`）零失败 |
| 3 | E2E 测试通过 | `${WEB_E2E_TEST_CMD}`（`pnpm test:e2e`）零失败（无 E2E 覆盖的纯视觉改动可标注豁免） |
| 4 | 测试覆盖完整 | web-test-validate 校验通过（react loop ≤ 3 轮） |
| 5 | UI 实现清单全交付 | web-feature-dev-sop 步骤 1 的 UI 清单全部勾选；有设计稿引用时 web-ui-fidelity-test 通过 |

> 证据要求：每条判据通过都要把"命令 + 结果摘要"写入 LOOP-STATE 对应任务的 `evidence` 字段（信运行结果不信印象）。
