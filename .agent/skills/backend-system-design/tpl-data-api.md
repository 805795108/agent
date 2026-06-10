# db-schema + api-contract 模板

> Step 3-4 加载此文件。两者都是"纯 Schema"型文档，定义数据结构，不含业务逻辑。

---

## db-schema.* — 物理数据模型

纯 DDL，不含架构说明和业务逻辑。文件格式跟随项目（`.sql` / `.prisma` / `.hcl` 等）。

### 结构模板（SQL 示例）

```sql
SET NAMES utf8mb4;

-- ============================================================
-- {项目名} — 完整建表脚本
-- 基于系统设计文档 vX.X (YYYY-MM-DD)
-- 共 {N} 张表，按限界上下文分区
-- ============================================================

-- ============================================================
-- {限界上下文} ({English BC Name})
-- ============================================================

CREATE TABLE IF NOT EXISTS `t_xxx` (
    `xxx_id`     BIGINT       NOT NULL AUTO_INCREMENT COMMENT 'ID',
    -- ... 业务字段 ...
    `created_at` DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `updated_at` DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (`xxx_id`),
    UNIQUE KEY `uk_xxx` (`field`),
    KEY `idx_xxx` (`field`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='表注释';
-- 写入方: {谁写哪些字段}

-- 必要时改用雪花 ID 的写法（在该表 PRIMARY KEY 注释中标注采用原因）：
--     `xxx_id`  BIGINT  NOT NULL  COMMENT 'ID(雪花)',
-- 此时**不要** AUTO_INCREMENT，由应用层在插入前生成。

INSERT INTO `t_xxx` (...) VALUES (...);  -- 种子数据（如有）
```

### 编写规则

| 类别 | 规则 |
|------|------|
| 命名 | 表 `t_` 前缀 + snake_case；列 snake_case；唯一索引 `uk_`；普通索引 `idx_` |
| 主键策略 | **默认 `BIGINT NOT NULL AUTO_INCREMENT`**；仅在以下场景改用雪花 ID（见下方"何时改用雪花"），改用时**必须**在 PRIMARY KEY 同行 `COMMENT 'ID(雪花)'` 显式标注，并去掉 `AUTO_INCREMENT` |
| 类型约定 | ID → `BIGINT`；枚举 → `TINYINT` + COMMENT 值域；计数 → `INT NOT NULL DEFAULT 0`；金额 → `DECIMAL(12,2)`；URL → `VARCHAR(500)` |
| 时间 | `created_at` + `updated_at`（后者带 `ON UPDATE`） |
| 注释 | 每列 `COMMENT`；枚举列标注完整值域；表定义后用 `--` 标注写入方 |
| 种子数据 | INSERT 语句紧跟对应表 |
| 纯净性 | **不含**索引用途说明、API 映射、业务逻辑。这些在 system-design § 三 |

#### 何时改用雪花 ID（满足任一即可，且必须在表 DDL 注释中写明原因）

| 触发条件 | 场景示例 |
|---------|---------|
| **分库分表** | 已规划水平拆分（`t_order` 按 `user_id` 取模分 16 库），自增主键跨库冲突 |
| **多写入源 / 离线生成** | 多服务或边缘端在落库前需先持有 ID（消息队列事件、客户端预生成、跨库聚合） |
| **数据迁移与合并** | 需要从外部系统导入或多环境数据合并，自增 ID 区间会冲突 |
| **ID 不可被遍历/猜测** | 主键直接对外暴露在 URL/分享链接（如 `/posts/{id}`），自增易被爬取或推算业务体量 |
| **强时间趋势主键** | 业务依赖主键蕴含写入时间序的索引/分区策略 |

**反例（不要为了"看起来高级"而上雪花）**：单库单实例、ID 仅内部使用、写入 QPS < 1k、无水平拆分计划的常规业务表，全部用 `AUTO_INCREMENT`。

> 与 `BACKEND_RULE` 的关系：本规则是设计期默认值。若 `BACKEND_RULE`（`.qoder/rules/backend-fastapi.mdc`）显式约定了项目主键策略，以 `BACKEND_RULE` 为准（按 SKILL.md "文档优先级"条款）。

### 与其他文档的对应

- 每张表 ↔ system-design § 二 聚合根字段树中的 `→ 物理表 t_xxx`
- 每个 BC 分区 ↔ system-design § 2.1 限界上下文
- 枚举值域 ↔ 领域模型枚举 ↔ api-contract enum（三源一致）

---

## api-contract.* — 接口契约

技术格式跟随项目（TypeSpec / OpenAPI / Proto / GraphQL Schema）。如有合约编写规范（如 `.qoder/rules/typespec.mdc`），严格遵循。

### 技术无关的五段结构

| 段 | 内容 |
|----|------|
| § 0 | 全局元信息：服务名 / 版本 / 全量错误码表 / 通用约定 / 关联文档 |
| § 1 | 公共模型：统一响应体 / 分页 / 鉴权 Header / 全局枚举 |
| § 2 | 响应模型（面向视图的 VO/DTO） |
| § 3 | 请求模型（Request/Query） |
| § 4 | 路由定义（按业务域分组，标注鉴权级别 + 显式错误码） |

### 与其他文档的配合

| 对应关系 | 说明 |
|---------|------|
| API 编号 | 每个接口有唯一编号（如 API001），在 system-design § 四、business-rules 章节标题中同步使用 |
| 枚举三源一致 | 合约 enum = system-design 领域枚举 = db-schema COMMENT 值域 |
| 错误码分工 | 合约标注显式错误码编号 + 一句话描述；触发条件的完整逻辑在 business-rules |
| 幂等标注 | 写接口注释中标注幂等策略概要 |
