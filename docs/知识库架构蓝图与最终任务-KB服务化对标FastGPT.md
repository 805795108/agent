# 知识库架构蓝图 & 最终任务清单
## KB-as-a-Service · 对标 FastGPT · 渐进式预留架构

> 本文是 `defect-knowledge-base` 从「个人 CLI 工具」升级为「团队知识库服务」的**工程施工图**。
> 上游设计依据：`知识库设计-FastGPT融合defect-kb与知识护城河.md`（理念）、`知识库升级-任务清单v2.5增量.md`（治理增量）。
> 核心约束：**北极星对标 FastGPT，但一步步迭代；现在只预留架构插槽，不过度建设。**

---

## 0. 北极星与原则

**北极星**：最终形态对标 FastGPT —— 一个基于 LLM 的知识库问答系统，具备
开箱即用的数据处理、多模型调用、可视化 Flow 工作流编排、QA 结构化、易调试（全链路 trace）、
强 API 集成、AI 客服 App。

**三条铁律（防止"对标"变"推倒重来"）：**
1. **引擎不换语言**：检索/治理核心留在 Python（ChromaDB + sentence-transformers + cross-encoder 是护城河）。FastGPT 形态用「服务 API + TS 前端」去长，不重写引擎。
2. **预留 ≠ 实现**：每层定义稳定接口（seam），当前阶段给最小实现或占位，后续无痛替换。
3. **真相源是 git JSONL**：服务只是它的「带锁读写网关 + 索引」。DB/向量库都是可替换的派生索引，不是真相。

---

## 1. 分层架构（8 层 · 标注 now / 预留）

```
┌────────────────────────────────────────────────────────────────────┐
│ L8  UI 控制台 (TS / Next.js)                                          │
│     now: 健康仪表盘 / 知识图谱 / 检索回放 / 卡片详情                    │
│     预留: 数据集管理 · Flow 编辑器 · App 调试台                        │
├────────────────────────────────────────────────────────────────────┤
│ L7  App / Assistant 层（AI 客服）            ★预留（占位 schema）       │
│     App = system_prompt + 绑定 collections + model + workflow          │
├────────────────────────────────────────────────────────────────────┤
│ L6  编排层 Orchestration                                              │
│     now: SOP skills（声明式 dependencies/react）                       │
│     预留: Flow 引擎（节点 = L4 服务操作，见 §4 节点目录）              │
├────────────────────────────────────────────────────────────────────┤
│ L5  模型层 ModelProvider（chat / embedding / rerank）  多模型          │
│     now: llm.py 多 provider + local 零钥匙降级                         │
├────────────────────────────────────────────────────────────────────┤
│ L4  服务 / API 层  KB-as-a-Service ★唯一入口                          │
│     读写/治理全部收口；版本化 /api/v1；auth 中间件占位；trace 注入      │
├────────────────────────────────────────────────────────────────────┤
│ L3  检索层 Retrieval                                                  │
│     §七 三级分层索引 + 查询预算 + rerank（hybrid 语义+关键词）          │
├────────────────────────────────────────────────────────────────────┤
│ L2  知识层 Knowledge Model                                            │
│     Collection/Dataset → Item(kind: defect-card|qa|doc-chunk|guideline)│
│     now: 只有 defect-card；kind 字段预留多形态                          │
├────────────────────────────────────────────────────────────────────┤
│ L1  存储层 Storage（真相 + 派生）                                      │
│     truth: cards.jsonl / events.jsonl（git，带锁）                     │
│     派生索引: ChromaDB（向量）  ★StorageAdapter 接口预留 DB             │
└────────────────────────────────────────────────────────────────────┘
        ▲ 消费侧只调 L4：各阶段 Agent · CLI · CI · 外部应用
```

---

## 2. 核心抽象 & 预留插槽（"预留架构"的本体）

这一节是本次加法的核心：**现在写最小实现，但把接口定死，后续 FastGPT 能力插进来即可。**

| 插槽 | 现在做什么 | 预留给谁（FastGPT 能力） | 接口形态 |
|---|---|---|---|
| **Item.kind** | 全部是 `defect-card` | QA 对 / 文档分块 / 规范条目 | schema 加 `kind` 字段，默认 `defect-card` |
| **Collection** | 单一隐式集合 | 多数据集（FastGPT dataset） | Item 加 `collection_id`，默认 `default` |
| **StorageAdapter** | JsonlStore（带锁） | DB（SQLite/PG）派生索引 | `read/upsert/query` 抽象类，JSONL 实现 |
| **ModelProvider** | llm.py（chat/embed/rerank/local） | 多模型热切换 | 已是 provider 配置，补 rerank 抽象 |
| **节点目录 NodeCatalog** | 服务 API 即节点 | Flow 可视化编排 | 每个 L4 操作登记为命名 node（输入/输出 schema） |
| **Trace** | events.jsonl | 全链路调试视图 | 每请求 `trace_id`，记录 tier/budget/分数/模型调用 |
| **App schema** | 不实现，仅 schema 占位 | AI 客服 App | `apps.jsonl` 结构定义，UI/引擎后补 |
| **AuthContext** | 单用户/无鉴权 | 多人/API-key | L4 中间件占位，注入 `actor` 到写事件 |

> 这样将来要做 FastGPT 的「可视化 Flow」时，不用改引擎——Flow 引擎只是把 NodeCatalog 里的节点连线；
> 做「多数据集」时，不用改检索——加 `collection_id` 过滤即可；做「AI 客服」时，App 绑 collection + model 调 L4。

---

## 3. FastGPT 能力 ↔ 本系统映射（对标但不照搬）

| FastGPT 能力 | 本系统对应 | 状态 |
|---|---|---|
| 开箱即用数据处理 | parser.py 标准化 + 6 维质量门禁（govern） | ✅ 已有 |
| 独特 QA 结构 | ExperienceCard：signal→root→fix→verify（比裸 QA 更结构化） | ✅ 已有，预留 `kind=qa` |
| 多模型调用 | llm.py 多 provider + 本地零钥匙降级 | ✅ 已有 |
| 可视化 Flow 工作流编排 | SOP skills（声明式）→ NodeCatalog → Flow 引擎 | 🟡 预留 seam |
| 便于调试（call trace） | events.jsonl → 结构化 Trace + 回放视图 | 🟡 部分有，P3 升级 |
| 强 API 集成 | L4 KB-as-a-Service（版本化 REST） | 🟡 P1 落地 |
| 可视化界面 | Next.js 控制台 4 页 → 数据集/Flow/App | 🟡 P2 落地，后续扩 |
| AI 客服 App | App = prompt+collection+model | ⚪ 仅 schema 占位 |
| 无限扩展 | StorageAdapter + Collection + kind 三个插槽 | 🟡 预留 |

---

## 4. L4 服务 API 契约（v1） + 节点目录

所有路径前缀 `/api/v1`；统一响应头注入 `X-Trace-Id`；写操作经 **文件锁串行化**。

**读（消费侧）**
| Method/Path | 用途 | 节点名（Flow 预留） |
|---|---|---|
| `GET /cards` | 列表（filter: layer/maturity/kind/collection/platform/archived） | `kb.list` |
| `GET /cards/{id}` | 卡片详情 + lineage | `kb.get` |
| `GET /search` | 三级检索（q/tier/budget/hybrid/rerank/sop_stage） | `kb.search` |
| `GET /stats` | 仪表盘聚合 | `kb.stats` |
| `GET /lint` | 矛盾/近重复/悬空引用 | `kb.lint` |
| `GET /trace/{trace_id}` | 单次检索全链路回放 | — |
| `GET /health` | 健康 + 引擎/索引状态 | — |

**写（全部走服务 → 引擎 → JSONL 加锁）**
| Method/Path | 用途 | 节点名 |
|---|---|---|
| `POST /cards` | govern：标准化 + 质量门禁 + 入库 | `kb.ingest` |
| `POST /cards/quick` | 快速捕获 | `kb.quick` |
| `POST /cards/{id}/promote` | 成熟度提升（draft→verified→proven） | `kb.promote` |
| `POST /cards/{id}/promote-layer` | 跨层提升（project→team→tech-wiki，需审批） | `kb.promote_layer` |
| `POST /events` | 记录 search_outcome（驱动采纳/成熟度） | `kb.feedback` |
| `POST /govern/decay` | 衰减重算 + 归档 | `kb.decay` |

> **节点目录**：每个写/读操作都登记 `{name, input_schema, output_schema}`，存为 `node-catalog.json`。
> 这是「可视化 Flow」的唯一前置——将来 Flow 编辑器读这个目录渲染可拖拽节点，不碰引擎。

---

## 5. §七 三级分层索引 + 查询预算（按需消费）

**三级索引（按知识价值分层，先查高价值、省 token）：**
- **Tier 1（权威热层）**：`layer ∈ {team, tech-wiki}` 且 `maturity = proven`。小、准、最先查。
- **Tier 2（验证层）**：`maturity = verified`（任意层）。
- **Tier 3（冷/草稿层）**：其余（draft / project / 未采纳）。

**下沉规则**：查 Tier1 → 若命中数 < 需求 或 最高分 < 阈值 → 下沉 Tier2 → 再不足 → Tier3。

**查询预算（按阶段分配，控注入量与成本，复用现有 `max_searches_per_session`）：**
| SOP 阶段 | 预算（最大注入条数 / 最深 tier） | 理由 |
|---|---|---|
| 迭代前 / PRD / 设计 | 3 条 / 到 Tier2 | 只要权威结论，省 token |
| 开发（Auto-RAG） | 5 条 / 到 Tier3 | 需具体踩坑细节 |
| Review / 修复 | 5 条 / 到 Tier3 + 强制读 contradicts | 防重复踩坑 |

---

## 6. §五 团队共享 + §六 工作流沉淀（落在 L4 之上）

- **§五 共享更新**：中心 git repo 存团队 JSONL；服务 `git pull --rebase`→写→`push` 串行化；
  追加式 JSONL（id 主键，内容不可变，仅 metadata last-writer-wins）规避冲突；
  跨层提升 `promote-layer` 需人工审批；写事件带 `actor`。
- **§六 工作流沉淀**：每个阶段 Agent 都只调 L4（消费 `kb.search` + 生产 `kb.ingest/feedback`），
  知识是工作流副产品而非额外负担。Task 5（迭代前注入）是其中一环。

---

## 7. 真相源策略（已定：JSONL + 锁）

- 真相 = `cards.jsonl` / `events.jsonl`（git，可 review/回滚，契合"文件即状态机"）。
- 服务写入用文件锁（`fcntl` / portalock）串行化；ChromaDB 是**派生**向量索引，可随时重建。
- `StorageAdapter` 接口预留：将来团队高频写压力大，可换 SQLite/PG 实现，**不改上层**。

---

## 8. 最终任务清单（P1 → P8）

> 标注：**[做]** = 本轮路线内实现；**[留]** = 仅预留接口/占位 schema，后续按需建。
> 工作量：低≈1-2 天 / 中≈2-4 天 / 高≈1-2 周（AI 编码估时）。

### 阶段一：服务化地基（让"一切走服务"成真）
- **T1 [做·中] KB 服务 L4**：FastAPI（或 stdlib 升级）包 `cmd_*` 成 `/api/v1`；写操作文件锁串行化；统一 `X-Trace-Id`；`/health`。
  - 验收：所有读写端点可用；并发写不串行损坏；CLI 行为与服务一致。
  - 依赖：现有 cli.py（已具备 govern/search/promote/decay/lint）。
- **T2 [做·低] 节点目录 NodeCatalog**：导出 `node-catalog.json`（每操作 input/output schema）。
  - 验收：文件生成；字段与 §4 表一致。这是 Flow 的唯一前置。
- **T3 [留·低] StorageAdapter 接口**：抽象 `read/upsert/query`，JSONL 实现；DB 实现留空。
  - 验收：服务通过 adapter 读写，不直接碰文件路径。
- **T4 [留·低] AuthContext 占位**：L4 中间件读 `X-Actor`（默认 local），写事件带 `actor`。
  - 验收：写事件含 actor 字段；无 token 时默认本地用户。

### 阶段二：前端控制台（TS / Next.js）
- **T5 [做·中] Next.js 迁移 4 页**：健康仪表盘 / 知识图谱 / 检索回放 / 卡片详情，全部走 L4。
  - 验收：单 HTML 行为对齐；数据均来自 `/api/v1`；无客户端直读文件。
- **T6 [留·低] 路由预留**：`/datasets`、`/flow`、`/apps` 占位页（空态 + "即将上线"）。
  - 验收：导航存在，不报错。

### 阶段三：§七 按需消费 ✅ 已实现（M3）
- **T7 [✅] 三级分层索引 + 下沉**：`_score_cards` 按 `project→team→tech-wiki` 下沉；命中阶段 `min_results` 即停。
  - 验收 ✓：`时区…`+split-tasks(min=1) → `tier_path=[tier1·project]`，team/tech-wiki 未查询，`stopped_reason=min_results_met@tier1`；命中不足时自动下沉到 team/tech-wiki。
- **T8 [✅] 阶段查询预算**：`STAGE_BUDGET` 按 SOP 阶段配 `max_cards / max_tokens / min_results`；`top_k` 可覆盖；超 token 预算截断。
  - 验收 ✓：trace.budget 记录 `tokens_used / max_tokens / stopped_reason`。
- **T9 [✅] Trace 升级**：trace 记录 `tier_path`（含每层 pool/hit）、`budget`、`decay_filtered`、每命中的 `tier/decay/adj`；`GET /trace/{id}` 回放；前端 `/replay` 页可视化 + SOP 阶段选择器。
- **衰减过滤 [✅]**：归档卡片永不进池；非 proven 且 `decay<0.25` 进 `decay_filtered` 剔除；命中分数 `× decay` 加权（`adj`）。

### 阶段四：§六 工作流沉淀 ✅ 已实现（M4）
- **T10 [✅] 全阶段 Agent 钩子**：`POST /api/v1/hook` 一个阶段一个动作。读阶段(start-iteration/prd-opt/system-design-opt/split-dev-tasks/development) 调治理检索注入(tier 封顶：1/1/2/2/3)；写阶段(review/post-fix) 调 ingest-draft / feedback。`kb.hook` 已进 NodeCatalog。
  - 验收 ✓：每次 hook 写 `kind=hook` 的 Trace；feedback 自动重算成熟度。
- **T11 [✅] 迭代前注入**：start-iteration 钩子 = 迭代描述 →`_keywords` 粗分词→ Tier1 强制 + 小预算 → `inject_md` 紧凑注入块。
  - 验收 ✓：`时区 offset 每日任务` → 只查 tier1·project，命中 DEF-20260412-006。
- **成熟度自动飞轮 [✅]**：写反馈即触发 `_recompute_maturity`（adopted≥1→verified；adopted≥3 且跨≥2 query→proven，单调幂等）。`m4_flywheel_demo.py` 实测 draft→verified→proven。详见 `M4-workflow-flywheel.md`。

### 阶段五：§五 团队共享平台
- **T12 [做·高] 中心 git store + 同步**：服务挂中心仓；pull-rebase→写→push 串行；冲突走 id 追加策略。
  - 验收：两端并发提交不丢卡片；冲突自动归并。
- **T13 [做·中] 跨层提升审批**：`promote-layer` + 审批记录（project→team→tech-wiki）。
  - 验收：提升留审批事件；未审批不生效。
- **T14 [留·中] 鉴权落地**：API-key / 用户体系替换 T4 占位。
  - 验收：写操作需有效 actor；可审计。

### 阶段六：FastGPT 形态扩展（Option C —— 复用 FastGPT，不自建）
- **T15 [留·中] 多数据集 Collection**：启用 `collection_id`；UI 数据集管理页（或映射为多个 FastGPT API 文件库）。
- **T16 [留·中] 多形态 Item.kind**：支持 `qa` / `doc-chunk` / `guideline` 入库与检索。
- **T17 [做·低·✅已实现] FastGPT API 文件库适配器**：`/v1/file/{list,content,read,detail}`，治理烘焙进边界（归档不暴露 / 按 layer 分文件夹 / maturity·decay·lineage 进正文）。
- **T18 [✅后端就绪 + 运行手册] FastGPT Flow 检索委托**：`/api/v1/search` 新增 `context_md`（LLM-ready 注入块），FastGPT Flow HTTP 节点取该字段喂 AI 节点即可。已从 `fastgpt-app` 容器内 `host.docker.internal:8765` 回连验证：返回正确下沉路径 + 治理上下文。UI 4 节点工作流构建步骤见 `fastgpt-deploy/T18-governed-flow.md`（live app 创建受 4.14.20 captcha/session 鉴权所限，故以可复现运行手册交付）。
- **T19 [留·中] 部署 FastGPT 外壳**：docker compose（Mongo + PG/向量 + AIProxy + FastGPT），挂我们的服务为 API 文件库；提供 App/Flow/对话/调试门面。
- **T20 [留·中] StorageAdapter DB 实现**：SQLite/PG 派生索引（T3 接口落地）。

---

## 9. 渐进路线图（里程碑）

| 里程碑 | 含任务 | 产出 |
|---|---|---|
| **M1 真服务** | T1-T4 | KB-as-a-Service：一切读写走服务 |
| **M2 真前端** ✅ | T5-T6 | Next.js 控制台（含 FastGPT 形态占位路由） |
| **M3 按需消费** ✅ | T7-T9 | §七 三级索引 + 预算 + 衰减 + trace 回放 |
| **M4 工作流飞轮** ✅ | T10-T11 | §六 全阶段沉淀闭环 + 成熟度自动升级 |
| **M5 团队平台** 🔵扩展 | T12-T14 | §五 共享 / 跨层提升 / 鉴权（依赖多人协作，留作扩展） |
| **M6 FastGPT 形态** | T15-T20 | T17/T18/T19 已落地(Option C)；T15/T16/T20 🔵扩展 |

> **当前状态**：M1-M4 + Option C(T17/T18/T19) 已完成。两根护城河支柱
> 「按需消费(M3) + 工作流飞轮(M4)」已立起，配合 FastGPT 外壳可端到端演示。
> **🔵 扩展项（暂不做）**：M5 团队平台（中心 git store / 跨层审批 / 鉴权）、
> T15 多数据集 / T16 多形态 kind / T20 StorageAdapter DB——插槽均已在 M1-M2 埋好，
> 后续需要时无痛长大（"现在预留架构、后续无痛长大"）。

---

## 10.5 北极星集成决策：Option C —— FastGPT 当外壳，我们的服务当后端

**决策**：不 Fork 深改 FastGPT（会埋掉护城河 + 基建重 + 升级地狱），而是
**让 FastGPT 把我们的服务挂为外部「API 文件库」**，FastGPT 出 App/Flow/对话/调试门面，
治理（成熟度/衰减/血缘/Lint/分层）全留在我们的服务。

**已验证的 FastGPT「API 文件库」契约**（doc.fastgpt.io）——信封 `{success,message,data}` + `Authorization: Bearer`：
| 端点 | 用途 | 我们的实现 |
|---|---|---|
| `POST /v1/file/list` `{parentId,searchKey}` | 文件树 | 根→**按 layer 分文件夹**；层→卡片；searchKey→扁平命中 |
| `GET /v1/file/content?id=` | 文件正文 | 卡片→markdown，**治理烘焙进正文**（maturity/decay/lineage） |
| `GET /v1/file/read?id=` | 查看原文链接 | 指向我们仪表盘 `/cards/{id}` |
| `GET /v1/file/detail?id=` | 文件元数据 | 卡片元数据 |

**两种集成模式**：
- **模式 1（入库式，已实现）**：FastGPT 拉我们的"文件"→自己切块/embedding/检索。治理 *生命周期* 全在我们这边；归档卡不暴露（衰减边界生效），但 FastGPT 的 RAG 检索用的是它自己的向量召回，不是我们的三级治理检索。
- **模式 2（检索委托，进阶）**：在 FastGPT Flow 里用 **HTTP 节点调我们的 `/api/v1/search`** → 完全用我们的三级分层 + 查询预算 + rerank 召回，再喂给 LLM。要全治理检索时走这条。

**护城河安全**：无论哪种模式，maturity/decay/lint/lineage/质量门禁/Auto-RAG 都在我们的服务，FastGPT 只是消费门面。

---

## 10. 改造影响评估（在原 P1-P5 基础上）

- **不变**：引擎语言、检索算法、JSONL 真相源、治理逻辑（promote/decay/lint 已完成）。
- **新增（相对原 P1-P5）**：4 个预留插槽（NodeCatalog / Collection+kind / StorageAdapter / App schema）+ 1 个 Trace 升级。
- **额外工作量**：插槽多为"定义接口 + 加字段"，约 **+1-2 天**摊入 M1-M2，**不推迟主线**。
- **回报**：避免将来对标 FastGPT 时重构引擎与存储——一次设计、长期复用。
