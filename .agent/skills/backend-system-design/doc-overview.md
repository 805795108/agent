# 产出物总览与职责边界

> Step 0 加载此文件，建立四份文档的协作框架。

## 五份核心设计文档

| # | 文档 | 主要读者 | 核心问题 | 定位 |
|---|------|---------|---------|------|
| 1 | `system-design.md` | 架构师、Tech Lead | 系统长什么样、为什么这样设计 | 架构现状快照 — 打开即看到当前系统全貌 |
| 2 | `db-schema.*` | 数据工程师、后端开发 | 数据怎么存 | 物理数据模型权威源 — 纯 DDL |
| 3 | `api-contract.*` | 前端、API 消费方 | 接口怎么调 | 接口契约权威源 — Schema |
| 4 | `api-business-rules.md` | 后端开发、QA | 每个接口的隐含逻辑是什么 | 实现指南 — 合约表达不了的一切 |
| 5 | `ops-checklist.md` | 运维、DBA、外部团队 | 上线前谁需要做什么 | 部署前置条件与外部协同清单 — 非代码操作的权威跟踪 |

## 配套产出物

| 产出物 | 性质 | 存放 |
|--------|------|------|
| ADR（架构决策记录） | 历史日志 — 只追加不修改 | `docs/adr/ADR-{NNN}-{title}.md` |
| 实施计划 | 项目规划 — 随迭代推进 | `docs/roadmap.md` |

## 交叉引用拓扑

```
system-design.md（枢纽）
  ├──→ db-schema.*（"完整 DDL 见 ..."）
  ├──→ api-contract.*（"完整 Schema 见 ..."）
  ├──→ api-business-rules.md（"逐接口逻辑见 ..."）
  ├──→ ops-checklist.md（"部署前置条件与外部协同见 ..."）
  └──→ docs/adr/（技术选型表中附 ADR 编号链接）

api-business-rules.md
  ├──→ api-contract.*（API 编号对应）
  └──→ system-design.md（引用领域实体名，非物理表名）

ops-checklist.md
  ├──→ system-design.md（引用技术选型 §1.3、集成 §6、共享 DB §3.3）
  └──→ api-business-rules.md（引用涉及外部系统的业务规则）

db-schema.* ← 仅被 system-design.md 引用（叶子节点）
```

## 职责边界 — 不重复定义同一信息

| 信息 | 权威源 | 其他文档怎么引用 |
|------|--------|----------------|
| 架构决策、领域模型、质量目标 | system-design.md | — |
| 实体到物理表的映射 | system-design.md § 二 聚合根字段树 `→ t_xxx` | business-rules 引用实体名，db-schema 定义表结构 |
| 表结构、索引、约束 | db-schema.* | system-design § 三 仅写 ER 概览表 |
| 接口路径、方法、参数类型、响应结构 | api-contract.* | business-rules 不重复，只写 API 编号索引 |
| 业务逻辑、边界条件、状态转换 | api-business-rules.md | — |
| 缓存 Key/TTL、限流值、部署配置 | system-design.md 对应章节 | business-rules 仅写策略名称 |
| 部署前置条件、外部系统协同事项 | ops-checklist.md | system-design 引用章节号标注来源 |

## 信息深度原则

| 领域 | system-design 写到什么程度 | 详细定义在哪 |
|------|--------------------------|------------|
| 领域模型 | 聚合根字段树 + 不变量 + 状态机 + 领域事件 | 此文档（权威源） |
| 数据库 | ER 概览 + 写入边界 + 容量规划 + 查询策略 | DDL → db-schema.* |
| API | 全局约定 + 接口全景表 | Schema → api-contract.* |
| 业务逻辑 | 核心流程序列图（含异常分支） | 逐接口逻辑 → api-business-rules.md |
| 缓存/安全/部署/监控 | 完整策略 + 实施配置 | 此文档（权威源） |
| 部署前置条件 | 仅在各章节描述技术依赖（§1.3 技术选型、§3.3 共享 DB、§6 外部集成等） | 逐项操作清单 → ops-checklist.md |

---

## ADR 模板

存放于 `docs/adr/`，每个决策一个文件：

```markdown
# ADR-{NNN}: {决策标题}

## Status
Proposed | Accepted | Deprecated | Superseded by ADR-XXX

## Context
什么问题驱动了这个决策？当时的约束条件是什么？

## Options
| 方案 | 优点 | 缺点 |
|------|------|------|
| A    | ...  | ...  |
| B    | ...  | ...  |

## Decision
选择了什么？为什么这个 trade-off 在当前阶段最优？

## Consequences
什么变容易了？什么变难了？未来可能需要重新评估的触发条件是什么？
```

system-design.md § 1.2 技术选型表中，每行附 `→ ADR-{NNN}` 链接。

## Roadmap 模板

存放于 `docs/roadmap.md`，按 Phase（P0→P1→P2）内按周排列：

```markdown
# {项目名} — 实施计划

## Phase 1: {阶段名}（W1-WN）

### W1-W2: {里程碑}
| 任务 | 涉及接口 | 交付物 | 前置依赖 |
|------|---------|--------|---------|

### W3-W4: {里程碑}
...

**阶段验收**：集成测试 + 性能测试（SLO 达标）+ 安全扫描
```
