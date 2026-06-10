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

| 占位符 | 值 | 说明 |
|--------|-----|------|
| `${UNIT_TEST_CMD}` | `uv run pytest` | 单元测试命令 |
| `${UNIT_TEST_CWD}` | `agent-demo/backend` | 单元测试工作目录（项目根目录的相对路径） |
| `${DELIVER_TEST_CMD}` | （未配置） | 交付测试命令。当前项目无独立交付测试脚本，场景测试通过 pytest 执行 |
| `${DELIVER_TEST_REPORT_DIR}` | （未配置） | 交付测试报告目录 |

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
