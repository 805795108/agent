# Inspector-D: 跨文档引用 + API + DB

**范围**: SYSTEM_DESIGN、API_CONTRACT、DB_SCHEMA、BUSINESS_RULES、tpl-system-design.md、doc-rules.md
**目标**: 文档间引用完整；API 合约内部完整且与设计一致；数据模型覆盖业务实体。

---

## Phase 2: 跨文档引用完整性

### 2.1 悬空引用检测

扫描 SYSTEM_DESIGN 和 BUSINESS_RULES 中所有跨文档引用（API 编号、端点路径、表/字段名、规则 ID、内部交叉引用），校验每个引用目标在目标文档中实际存在。

- 任何悬空引用 = **P0**

**执行步骤**:
1. 提取 SYSTEM_DESIGN 和 BUSINESS_RULES 中所有跨文档引用（匹配模式: API编号如 `API\d+`、端点路径如 `/api/...`、表名如反引号包裹的标识符、规则ID如 `BR-\d+`、§引用如 `§\d+\.\d+`）
2. 逐引用在目标文档中验证存在性
3. 证据须列出: 总引用数、验证通过数、悬空数（含具体引用和目标）

### 2.3 接口鉴权级别一致性

对每个 API 端点，校验鉴权级别在三份文档中一致：SYSTEM_DESIGN API 总览（基线）、API_CONTRACT `security` 配置、BUSINESS_RULES 鉴权标注。

- 任何矛盾 = **P0**
- ↔ Check 5.2 引用本项结论，不再重复校验鉴权

**执行步骤**:
1. 从 API_CONTRACT 提取全部端点为穷举基线
2. 逐端点比对三处鉴权声明: SD API总览 / API_CONTRACT security / BUSINESS_RULES 鉴权标注
3. 证据须列出: 总端点数、三方一致数、矛盾数（含具体矛盾端点和差异）

### 2.4 流程图 vs 合约一致性

扫描 SYSTEM_DESIGN 所有业务流程/序列图，提取图中**显式写出**的参数名、字段名和枚举值（不含引用式提及如"调用 API-XXX"），逐一校验与 API_CONTRACT 正式定义匹配。

- 显式名称不匹配 = P1
- 流程引用的参数在合约中不存在 = **P0**

### 2.5 文档卫生（深度边界 + 反模式扫描）

扫描 **SYSTEM_DESIGN** 与 **BUSINESS_RULES**（X9 须全文扫描，不限于 PRD 变更章节；其余规则可优先扫描 `prd-changes.md` 涉及章节），按 `doc-rules.md` 中的深度边界规则和反模式规则（X1-X9）检查内容级违规。

**深度边界违规**（内容超出本文档信息深度上限，详见 `doc-rules.md` §深度边界）：
- 系统性越界（整节内容超出边界）= P1
- 个别越界（1-2 处）= P2

**反模式 X1-X8**（详见 `doc-rules.md` §反模式规则）：
- 发现任一匹配 = P2

**X9 内联版本标注专项扫描**（详见 checklist.md Check 2.5）：单文档 >5 处 = P1，1–5 处 = P2。

每条 finding 须：引用位置、标注类别（深度越界 / A-深度越界 / B-时间污染 / C-幽灵条目）+ 规则编号（X1-X9）、建议处置（迁移目标或删除）。

---

## Phase 5: API 合约完整性

**目标**: API 合约内部完整且与系统设计、业务规则一致。

### 5.1 全局约定正式化与跨文档一致性

以 `tpl-system-design.md` §4.1 定义的全局约定项为基线（请求头 / 响应格式 / 分页 / 鉴权分级 / 幂等约定 / 版本策略），校验：
1. **正式定义**：每项在 API_CONTRACT 中有正式 schema 定义，而非仅文字描述
2. **跨文档一致**：SYSTEM_DESIGN §4.1 描述与 API_CONTRACT 正式定义一致

- 约定仅为文字描述 = P1
- SYSTEM_DESIGN 与 API_CONTRACT 约定不一致 = P1

### 5.2 逐接口完整性

以 SYSTEM_DESIGN API 清单为基线，检查 API_CONTRACT 每个端点：

| 项目 | 要求 |
|------|------|
| operationId | 唯一 |
| HTTP 方法 + 路径 | 合理且 RESTful |
| 请求 Schema | type / required / default / 约束 |
| 响应 Schema | 含嵌套对象 |
| 错误响应 | 常见 4xx/5xx 状态码 |
| 鉴权 | **引用 Check 2.3 结论** — 不重复校验 |

- 缺少端点 = **P0**
- Schema 不完整 = P1

### 5.3 枚举跨文档一致性

对每个枚举字段，校验 DB_SCHEMA、API_CONTRACT、BUSINESS_RULES 三处定义一致。校验 DB 存储值 → API 展示值映射已明确文档化。

此外执行枚举必要性校验：每个枚举成员在 PRD 中有对应使用场景。仅含单个有效值的枚举（如分级枚举只剩 ALL）标记为退化枚举，报告为孤儿制品嫌疑。

- 枚举不一致 = **P0**
- 枚举成员无 PRD 场景支撑 = P1
- 退化枚举（仅剩单值，区分维度失效）= P1
- ↔ Phase 6 不再重复检查枚举（本项已覆盖）

**执行步骤**:
1. 从 API_CONTRACT + DB_SCHEMA + BUSINESS_RULES 提取全部枚举定义为穷举基线
2. 逐枚举核对 DB 存储值 / API 展示值 / BUSINESS_RULES 定义 三方一致性
3. 逐枚举成员反查 PRD 使用场景支撑
4. 证据须列出: 总枚举数、每个枚举的三方成员值对比结果、无 PRD 支撑的成员列表

---

## Phase 6: 数据库 Schema 正确性

**目标**: 数据模型完整覆盖业务实体；字段/索引设计合理。

### 6.1 实体覆盖与字段完整性

校验每个 PRD 业务实体在 DB_SCHEMA 中有对应表。交叉对比 SYSTEM_DESIGN 表数量与实际 DDL。

**字段完整性**（仅校验本轮 PRD 变更涉及的表）：对涉及表的字段类型合理（字符串长度、数值精度、枚举范围）、审计字段（`created_at`/`updated_at`）默认值一致。

此外执行 DB 列必要性校验：对已在 Check 1.6 或 Check 5.3 中标记为孤儿的概念，检查 DB_SCHEMA 中是否有对应列定义。存在则报告为孤儿 DB 列。

- 核心实体缺少表 = **P0**
- DB 列对应概念已从 PRD 退出 = P1（孤儿 DB 列）
- 核心业务属性缺少字段 = P1

### 6.4 索引充分性

交叉对比 SYSTEM_DESIGN 中的热查询/排序场景与 DB_SCHEMA 索引。

- 已记录的热查询缺少索引 = P1

### 6.5 API-DB 字段映射（异常扫描）

按业务模块对比 API_CONTRACT 持久化字段与 DB_SCHEMA 列。**不生成完整映射矩阵**，仅标记：
- API 返回字段但 DB 无对应列 → 数据来源是否已说明（计算/衍生/关联查询）？
- DB 有列但 API 未返回 → 是否合理（内部/审计字段）？

- 计算字段缺少来源说明 = P1
- ↔ 枚举对齐已由 Check 5.3 覆盖，不再重复

**执行步骤**:
1. 从 API_CONTRACT 提取全部端点、从 DB_SCHEMA 提取全部表列为双基线
2. 按业务模块分组，比对 API VO 持久化字段与 DB 列
3. 证据须列出: 扫描的模块数、API 无 DB 列的字段数（含来源说明状态）、DB 无 API 返回的列数（含合理性判定）
