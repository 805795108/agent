# 交叉引用审计清单

> Step 7 加载此文件。核心原则：四份文档**不重不漏**，合起来构成完整设计蓝图，开发者零歧义。

## 7a. 需求覆盖审计（PRD → 设计）

回溯 PRD，验证设计文档完整覆盖产品需求。

| # | 检查项 | 方法 | 输出 |
|---|--------|------|------|
| R1 | User Story 覆盖 | 逐条遍历 PRD 的 User Story / 用例，映射到 API 编号 | `Story → API{NNN} 列表`，无对应的标 **GAP** |
| R2 | 页面交互流程覆盖 | 逐页面走查：加载 → 操作 → 响应 → 状态变更，检查每步所需 API | `页面 → 交互步骤 → 所需 API → 已定义?`，缺失标 **GAP** |
| R3 | 数据展示完整性 | 每个页面/组件展示的字段，在对应 API 响应模型中都有返回 | 缺失字段标 **GAP** |
| R4 | 状态流转完整性 | PRD 所有状态转换路径，在 api-business-rules 都有对应规则 | 缺失路径标 **GAP** |
| R5 | 阶段一致性 | API 的 P0/P1/P2 标注与 PRD 功能阶段一致，P0 功能不依赖 P1 接口 | 不一致项标 **GAP** |

**GAP 处理**：汇总后讨论 — 是 PRD 可省略的功能（标注排除），还是遗漏的 API（补充设计）。

## 7b. 文档一致性审计（设计文档间）

### 正向映射 — 不漏（上游 → 下游，每个设计元素都有落地）

| # | 检查项 | 检查方向 | 方法 |
|---|--------|---------|------|
| F1 | 实体 → 物理表 | system-design § 二 → db-schema | 每个领域实体在 db-schema 有对应物理表 |
| F2 | API 全景 → 合约 | system-design § 四 → api-contract | 接口全景表每个 API 在 api-contract 有定义 |
| F3 | 合约 → 规则 | api-contract → business-rules | 每个接口在 business-rules 有对应章节 |
| F4 | 流程 → API | system-design § 五 → api-contract | 序列图引用的 API 编号在合约中存在 |
| F5 | 选型 → ADR | system-design § 1.2 → docs/adr/ | 每个 `→ ADR-{NNN}` 有对应文件 |
| F6 | 领域事件 → 消费者 | system-design § 二 → business-rules | 每个事件在 business-rules 的副作用或消费者逻辑中被引用 |
| F7 | 缓存 Key → 使用者 | system-design § 七 → business-rules | 每个 Key 至少被一个 API 的 `缓存交互` 引用 |

### 反向映射 — 不漏（下游 → 上游，找孤儿 / 幽灵元素）

| # | 检查项 | 检查方向 | 方法 |
|---|--------|---------|------|
| B1 | 物理表 → 实体 | db-schema → system-design § 二 | 每张表都能追溯到领域实体。无主人标 **ORPHAN** |
| B2 | 合约 → 全景表 | api-contract → system-design § 四 | 每个接口在全景表有记录 |
| B3 | 规则 → 合约 | business-rules → api-contract | 每个 `API{NNN}` 章节在合约中有定义 |
| B4 | 响应字段 → 数据源 | api-contract → system-design § 二 / business-rules | 每个响应字段可追溯到领域模型字段或计算/派生字段。无来源标 **ORPHAN** |
| B5 | DB 列 → 写入路径 | db-schema → api-contract / system-design § 十一 | 每个非系统列至少被一个 API 写入或由定时任务/MQ 填充。无写入来源标 **ORPHAN** |
| B6 | 索引 → 查询路径 | db-schema → system-design § 3.4 | 每个索引在查询性能策略中有对应查询场景 |

### 值一致性 — 不错（同一概念在多处出现时完全匹配）

| # | 检查项 | 涉及文档 | 方法 |
|---|--------|---------|------|
| V1 | 枚举三源一致 | system-design § 二 ↔ api-contract ↔ db-schema | 值和数量完全匹配 |
| V2 | 字段树 ↔ DDL | system-design § 二 ↔ db-schema | 聚合根字段在物理表中有列，类型兼容 |
| V3 | 写入方一致 | system-design § 3.2 ↔ db-schema `写入方` 注释 | 矩阵声明与 DDL 注释匹配 |
| V4 | 错误码一致 | api-contract ↔ business-rules 末章 | 编码和含义匹配 |
| V5 | 缓存 Key 一致 | system-design § 七 ↔ business-rules 逐接口 `缓存交互` | Key 模式匹配 |
| V6 | 限流值一致 | system-design § 四 限流列 ↔ business-rules 逐接口 `限流` | 数值和维度匹配 |
| V7 | 领域事件一致 | system-design § 二 ↔ business-rules `副作用` | 生产者/消费者/幂等策略匹配 |

### 联合完备性 — 够不够（四份文档合起来能否支撑实现）

| # | 检查项 | 方法 |
|---|--------|------|
| C1 | 实体生命周期闭合 | 每个核心实体的 Create / Read / Update / Delete(Archive) 都有对应 API，或明确标注"无需"的理由 |
| C2 | 写入-读取闭合 | 每个写入 API 产生的数据变更，至少有一个读取 API 可以感知该变更（否则写了白写） |
| C3 | 降级策略完备 | 外部系统集成表（§ 六）每个依赖在流程图（§ 五）中都有异常分支和降级路径 |
| C4 | 耗时预算闭合 | 核心流程耗时预算之和 ≤ SLO 目标（§ 1.5），连接池/超时配置（§ 3.5）与预算兼容 |
| C5 | 容量 ↔ QPS 匹配 | 容量规划日增量（§ 3.3）与接口全景表预估 QPS（§ 4.2）量级一致 |
| C6 | 实现零歧义 | 对每个 API，api-contract（Schema）+ business-rules（逻辑）合起来足以让开发者直接编码，无需猜测 |

### 不重 — 单源职责（每条信息只在权威源定义一次）

| # | 检查项 | 方法 |
|---|--------|------|
| D1 | business-rules 不含物理表名 | 涉及实体只用领域实体名，不出现 `t_` 前缀 |
| D2 | business-rules 不重复合约 | 不出现端点路径、HTTP 方法、参数类型定义、响应结构定义 |
| D3 | db-schema 不含业务逻辑 | DDL 注释只描述字段含义和值域，不描述业务流程或 API 映射 |
| D4 | system-design 不重复 DDL | § 三 只写 ER 概览表 + 架构决策，不复制建表语句 |
| D5 | system-design 不重复合约 | § 四 只写全局约定 + 全景表，不复制请求/响应 Schema |
| D6 | 缓存策略单源 | 策略定义（Key/TTL/防护）只在 system-design § 七，business-rules 只引用策略名称 |
| D7 | 限流规则单源 | 全局策略在 system-design，逐接口值在 business-rules，两处不矛盾且各自只定义自己负责的粒度 |

## 审计输出格式

```markdown
## 交叉引用审计报告

| 编号 | 检查项 | 结果 | 详情 |
|------|--------|------|------|
| R1   | User Story 覆盖 | PASS / GAP(N) | GAP 清单... |
| F1   | 实体 → 物理表 | PASS / FAIL(N) | 缺失清单... |
| B1   | 物理表 → 实体 | PASS / ORPHAN(N) | 孤儿清单... |
| ...  | ... | ... | ... |

### GAP / ORPHAN / FAIL 汇总
| 类型 | 数量 | 处理建议 |
|------|------|---------|
| GAP | N | 补充设计 / 标注排除 |
| ORPHAN | N | 确认是否冗余并清理 |
| FAIL | N | 修正不一致 |
```
