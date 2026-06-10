# 知识库设计方案：FastGPT + defect-kb + 知识护城河 三源融合

> **一句话定位**：一个会随 AI Coding 流程**新陈代谢**的领域知识库 —— 开发时自动喂知识防踩坑，交付后自动抽知识沉淀，并持续做成熟度治理。它不是文档库，是 AI 编码 SOP 的"长期记忆器官"。

---

## 〇、文档用途

- **面试讲解材料**：完整呈现"知识即护城河"的工程化落地，体现 Agent 工程 + 知识管理双重能力
- **后续开工蓝图**：架构、Schema、钩子伪代码、UI 线框、里程碑一应俱全，重开仓库即可 scaffold

---

## 一、三源融合：各补哪一层

| 来源 | 贡献 | 落到知识库的哪一层 |
|---|---|---|
| **FastGPT** | 产品形态：QA 卡片、混合检索+rerank、单点搜索测试、调用链路日志、评测、多库复用 | **界面层 / 交互形态**（怎么给人看、怎么测） |
| **现有 defect-kb skill** | 引擎能力：类型化卡片、语义+混合+CrossEncoder、LLM-as-Judge 门禁、五层存储、双记忆(dev_context+kb)、Auto-RAG 注入 | **引擎层**（怎么存、怎么检索、怎么判质量） |
| **《Harness 不是目的，知识才是护城河》** | 治理思想：知识分层/分型、成熟度三级、自动衰减、矛盾 Lint、独立 git repo、知识复利 | **治理层 / 魂**（怎么不腐烂、怎么复利） |

三层合起来 = **形(FastGPT) + 核(你的引擎) + 魂(文章治理)**。
- 缺界面层 → 黑盒，难展示、难协作
- 缺治理层 → 退化成 FastGPT 那种"通用文档库"，知识会腐烂

---

## 二、内核三层架构

```
┌──────────────────────────────────────────────────────────┐
│ 界面层   知识图谱 / 健康仪表盘 / 检索回放 / 卡片详情          │  ← 借 FastGPT 形态
├──────────────────────────────────────────────────────────┤
│ 治理层   类型化·五层·成熟度衰减·矛盾Lint·引用闭环·复利        │  ← 文章的魂（护城河）
├──────────────────────────────────────────────────────────┤
│ 引擎层   统一卡片 + 语义/混合检索 + CrossEncoder rerank      │  ← 你已有
│          + LLM-as-Judge 质量门禁                            │
├──────────────────────────────────────────────────────────┤
│ 真相源   git-tracked JSONL/Markdown（cards / events）       │  ← 文件即状态机
└──────────────────────────────────────────────────────────┘
```

**真相源原则**：UI 永远不直接写 JSONL/Chroma，所有写操作走引擎 CLI（保证质量门禁、衰减、Lint 不被绕过）。UI 以只读为主，可发起"建议入库/裁决矛盾"动作 → 交引擎执行。

---

## 三、关键：和 AI Coding SOP 咬合成"知识飞轮"

知识库必须**插进流程**，形成 消费 → 生产 → 治理 的闭环，而不是放在旁边当摆设。

```
                ┌─────────────── 知识飞轮 ───────────────┐
                ↓                                         │
  [1] 迭代前：注入          [2] 开发中：注入          [3] 交付后：抽取 + 治理
  start-iteration          planned-development        code-review / post-fix-hook
  prd-opt                  fix-bug-ui                  │
  system-design-opt        │                           ├─ 抽新缺陷 → LLM-Judge 门禁 → 入库(draft)
  │                        │                           ├─ 成熟度衰减 / 矛盾 Lint
  ├─ RAG 历史决策(dev_ctx)  ├─ Auto-RAG 注入相关          └─ 命中效用回写 → 升/降级
  └─ 注入同类 proven 踩坑     缺陷卡，防重复踩坑           │
                ↑                                         ↓
                └────────────── 知识复利（越用越准）──────┘
```

### 三个咬合点

| 点 | 阶段 | 触发 skill | 动作 | 价值 |
|---|---|---|---|---|
| **[1] 迭代前** | 消费·决策记忆 | start-iteration / prd-opt / system-design-opt | 按需求关键词检索 dev_context 历史决策 + proven 级踩坑卡，注入上下文 | "上次为什么这么设计、踩过什么"先知道 |
| **[2] 开发中** | 消费·语义记忆 | planned-development / fix-bug-ui | Auto-RAG 静默检索相关缺陷卡，编译/枚举/缓存类坑前置警告 | 同一个坑不踩第二次 |
| **[3] 交付后** | 生产 + 治理 | code-review 通过 / post-fix-hook | 抽取新缺陷 → LLM-Judge 6 维门禁 → 入库；效用回写升降级；矛盾 Lint | 知识复利落成可运行钩子 |

---

## 四、统一卡片 Schema（融合三源）

```yaml
id: card-001
type: pitfall              # 文章：分型 model/decision/guideline/pitfall/process
layer: project             # 文章：五层 personal/team/tech-wiki/biz-wiki/project
maturity: verified         # 文章：三级 draft/verified/proven + 自动衰减

# ── 内容（FastGPT 的 QA 模式 + 你的结构化根因）──
signal: "枚举字面值漂移导致 /progress/cities 返回 500"   # QA 的 Q：报错信号
root_cause: "DB 存了 custom_progress 脏数据，代码侧 enum 无此值，反序列化抛异常"
fix: "枚举反序列化加 lenient 兜底 + Flyway 清脏数据 + code-db 一致性巡检"  # QA 的 A：可移植方案
platform: [backend]

# ── 咬合 AI Coding 流程 ──
sop_stage: [development, review]   # 新增：作用于哪个流程阶段

# ── 引擎 ──
embedding_ref: chroma://defect-kb/card-001

# ── 治理：效用度量（不是单纯热度）──
stats:
  hits: 12                 # 被检索命中次数
  adopted: 9               # 被实际采纳次数 → 决定升降级（效用 ≠ 热度）
  last_hit: 2026-06-01
  decay_score: 0.82        # 随时间衰减，低于阈值触发降级/归档

# ── 治理：知识血缘 ──
references: [card-003]     # 引用闭环：本卡基于/修正了哪些卡
contradicts: []            # 矛盾 Lint 标记
```

**比 FastGPT 的 QA 多出来的字段**（= 面试时"我比通用库多想的那层"）：
`type` / `layer` / `maturity` / `sop_stage` / `stats.adopted` / `references` / `contradicts`

---

## 五、三个咬合钩子（伪代码）

### 钩子 1：迭代前注入（消费）

```python
# 挂在 start-iteration / prd-opt / system-design-opt 入口
def on_iteration_start(requirement_text):
    keywords = extract_keywords(requirement_text)
    platform = infer_platform(requirement_text)

    # 双记忆检索
    decisions = dev_context.search(keywords, top_k=3)          # 决策记忆
    pitfalls  = kb.search(keywords, platform=platform,
                          maturity=["proven", "verified"],     # 只注高成熟度
                          type=["pitfall", "decision"], top_k=3)

    if decisions or pitfalls:
        inject_context(format_compact(decisions, pitfalls))    # 紧凑注入，省 token
```

### 钩子 2：开发中 Auto-RAG（消费）

```python
# 挂在 planned-development / fix-bug-ui，静默执行
def on_task_start(task_desc, error_log=None):
    query = error_log or task_desc
    hits = kb.hybrid_search(query,
                            weights={"semantic": 0.7, "keyword": 0.3},
                            rerank=True,            # CrossEncoder
                            min_similarity=0.6,
                            top_k=2)
    for h in hits:
        warn(f"⚠️ 相关历史缺陷：{h.signal} → {h.fix}")
        kb.record_hit(h.id)                         # 命中回写（治理输入）
```

### 钩子 3：交付后抽取 + 治理（生产）

```python
# 挂在 code-review 通过 / post-fix-hook
def on_delivery(conversation, diff):
    candidate = extract_defect_card(conversation, diff)   # LLM 抽取
    score = llm_judge(candidate, dims=[                   # 6 维门禁
        "signal_clarity", "root_cause_depth", "fix_portability",
        "generality", "non_duplication", "evidence"])
    if score.pass_:
        if dup := kb.find_duplicate(candidate):
            kb.merge_or_skip(dup, candidate)
        elif conflict := kb.find_contradiction(candidate):
            kb.flag_lint(conflict, candidate)            # 矛盾 → 人工裁决
        else:
            kb.insert(candidate, maturity="draft")       # 新卡入库
    govern()                                              # 衰减扫描 + 升降级

def govern():
    for card in kb.all():
        card.stats.decay_score = decay(card.stats.last_hit)
        if card.stats.adopted >= 3:  card.promote()       # draft→verified→proven
        if card.stats.decay_score < THRESHOLD: card.archive()
```

---

## 六、UI 四页线框（借 FastGPT 组件）

### 页 1 · 健康度仪表盘（recharts）— 证明"在治理"
```
┌─ 知识健康度 ──────────────────────────────────┐
│ 成熟度分布   [draft 12｜verified 28｜proven 9]  │ 堆叠柱
│ 衰减预警     5 张卡 30 天未命中 ⚠️               │ 列表
│ 命中/采纳率  命中 142 次｜采纳 89 次｜采纳率 63% │ 折线
│ Top 复发缺陷 枚举漂移 ×12｜缓存POJO ×8 ...       │ 排行
│ Lint 待办    2 条矛盾待裁决 🔴                   │ 待办
└────────────────────────────────────────────────┘
```

### 页 2 · 卡片详情 + 生命周期时间线
```
┌─ card-001  [pitfall][project][verified]──────┐
│ Signal:    枚举字面值漂移导致 500             │
│ Root cause:...   Fix:...   Platform:backend  │
│ ── 生命周期 ──                                │
│ draft(5/12) → verified(5/20) → [proven?]      │ 时间线
│ ── 引用血缘 ── references: card-003           │
│ ── 命中历史 ── 12 hits / 9 adopted            │
└───────────────────────────────────────────────┘
```

### 页 3 · 知识图谱（react-flow）— 一眼看出知识网络
```
节点 = 卡片（按 type 着色，按 maturity 调透明度）
边   = references(引用) / contradicts(矛盾,红) / promotion(提升血缘)
能看出：缺陷簇、孤立卡、矛盾对、跨层提升路径
```

### 页 4 · 检索回放（对标 FastGPT 单点搜索测试）— 证明"RAG 真在跑"
```
┌─ 输入报错/查询 ───────────────────────────────┐
│ [/progress/cities 偶发 500_____________] 🔍   │
├─ 命中结果（可调检索配置：权重/rerank/top-k）──│
│ #1 card-001  sem .89 kw .72 → rerank .91 ✅采纳│
│ #2 card-007  sem .81 kw .40 → rerank .68      │
│ ── 过滤器（你独有）── type▾ layer▾ maturity▾  │
└───────────────────────────────────────────────┘
```

---

## 七、落地里程碑

| 阶段 | 内容 | 产出 |
|---|---|---|
| **第 0 步** 引擎补字段 | schema 加 `type/layer/maturity/sop_stage/stats/references`；补衰减+引用闭环逻辑 | 仪表盘/图谱有数据可画 |
| **第 1 步** 咬合钩子（最重要） | 跑通"交付后抽取入库 + 开发中 Auto-RAG 注入"两个钩子 | **飞轮能转的最小闭环** |
| **第 2 步** 界面 | 仪表盘 → 卡片详情 → 知识图谱 → 检索回放 | 可视化 + 面试 demo |

> ⚠️ **顺序铁律**：先让飞轮转（钩子）再做好看（UI）。没有第 1 步，UI 只是静态展示；有了第 1 步，知识库才"活"。

**技术栈**：复用 frontend-admin 的 Next.js + React + Tailwind；图表 recharts；图谱 react-flow；只读 API 用 Next Route Handler 包一层现有 defect-kb CLI/数据。

---

## 八、三方对比（收口表）

| 维度 | Dify | FastGPT | 本方案（defect-kb+） |
|---|---|---|---|
| 定位 | workflow/agent 优先 | 知识库优先 | 缺陷领域知识 + AI Coding 咬合 |
| 入库单元 | 文档→chunk | 文档→chunk / QA 对 | **类型化 Experience Card** |
| 检索 | 向量/混合/rerank | 向量/混合/rerank | 向量/混合/**CrossEncoder rerank** ✅ |
| 搜索测试 | Hit Testing | 单点搜索测试 | 检索回放（+类型/成熟度过滤） |
| 调用日志/评测 | 有 | 有 | events.jsonl + LLM-Judge |
| **成熟度/衰减** | ❌ | ❌ | **✅ 独有** |
| **五层/跨项目提升** | ❌ | ❌ | **✅ 独有** |
| **矛盾 Lint/引用闭环** | ❌ | ❌ | **✅ 独有** |
| **与研发流程咬合** | ❌ | ❌ | **✅ 独有（知识飞轮）** |

---

## 九、面试话术

**总纲（30 秒）**
> "我把它设计成 AI Coding 流程的**长期记忆器官**：开发前注入历史决策、开发中 Auto-RAG 防重复踩坑、交付后抽取沉淀并做成熟度治理，形成知识飞轮。对标 FastGPT/Dify 这类通用知识库，我的检索层对齐（混合+rerank），但多了**知识生命周期治理**和**与研发流程的咬合**——所以它越用越准，是会复利的工程资产，不是静态文档库。"

**对标 FastGPT（差异化）**
> "FastGPT 的 QA 拆分思路跟我的缺陷卡片一致，检索层也对齐。但它入库即终态、不会演化。我多了一层知识生命周期治理：卡片有成熟度会衰减、跨项目会提升、矛盾会被 Lint、命中后效用回写决定升降。它是'检索引擎'，我的是'会新陈代谢的知识资产'。"

**呼应文章（高度）**
> "正如《Harness 不是目的，知识才是护城河》说的——工具人人可得，沉淀下来的领域知识才是壁垒。我这套就是把这个理念工程化：知识不仅被存储和检索，还被治理、被复利，并真正咬进了研发流程。"

**可能的追问 & 应答**
- Q：怎么保证入库知识质量？ → LLM-as-Judge 6 维门禁 + draft 起步 + 采纳验证才升级
- Q：知识会不会越积越多变噪音？ → 自动衰减 + 矛盾 Lint + 归档，效用驱动而非数量驱动
- Q：效用怎么量化？ → 区分 hits(命中) 和 adopted(采纳)，用采纳率而非热度衡量价值
- Q：和 dev_context 什么关系？ → 双记忆：dev_context 是情景记忆(决策/演进)，defect-kb 是语义记忆(可泛化缺陷)，迭代前两者都注入
```
