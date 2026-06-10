---
name: backend-system-design
description: |
  以架构师视角，基于 PRD 完成后端系统设计。DDD + API-first 方法论，技术栈参数化。
  输出五份核心文档（system-design / db-schema / api-contract / api-business-rules / ops-checklist）+ ADR + roadmap。
  触发词："系统设计"、"后端设计"、"backend design"、"system design"、"技术方案设计"、"出技术方案"
domain: backend
dependencies:
  required: [prd]
  optional: [prd-opt]
inputs:
  - name: PRD
    required: true
outputs:
  - system-design.md / db-schema.md / api-contract.md / api-business-rules.md / ops-checklist.md
tags: [系统设计, 后端设计, 架构, DDD, SOP, 服务端]
---

# 后端系统设计

以架构师视角分析 PRD，输出五份职责互补、交叉引用不重复的核心设计文档 + 配套产出物。

## 参考文件

| 文件 | 加载时机 | 内容 |
|------|---------|------|
| [doc-overview.md](doc-overview.md) | Step 0 | 产出物清单、职责边界、交叉引用规则、ADR/Roadmap 模板 |
| `BACKEND_RULE` | Step 0 | 后端编码规范（技术栈、分层、命名、响应模式等，由项目自行定义） |
| [tpl-system-design.md](tpl-system-design.md) | Step 2 | system-design 十一章模板与深度要求 |
| [tpl-data-api.md](tpl-data-api.md) | Step 3-4 | db-schema + api-contract 模板与编写规则 |
| [tpl-business-rules.md](tpl-business-rules.md) | Step 5 | api-business-rules 模板与编写规则 |
| [tpl-ops-checklist.md](tpl-ops-checklist.md) | Step 6 | ops-checklist 模板与分类规则 |
| [audit-checklist.md](audit-checklist.md) | Step 8 | 31 项交叉引用审计清单 + 输出格式 |

## 文档优先级（冲突处理）

当系统设计产出文档（system-design / db-schema / api-contract / api-business-rules / ops-checklist）与 `BACKEND_RULE`（`.qoder/rules/backend-fastapi.mdc`）存在冲突时，**`BACKEND_RULE` 优先**。

| 冲突场景 | 处理方式 |
|----------|---------|
| 设计文档的技术选型与 `BACKEND_RULE` 技术栈不一致 | **改设计文档**，以 `BACKEND_RULE` 为准 |
| 设计文档的分层/命名/响应模式与 `BACKEND_RULE` 不一致 | **改设计文档**，以 `BACKEND_RULE` 为准 |
| 设计文档的安全/缓存/日志规范与 `BACKEND_RULE` 不一致 | **改设计文档**，以 `BACKEND_RULE` 为准 |
| `BACKEND_RULE` 未覆盖的架构决策 | 设计文档自行决策，记录 ADR |
| `BACKEND_RULE` 自身需要更新 | **暂停**，向用户确认后先修改 `BACKEND_RULE`，再同步设计文档 |

**原则**：`BACKEND_RULE` 是后端工程的强制编码规范，系统设计是基于该规范的架构方案。设计服务于实现，不得与实现规范相悖。

---

## 输入参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `PRD` | `prd/specs/product-requirement.md` | 产品需求文档路径 |
| `SYSTEM_DESIGN` | `docs/system-design.md` | 系统设计输出路径 |
| `DB_SCHEMA` | `contracts/db.sql` | 数据库 Schema 输出路径 |
| `API_CONTRACT` | `contracts/typespec/main.tsp` | API 合约输出路径 |
| `BUSINESS_RULES` | `docs/api-business-rules.md` | 业务规则输出路径 |
| `ADR_DIR` | `docs/adr/` | ADR 存放目录 |
| `ROADMAP` | `docs/roadmap.md` | 实施计划输出路径 |
| `OPS_CHECKLIST` | `docs/ops-checklist.md` | 人工操作清单输出路径 |
| `ARCHITECT_RULE` | `.qoder/rules/backend-architect.mdc` | 架构师角色规则 |
| `BACKEND_RULE` | `.qoder/rules/backend-fastapi.mdc` | 后端编码规范（技术栈、分层、命名、响应模式等） |
| `CONTRACT_CONV` | `.qoder/rules/typespec.mdc` | API 合约编写规范（可选） |

## 执行流程

复制以下清单跟踪进度：

```
Task Progress:
- [ ] Step 0: 确认输入与加载角色
- [ ] Step 1: PRD 分析与领域建模 ← 🚪 用户确认门控
- [ ] Step 2: system-design.md
- [ ] Step 3: db-schema.*
- [ ] Step 4: api-contract.*
- [ ] Step 5: api-business-rules.md
- [ ] Step 6: ops-checklist.md（人工操作清单）
- [ ] Step 7: ADR + Roadmap
- [ ] Step 8: 交叉引用审计 ← 🚪 GAP 处理门控
```

### Step 0: 确认输入与加载角色

1. 向用户展示参数默认值表，询问是否调整
2. 用户确认后，校验 PRD 文件存在
3. 加载 `ARCHITECT_RULE`，内化架构师视角
4. **最高优先级加载** `BACKEND_RULE`（如存在），内化后端编码规范作为**不可违反的设计硬约束**——后续所有设计产出必须与其一致，冲突时以 `BACKEND_RULE` 为准
5. 加载 `CONTRACT_CONV`（如存在），内化合约编写规范
6. 加载 [doc-overview.md](doc-overview.md)，内化职责边界和交叉引用规则

### Step 1: PRD 分析与领域建模

**全量阅读 PRD**，提取：

1. **功能清单** — 逐模块列出 P0/P1/P2 功能点
2. **领域发现** — 限界上下文、聚合根、值对象、领域事件、上下文间关系
3. **非功能需求** — 性能、安全、可用性约束
4. **阶段约束** — 当前不实现的功能

**🚪 门控**：向用户展示领域模型摘要（限界上下文图 + 核心实体清单 + 上下文映射），**等待确认后**才进入 Step 2。

### Step 2: system-design.md

加载 [tpl-system-design.md](tpl-system-design.md)，按章节清单与深度要求逐章编写（共十一章）。

**写什么**：架构决策、领域模型、数据概览、API 全景、核心流程、外部集成、缓存、安全、可观测、部署、定时任务。

**不写什么**：决策历史（→ ADR）、实施计划（→ Roadmap）、逐接口逻辑（→ business-rules）、完整 DDL（→ db-schema）、接口 Schema（→ api-contract）。

**后端规范强制对齐**（`BACKEND_RULE` 优先级高于设计文档，贯穿本步骤及后续所有步骤）：
- 架构决策章节的技术选型**必须**与 `BACKEND_RULE` 中定义的技术栈一致，不得自行引入或替换
- 项目结构、分层职责、调用方向**严格遵循** `BACKEND_RULE` 约定，不得在设计中重新定义
- 响应体、分页、错误码等模式**直接引用** `BACKEND_RULE` 中的统一规范，设计文档仅做链接引用而非重复定义
- 缓存、安全、日志等章节**遵循** `BACKEND_RULE` 中对应的使用规范
- 发现设计需求与 `BACKEND_RULE` 矛盾时，**暂停设计，向用户确认**是否需要先修改 `BACKEND_RULE`

### Step 3: db-schema.*

加载 [tpl-data-api.md](tpl-data-api.md) § db-schema，按模板和编写规则编写纯 DDL。

**核心约束**：不含索引用途说明、API 映射、业务逻辑（这些在 system-design § 三）。

**命名对齐**：表名、列名、索引命名遵循 `BACKEND_RULE` 中的数据库命名规范。

### Step 4: api-contract.*

加载 [tpl-data-api.md](tpl-data-api.md) § api-contract，按五段结构编写。如有 `CONTRACT_CONV` 则严格遵循。

**规范对齐**：响应体结构、分页模式、错误码编码规则、API 路径风格、DTO/VO 生成策略遵循 `BACKEND_RULE` 中的契约对齐与命名规范。

### Step 5: api-business-rules.md

加载 [tpl-business-rules.md](tpl-business-rules.md)，按模板编写。**只写 api-contract 表达不了的信息**。

**核心约束**：
- 涉及实体用**领域实体名**，不用物理表名
- 不重复合约中已有的路径、方法、参数类型、响应结构

### Step 6: ops-checklist.md（人工操作清单）

加载 [tpl-ops-checklist.md](tpl-ops-checklist.md)，基于已完成的 system-design.md、db-schema、api-contract、api-business-rules 逐类扫描并填充。

**扫描来源与分类**：

| 分类 | 扫描 system-design 的哪些章节 | 扫描其他文档 |
|------|------------------------------|-------------|
| 基础设施资源 | §1.3 技术选型（MySQL/Redis/MQ 等）、§3.3 共享 DB | db-schema — 全部 CREATE TABLE |
| 云服务开通 | §1.3 或 §1.4 外部约束（SMS/OSS/CDN/KMS 等）| — |
| 外部系统接口协同 | §6 外部集成章节中所有 Feign/MQ/回调 | business-rules 中涉及外部系统的语句 |
| 种子数据与初始配置 | §2 领域模型中有初始数据要求的实体（如 FAQ、分类、敏感词等） | business-rules 中引用运行时配置数据 |
| 监控与告警 | §9 可观测性（监控指标、告警阈值） | — |

**编写原则**：
- 每个条目必须有**负责方**、**环境**（dev/stag/prod）、**阻塞关系**（阻塞哪个开发任务或上线里程碑）
- 外部系统接口协同条目必须有**沟通状态**（待沟通/已沟通/已确认）
- 同一资源在不同环境中需要不同配置时，每个环境一行

### Step 7: ADR + Roadmap

按 [doc-overview.md](doc-overview.md) 中的 ADR/Roadmap 模板编写：

1. **ADR** — 为 Step 2 中每个重要技术选型创建独立文件
2. **Roadmap** — 基于 PRD 的 P0/P1/P2 阶段按周拆分

### Step 8: 交叉引用审计

加载 [audit-checklist.md](audit-checklist.md)，执行两层审计：

**7a. 需求覆盖审计（PRD → 设计）**：
- R1-R5 共 5 项检查，验证 User Story / 页面交互 / 数据展示 / 状态流转 / 阶段一致性

**7b. 文档一致性审计（设计文档间）**：
- 正向映射 F1-F7（上游→下游，不漏）
- 反向映射 B1-B6（下游→上游，找孤儿）
- 值一致性 V1-V7（同概念多处匹配）
- 联合完备性 C1-C6（四文档合起来够不够）
- 不重 D1-D7（单源职责）

按审计输出格式生成报告。

**🚪 门控**：汇总所有 GAP / ORPHAN / FAIL，向用户展示并讨论处理方式：
- GAP → 补充设计 or 标注排除
- ORPHAN → 确认冗余并清理
- FAIL → 修正不一致

全部问题关闭后，设计完成。

## 并行策略

```
Step 0 → Step 1（串行，需用户确认 BC 划分）
     ↓
Step 2（system-design — 必须先完成，其他文档引用其领域模型和版本）
     ↓
Step 3 + Step 4 + Step 5（可并行）
     ↓
Step 6（ops-checklist — 依赖 Step 2-5 全部完成，需扫描所有设计文档）
     ↓
Step 7（ADR + Roadmap — 可与 Step 6 并行）
     ↓
Step 8（交叉审计 — 串行，需全部文档就绪）
```

## 铁律

| # | 规则 | 违反后果 |
|---|------|---------|
| 1 | **先理解再设计** — Step 1 完成前不动笔 | 设计脱离需求 |
| 2 | **领域确认门控** — BC 划分必须用户确认 | 后续全部返工 |
| 3 | **引用不复制** — 交叉引用用路径/编号 | 信息不一致 |
| 4 | **实体非表名** — business-rules 用领域实体名 | 业务层耦合物理层 |
| 5 | **枚举三源一致** — 领域模型 = api-contract = db-schema | 前后端枚举对不上 |
| 6 | **现状非历史** — system-design 只写当前架构 | 文档越来越长无法维护 |
| 7 | **阶段感知** — P0/P1/P2 标注清晰 | P0 依赖 P1 导致无法交付 |
| 8 | **每个决策回答 Why** — 选型附 ADR | 后人不敢动不敢改 |
| 9 | **可编码级别** — 逻辑和错误码具体到能直接写代码 | 开发者猜测产生 Bug |
| 10 | **后端规范至上** — `BACKEND_RULE` 优先级高于所有设计文档，冲突时改设计不改规范 | 设计与编码实现脱节，开发者无所适从 |
