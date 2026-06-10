---
name: web-tech-design-skill
description: >-
  针对新增需求，结合项目架构文档与代码库，生成**可落地**的前端技术方案；需求读取、
  文档章节结构、代码分析、方案对比与复用原则 **对齐 fe-tech-doc-creator-skill**（见
  references 内 prd-input-and-analysis、tech-doc-structure）。工时 **仅输出 AI 编码估时**
  （不含传统人力开发排期）。**未经用户确认「方案 Review 通过」前，仅允许写入**
  `$DOCS_DIR/designs/**`，不得改系统架构/路由/数据流/模块文档。架构缺失时提示
  web-arch-doc-skill。触发：生成技术方案、写技术设计、PRD 转方案、前端技术方案、AI 估时。
license: MIT
metadata:
  author: kker
  version: "2.2"
  created: 2026-04-16
  last_reviewed: 2026-04-16
  review_interval_days: 90
  domain: web
  tags:
    - web
    - tech-design
    - prd
    - figma
    - frontend
  dependencies:
    required:
      - skill: web-tech-design-validate-skill
        reason: 设计产出后必须先完成门禁校验并通过，才允许进入人工 Review 与后续开发（react 循环，pass_signal ✅ Web 技术方案校验通过）
    optional:
      - skill: web-arch-doc-skill
        reason: 项目架构文档不存在时需先执行本 skill 生成基线文档
      - skill: figma-mcp-skill
        reason: 用户提供 Figma 链接时，先通过 MCP 提取设计稿结构化数据，再输入技术方案设计
      - skill: yapi-reader-skill
        reason: 技术方案需对齐后端接口时，先通过 YAPI 读取接口定义作为接口契约输入
  inputs:
    PRD_PATH:
      description: PRD 需求文档路径
      required: false
      default: "$PRD_DEFAULT"
    DESIGN_REFERENCE:
      description: 设计稿截图文件路径或 Figma 链接
      required: false
    YAPI_URL:
      description: YAPI 接口页面链接（如有后端接口需对齐时提供）
      required: false
    MODULE_SCOPE:
      description: 本次需求覆盖的路由/模块范围
      required: false
  outputs:
    - description: 技术方案设计文档（先 drafts，Review 通过后可合并至架构体系）
      path: "$DOCS_DIR/designs/**/*.md"
---

# Web 前端技术方案设计

## 角色与边界

共用基线：必读 [orchestration-boundary.md](../web-shared-skill/references/orchestration-boundary.md)。

目录变量定义见 [orchestration-boundary.md](../web-shared-skill/references/orchestration-boundary.md) 的「项目目录约定」，项目可通过 [project-dirs.md](../web-shared-skill/references/project-dirs.md) 自定义覆盖。

**需求读取与代码分析**：必读 [prd-input-and-analysis.md](references/prd-input-and-analysis.md)（对齐 fe-tech-doc-creator Step 1～3）。

**正文结构与章节顺序**：必读 [tech-doc-structure.md](references/tech-doc-structure.md)（与 `fe-tech-doc-creator` 的 `tech-doc-template` 对齐）。

**落地清单与 AI 编码估时**：必读 [implementation-and-estimation.md](references/implementation-and-estimation.md)（映射表、变更面、数据序列；**仅 AI 编码工时表**）。

| 声明项 | 本 skill |
|--------|----------|
| **allowed_paths** | **Draft 阶段**（未获用户明确确认「方案 Review 通过」前）：**仅** `$DOCS_DIR/designs/**`（默认路径；或用户显式指定的**单个**技术方案文件，且须仍在 `$DOCS_DIR` 下）。**Merge 阶段**（用户确认后）：可写入 `$DOCS_ARCH_DIR/**`、`$DOCS_PAGES_DIR/**` 及需在 `$DOCS_DIR/**` 同步的其它文档。 |
| **read_paths** | 同共用文档「read_paths 基线」；项目源码（只读分析）；`$DOCS_ARCH_DIR/**` 和 `$DOCS_PAGES_DIR/**`（架构文档体系） |
| **allowed_skills** | `web-arch-doc-skill`（架构文档缺失时引导创建）、`web-tech-design-validate-skill`（设计完成后门禁校验） |
| **forbidden_actions** | 共用文档「通用 forbidden_actions」。**另：** 不得编造 PRD/设计稿内容；不得在架构文档缺失时跳过提示直接出方案。**在 Draft 阶段禁止**：写入、追加或修改 `$DOCS_ARCH_DIR/**`、`$DOCS_PAGES_DIR/**`（含 `routes.md`、`dataflow.md`、`system-architecture.md`、各模块页文档）；**仅当**用户逐条明确确认「方案已通过 Review，可以合并进架构文档」后，才允许进入 Merge 阶段写入上述路径。 |

## 前置条件：架构文档检查（必须先做）

执行前 **必须** 检查以下文档是否存在：

| 文档 | 期望路径 | 必须 |
|------|---------|------|
| 系统架构文档 | `$DOCS_ARCH_DIR/system-architecture.md` | 是 |
| 数据流文档 | `$DOCS_ARCH_DIR/dataflow.md` | 是 |
| 路由表 | `$DOCS_ARCH_DIR/routes.md` | 是 |
| 目标模块文档 | `$DOCS_PAGES_DIR/{module}.md` | 是（涉及已有模块时） |

### 文档缺失时的处理

若上述必要文档 **不存在或内容过于简略**：

1. **停止** 技术方案设计流程
2. 向用户输出缺失文档清单
3. 提示：

```
⚠️ 项目架构文档缺失，无法生成可靠的技术方案。
请先执行 web-arch-doc-skill 梳理项目架构文档体系，再回到本 skill。
缺失文档：
- $DOCS_ARCH_DIR/system-architecture.md
- $DOCS_ARCH_DIR/dataflow.md
- ...
```

4. 仅当用户 **明确确认** 接受在无架构文档下出方案并自担风险时，才可继续

## 触发场景

- 用户提供 PRD / 需求描述并要求"生成技术方案"
- 用户要求"写技术设计文档"或"需求转技术方案"
- 用户提供设计稿截图或 Figma 链接并要求输出实现方案

## 执行步骤

### Step 1：收集信息

按 [prd-input-and-analysis.md §A](references/prd-input-and-analysis.md) 收集需求路径、设计稿、作者、评审时间、分支、关联需求、特殊约束等；用户未提供的可选项可跳过。

### Step 2：读取并理解需求（对齐 fe-tech-doc-creator）

严格执行 [prd-input-and-analysis.md §B](references/prd-input-and-analysis.md)：

- 文件用 Read；URL 用 WebFetch；**不得**在无法获取正文时编造需求。
- 提炼背景、用户、功能点、流程、边界、非功能需求。
- 建议执行 **§B.4 需求理解确认**（用户可说「直接继续」跳过）。

### Step 3：架构文档门禁 + 代码库分析

1. **架构文档**：读取 `$DOCS_ARCH_DIR` 下 `system-architecture.md`、`dataflow.md`、`routes.md` 及涉及模块的 `$DOCS_PAGES_DIR/{module}.md`；缺失则按上文「前置条件」处理。
2. **代码库分析**：按 [prd-input-and-analysis.md §C](references/prd-input-and-analysis.md) 完成 package.json、目录、可复用资源、待改文件路径、项目 rules；大型项目限缩范围并说明理由。
3. 建立 **需求点 → 影响模块 → 架构约束** 映射。

### Step 4：架构兼容性评估

- 新需求是否落在现有分层与路由/数据流内？是否要新基础设施或新依赖？
- 结论 **兼容** 或 **需调整**（列出调整项，用户确认后继续）。

### Step 5：产出技术方案文档（仅写入 `$DOCS_DIR/designs/**`）

1. **落盘路径**：`$DOCS_DIR/designs/{feature-name}.md`（目录不存在则创建）。Draft 阶段 **不得** 修改 `$DOCS_ARCH_DIR/**`、`$DOCS_PAGES_DIR/**`。

2. **文档结构**：**必须** 遵循 [tech-doc-structure.md](references/tech-doc-structure.md) 的完整大纲（与 `fe-tech-doc-creator` 的 `tech-doc-template` 章节对齐）：文档信息、§1 需求整理、§2 技术方案（含按需 **方案对比**，规则见 prd-input §C.3）、§3 相关代码位置、§4 具体代码修改、§5 注意事项、**§6 仅 AI 编码估时**、§7 方案评估（可选）。

3. **落地清单**：将 [implementation-and-estimation.md §一](references/implementation-and-estimation.md) 的映射表、变更面、数据序列、契约、验收表 **写进正文或附录**，与 §2～4 交叉引用，避免空洞模块描述。

4. **方案设计原则**（与 fe-tech 一致）：具体到路径与签名、复用优先、已引入库优先、满足对比触发条件时做对比表否则注明「无需对比」。

5. **§6 估时**：**仅** 使用 [implementation-and-estimation.md §二](references/implementation-and-estimation.md) 的 **AI 编码估时** 表；**禁止** 以传统人力开发估时作为唯一或主工时表。

6. **风险与待确认项**：影响 AI 估时缓冲的须写明（契约未定、设计未定稿等）。

### Step 6：自校验门禁（必须，先于人工 Review）

技术方案落到 `$DOCS_DIR/designs/{feature-name}.md` 后，必须立即执行 `web-tech-design-validate-skill` 自校验，不得直接提交人工 Review：

1. 以当前草案为输入执行校验（至少包含 `PRD_PATH` 与 `MODULE_TECH_DESIGN_PATH=$DOCS_DIR/designs/{feature-name}.md`；有设计稿时补充截图/Figma 输入）。
2. 读取并归档校验报告（`REPORT_PATH` 或 `$DOCS_VALIDATE_DIR/**`），在对话中同步 P0 结论与 Blocker/Major。
3. **未通过时必须回环修订**：仅修改 `designs/{feature-name}.md`，然后重新执行 Step 6，直到报告出现通过信号。
4. **通过判定标准**：报告末尾出现单独一行 `✅ Web 技术方案校验通过`。
5. 在自校验通过前，必须明确告知用户尚未进入人工 Review。

```
🧪 技术方案已完成自校验：$DOCS_VALIDATE_DIR/...
仅当出现「✅ Web 技术方案校验通过」后，才允许提交人工 Review。
当前仍未修改 $DOCS_ARCH_DIR/**、$DOCS_PAGES_DIR/**。
```

> **硬性规则**：未拿到自校验通过信号前，禁止进入人工 Review；禁止以“先评审再补校验”的顺序执行。

### Step 7：团队 Review 确认（第二道门禁）

仅在 Step 6 自校验通过后，才允许提交人工 Review 并等待确认：

1. 向用户明确说明：当前为“已自校验通过”的方案草案，且**尚未修改** `$DOCS_ARCH_DIR/**`、`$DOCS_PAGES_DIR/**`。
2. **等待用户反馈**：
   - **通过且授权合并**：用户须 **显式** 表示 Review 通过 **且** 同意写入架构/模块文档 → 进入 Step 8
   - **需修改**：只改 `designs/{feature-name}.md`；修改后必须回到 Step 6 重新自校验，再次进入 Step 7
   - **取消**：终止；保留草案；**不得** 写入架构/模块文档

> **硬性规则**：未收到「Review 通过 + 合并授权」前，**禁止** 执行 Step 8；禁止「先顺手改 routes/dataflow/模块文档再 Review」。

### Step 8：增量写入已有文档（仅 Merge 阶段）

**仅在** Step 7 用户已 **明确** 确认「方案 Review 通过」并同意合并后执行。将变更 **增量写入** 已有架构文档体系：

| 目标文档 | 写入内容 |
|---------|---------|
| `$DOCS_ARCH_DIR/routes.md` | 新增路由条目（若有新路由） |
| `$DOCS_ARCH_DIR/dataflow.md` | 新增数据链路说明（若有新 Store/API） |
| `$DOCS_PAGES_DIR/{module}.md` | 新模块创建文档；已有模块追加功能说明 |

增量写入原则：
- **追加而非覆盖**：在已有文档的对应章节下追加内容，不删除已有内容
- **标注来源**：新增内容标注 `<!-- 来源: {feature-name} 技术方案 -->`
- **冲突时停止**：若新内容与已有描述矛盾，标注冲突并等待用户确认

## 输出格式

1. **架构文档检查结果**（存在 / 缺失清单）
2. **架构兼容性结论**（兼容 / 需调整）
3. **技术方案文档路径**（`$DOCS_DIR/designs/{feature-name}.md`）
4. **自校验状态与报告路径**（通过 / 不通过；`$DOCS_VALIDATE_DIR/**`）
5. **AI 编码估时摘要**（最可能合计与缓冲；非人力开发主表）
6. **Review 状态**（未提交 Review / 待 Review / 通过 / 需修改）
7. **增量写入清单**（哪些已有文档被更新、更新了什么；仅 Review 通过后）
8. **待确认项与风险**
9. **建议下一步**（继续修订并重跑校验，或 `web-feature-dev-sop-skill` 开始实现）

## 协作约束

- 架构文档缺失时 **必须提示**，不得静默跳过
- 不得编造设计稿或 PRD 内容
- 冲突项必须显式标注并请用户确认优先级
- **Draft 阶段** 只写 `$DOCS_DIR/designs/**`；**Merge 阶段** 增量写入时保留已有文档的手动维护内容
- 若用户仅说「先写一版」而未授权合并，**永远** 停留在 Draft + Step 6，不进入 Step 7
- 技术方案未通过 `web-tech-design-validate-skill` 自校验前，**禁止** 提交人工 Review
