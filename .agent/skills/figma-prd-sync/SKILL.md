---
name: figma-prd-sync
description: |
  把 Figma 设计稿的评论、顶层 Frame、PRD 页面三层关系，以及元素级
  （PRD §x.y.F0xx / B0xx ↔ Figma 子节点）映射，同步导出到 prd/figma-refs/
  下的五份 Markdown：comments.md（评论原始视图）、figma-prd-map.md（顶层
  Frame ↔ PRD 页面静态映射）、comments-prd-map.md（评论 × 顶层 Frame × PRD
  三层对照）、figma-prd-elements.md（PRD 元素锚点 ↔ Figma 子节点细粒度
  对照）、figma-rename-suggestions.md（给设计师的 Figma 改名建议清单，
  让命中率自然提升）。基于 Figma REST API + PAT，PRD 关键词字典统一在
  scripts/figma-build-prd-map.py 维护，PRD 元素锚点由
  scripts/extract-prd-elements.py 从 PRD §4.x 自动抽取。
  触发词："拉 Figma 评论"、"导出 Figma 评论"、"同步 Figma"、"对齐 Figma 和 PRD"、
  "figma comments"、"figma-prd"、"figma-prd-sync"、"Figma 评论到 PRD"、
  "评论挂在哪个 PRD 页面"、"Figma 顶层 Frame 对照"、"刷新 figma-refs"、
  "PRD 元素对应 Figma 按钮"、"Figma 子节点对照"、"figma 元素映射"、
  "elements-map"、"PRD 锚点 figma"、"figma 改名建议"、"设计师改名"、
  "rename suggestions"、"提升 figma-prd 命中率"
---

# Figma ↔ PRD 同步（评论 + 页面映射 + 元素映射）

把 **Figma 设计稿** 与 **PRD 页面/模块/元素体系**（`prd/specs/product-requirement.md` §2.1 / §3.1b / §4.x）对齐，产出五份机读+人读的 Markdown，覆盖：

1. **所有评论的原始视图**（正文、作者、时间、是否已解决、挂在哪个节点）
2. **顶层 Frame ↔ PRD 页面 静态映射**（页面级粒度）
3. **评论 × 顶层 Frame × PRD 页面 三层对照**（按 P 页分组，含子节点路径）
4. **PRD 元素锚点 ↔ Figma 子节点 细粒度对照**（按钮 / 区块 / 功能级粒度；PRD §x.y.F0xx / B0xx 锚点带行号反向链 PRD）
5. **Figma 改名建议清单**（给设计师的可操作清单：哪个 missing PRD 元素 → 应在哪个 Frame 内改成什么图层名 → 改完自动命中）

本 skill **只读取** Figma REST API 与 PRD 文档，**不修改** Figma 设计稿、不修改 PRD、不写代码。

---

## 输入参数

| 参数 | 必选 | 说明 |
|------|------|------|
| `FIGMA_TOKEN` | 是 | Figma Personal Access Token，scope 需含 `file_comments:read` + `file_content:read` |
| `FIGMA_FILE_KEY` | 否 | Figma 文件 key；缺省值为项目当前主设计稿 `YUFdk0Ja8hwzyURZNBDDyD` |
| `MODE` | 否 | `all`（默认，跑五份）/ `comments`（只导评论）/ `map`（只重建 Frame↔PRD）/ `comment-map`（只重建评论三层对照）/ `elements`（只重建元素级细粒度对照）/ `rename`（只重建 Figma 改名建议清单） |

**Token 必须通过环境变量传入**，不允许写进脚本、文档、Git。缺少 `FIGMA_TOKEN` 时用 `AskQuestion` 询问，并指引用户在 Figma → Settings → Security 生成。

---

## 产物清单

| 路径 | 内容 | 由谁生成 |
|------|------|---------|
| `prd/figma-refs/comments.md` | 全量评论原始字段（含 client_meta、parent_id、reactions） | `scripts/figma-export-comments.py` |
| `prd/figma-refs/figma-prd-map.md` | Figma 顶层 Frame ↔ PRD 页面静态映射 + PRD 反向覆盖 + 未命中桶 | `scripts/figma-build-prd-map.py` |
| `prd/figma-refs/comments-prd-map.md` | 评论 **四层对照**：`PRD 页面 → Figma 顶层 Frame → 评论挂载路径 → 🎯 PRD 元素锚点`（§x.y.B0xx/F0xx）。锚点带置信度标记：🟢 ancestor / bbox <50px；🟡 bbox 50–150px / text fallback | `scripts/figma-build-comment-map.py` |
| `prd/figma-refs/figma-prd-elements.md` | **元素级**对照：PRD §x.y.F0xx / B0xx 锚点 ↔ Figma 子节点；含 ✅ 已对应 / ⚠️ PRD 有 Figma 无 / 🟡 Figma 有 PRD 无 三桶 | `scripts/figma-build-element-map.py` |
| `prd/figma-refs/figma-rename-suggestions.md` | **给设计师的改名建议清单**：每个 missing PRD 元素 → 推荐 Figma 图层名 + 备选名 + 应改的顶层 Frame；分类为 🛠 可改名 / 🟦 行为锚点 / 📭 设计稿待补 | `scripts/figma-build-rename-suggestions.py` |

五份文档**整份覆盖**，**不增量**；持久化的命名/归属结论合入关键词字典或单独存档。

---

## 脚本与单一事实源

| 文件 | 职责 |
|------|------|
| `scripts/figma-export-comments.py` | `GET /v1/files/:key/comments` + `GET /v1/files/:key/nodes?ids=...`；对无 `node_id` 的评论做坐标 hit-test |
| `scripts/figma-build-prd-map.py` | `GET /v1/files/:key?depth=2`；**承载 PRD 页面级关键词字典 `PRD_PAGES`**——唯一事实源 |
| `scripts/figma-build-comment-map.py` | `GET /v1/files/:key`（全树）+ comments；构建全树 + 业务命名锚点索引；对每条评论按 **3 策略**找 PRD 元素锚点：① 子节点祖先链匹配 ② **bbox 坐标邻居**（评论 marker 绝对坐标 vs 锚点节点 bbox 中心欧氏距离，≤150px 才采纳，≤50px 标 🟢 高置信）③ 评论文本 keyword 兜底（**只用 PRD 基础关键词，不含 override**）|
| `scripts/_prd_match.py` | **共享匹配原语**单一事实源：`PRD_ELEMENTS` / `ELEMENT_KEYWORD_OVERRIDES` 加载 + `is_business_named` 噪声过滤 + `match_element_by_name` (节点名) / `match_element_by_text` (评论文本)；被 `figma-build-element-map.py` 和 `figma-build-comment-map.py` 共同使用，避免重复维护 |
| `scripts/extract-prd-elements.py` | **PRD → 元素锚点抽取器**：解析 `prd/specs/product-requirement.md` §4.x【B. UI 结构与功能索引】区块表 + 功能索引表（P017–P022 简化模板取 `- **主要结构**：` bullet），生成 `scripts/_prd_elements.py` 字典文件 |
| `scripts/_prd_elements.py` | **自动生成、纳入 Git**：`PRD_ELEMENTS: dict[pid, {section, title, line, elements:[...]}]`；每个 element 含 anchor / name / keywords / kind (block/function) / line / modules |
| `scripts/_prd_elements_override.py` | **手工维护、纳入 Git**：`ELEMENT_KEYWORD_OVERRIDES: dict[anchor, [extra keywords]]`；用于桥接 PRD 元素名与 Figma 节点实际命名（如 `立即领取` ↔ PRD `任务奖励领取`、`瓷灵` ↔ PRD `Q 版跟随层`）。mapper 在匹配时把这里的关键词与 `_prd_elements.py` 自动抽的合并 |
| `scripts/figma-build-element-map.py` | `GET /v1/files/:key`（全树）；遍历每个**业务命名**节点（type ∈ FRAME/COMPONENT/INSTANCE/GROUP/TEXT/COMPONENT_SET，name 不匹配 Figma 默认正则 + design system path + 系统组件名 + placeholder + 参考线 + 时间样式 + 像素后缀等噪声），上溯到顶层 Frame → 拿到 PRD 页 → 在该页 `PRD_ELEMENTS[pid]` 关键词（含 override 同义词）里做最长匹配 |
| `scripts/figma-build-rename-suggestions.py` | **不调 Figma API**；纯本地解析 `figma-prd-elements.md` (missing 桶) + `figma-prd-map.md` (P 页→Frame) + `_prd_elements.py` + `_prd_elements_override.py`，按 P 页输出 `figma-rename-suggestions.md`。给设计师批量改名用——比一直加同义词更治本 |

> **三类事实源**：
> 1. **PRD 页面级关键词**（顶层 Frame ↔ 页 ID）→ `figma-build-prd-map.py:PRD_PAGES`
> 2. **PRD 元素级锚点**（页 ID + B/F 编号 ↔ 业务名）→ PRD §4.x **原文**，通过 `extract-prd-elements.py` 自动产出，**禁止手改 `_prd_elements.py`**
> 3. **Figma 节点命名** → Figma 设计稿，无 mirror。
> 
> PRD §2.1 / §4.x 变更 → 跑 `extract-prd-elements.py`；Figma 命名变更 → 重跑 Phase 2/3/5；关键词字典变更 → 只改 `PRD_PAGES`，其余通过 `importlib` 自动跟随。

---

## 执行流程

### Phase 0：前置检查

并行执行：

1. **环境检查**
   - `FIGMA_TOKEN` 是否在环境变量；缺失 → `AskQuestion` 询问并提供[生成指引](https://www.figma.com/settings)（仅勾选 `file_comments:read` + `file_content:read`）。
   - `curl` 是否可用；缺则脚本会自动回退到 `urllib`（macOS 上 urllib 可能 SSL 证书验证失败，优先 `curl`）。
2. **目录存在性**
   - `prd/figma-refs/` 不存在时由脚本自动创建。
3. **安全确认**
   - 若 `FIGMA_TOKEN` 出现在历史对话明文里 → 提示用户在 Figma Settings 撤销并重新生成，再继续。

### Phase 1：拉评论 → `comments.md`

```bash
FIGMA_TOKEN="$FIGMA_TOKEN" python3 scripts/figma-export-comments.py
# 可选: --file-key XXX --output prd/figma-refs/comments.md
```

输出统计：评论总数 / 已带 `node_id` 数 / 画布级评论数 / 命中失败数。

### Phase 2：建顶层 Frame ↔ PRD 映射 → `figma-prd-map.md`

```bash
FIGMA_TOKEN="$FIGMA_TOKEN" python3 scripts/figma-build-prd-map.py
```

输出统计：Page 数 / 顶层 Frame 数 / 命中 PRD Frame 数 / PRD 页面覆盖 X/19。

### Phase 3：建评论 × 顶层 Frame × PRD × **元素锚点** 四层对照 → `comments-prd-map.md`

```bash
FIGMA_TOKEN="$FIGMA_TOKEN" python3 scripts/figma-build-comment-map.py
```

输出统计：评论总数 / 挂节点数 / 已定位顶层 Frame / 已匹配 PRD / 🎯 **已定位元素锚点**（含 🟢 ancestor / 🟢 bbox <50px / 🟡 bbox 50-150px / 🟡 text 分桶）/ 仅 P 页 / 画布级 / 解析失败。

**锚点置信度解读**：
- 🟢 **ancestor / bbox <50px**：评论 marker 直接点在/紧邻 PRD 元素节点（≈100% 准）。
- 🟡 **bbox 50-150px**：评论挂在顶层 Frame 空白处，距离最近的锚点节点不远——是「附近相关」而非「精确指向」，需人工复核。
- 🟡 **text fallback**：评论文本里出现了 PRD 元素 keyword（注意：刻意 **不用 override 同义词**，避免桥接词污染评论匹配）。
- **仅 P 页**：评论挂在顶层 Frame 空白、附近 150px 内无业务命名节点、文本也未提及 PRD 元素——只能挂在 P 页层级。

### Phase 4：建 PRD 元素锚点字典 → `scripts/_prd_elements.py`

**不依赖 Figma**，仅依赖 PRD 文档；PRD §2.1 / §3.1b / §4.x 任何调整后**必须重跑**：

```bash
python3 scripts/extract-prd-elements.py
```

输出统计：抽到的 P 页数 / 各 P 页 block 数 / function 数 / 全量元素数。预期 19 个 P 页、160+ 元素。

**异常提示**：若某 P 页元素数 = 0，说明 PRD §4.x 该页既没【B. UI 结构与功能索引】也没 `- **主要结构**：` bullet，需 PD 补 PRD（不要在脚本里硬塞）。

### Phase 5：建 PRD 元素 × Figma 子节点 细粒度对照 → `figma-prd-elements.md`

```bash
FIGMA_TOKEN="$FIGMA_TOKEN" python3 scripts/figma-build-element-map.py
```

输出统计：全树节点数 / 顶层 Frame 数 / 命中元素数 / 业务命名孤儿数 / 各 P 页 命中/PRD元素总数。

### Phase 6：建 Figma 改名建议清单 → `figma-rename-suggestions.md`

**不调 Figma API**，依赖 Phase 2 + Phase 5 产物：

```bash
python3 scripts/figma-build-rename-suggestions.py
```

输出按 P 页分组的改名指南，分三类标签：

- 🛠 **可改名**（设计师可直接动手）：给出推荐 Figma 图层名 + 1~3 个备选名 + 应改在哪个顶层 Frame 内。
- 🟦 **行为锚点**（无视觉节点，跳过）：纯逻辑/事件类元素（如「点击空白收起浮层」「数据校验失败 Toast」），无图层可改。
- 📭 **设计稿待补**（无顶层 Frame）：该 P 页在 Figma 整页缺画，先和设计师确认是否需要补画。

**改名比加同义词更治本**：设计师按清单改完后重跑 Phase 5，命中数应明显提升，无需研发维护 `_prd_elements_override.py`。

### Phase 7：汇报

汇总五份产物的关键指标，按下文「汇报格式」回写给用户；不复述脚本输出全文。

---

## MODE 行为

| MODE | Phase 执行 | 适用场景 |
|------|-----------|---------|
| `all` (默认) | 1 → 2 → 3 → 4 → 5 → 6 | 首次同步 / PRD 字典刚改 / 周期性刷新 |
| `comments` | 仅 1 | 评论快速回查，无需重建映射 |
| `map` | 仅 2 | PRD 字典或 Figma 命名变更后单独刷新页面级静态映射 |
| `comment-map` | 仅 3 | 评论字典都没动，只重建评论三层视图（极少用） |
| `elements` | 4 → 5 → 6 | **元素级**对照专项：PRD §4.x 改了 / 元素 keywords 改了 / 想看 PRD 哪个按钮对应 Figma 哪个节点 |
| `rename` | 仅 6 | Phase 2/5 产物已经在，只想刷新「给设计师的改名建议清单」 |

> Phase 3 / Phase 5 都依赖 Phase 2 的 `PRD_PAGES`（同进程 `importlib`），与 Phase 2 是否落盘无关，可独立运行。
> Phase 5 额外依赖 Phase 4 产物 `scripts/_prd_elements.py`，跑 Phase 5 前需先确保它是最新的（PRD 没变可复用历史产物）。
> Phase 6 只依赖 Phase 2 / Phase 5 产物文件本身（不调 Figma API），可在不重新同步设计稿的情况下重新生成。

---

## PRD 关键词字典维护

字典位置：`scripts/figma-build-prd-map.py` 顶部 `PRD_PAGES`，结构：

```python
PRD_PAGES: list[tuple[str, str, list[str]]] = [
    ("P003", "地图主页", ["地图主页", "新手引导", "选中POI", "地图"]),
    ...
]
```

| 何时改字典 | 怎么改 |
|-----------|--------|
| PRD §2.1 新增 / 删除 / 重命名页面 | 同步增删 entry 并补关键词 |
| Figma 新增 Frame 命名风格（如 `XXX-loading`） | 在对应 P 的关键词列表末尾追加 |
| 关键词冲突（多 P 命中） | 当前按「命中关键词总长度」打分；让更具业务专属的词在字典前面，或拆细 |
| 未命中 Frame 实际属于某 PRD 页 | 加该 Frame 名作为关键词，重跑确认进入正确 P |

修改后**重跑 Phase 2 + Phase 3 + Phase 5** 即可（Phase 1 / Phase 4 不依赖字典）。

---

## PRD 元素字典维护（元素级）

字典文件：`scripts/_prd_elements.py` —— **自动生成、纳入 Git、禁止手改**。

结构：

```python
PRD_ELEMENTS = {
    "P003": {
        "section": "4.3",
        "title": "地图主页",
        "line": 1658,
        "elements": [
            {
                "anchor": "§4.3.B034",
                "name": "任务胶囊",
                "keywords": ["任务胶囊"],
                "kind": "block",   # block | function
                "line": 1675,
                "modules": [],     # 仅 function 表会有
            },
            ...
        ],
    },
}
```

| 何时改 | 怎么改 |
|--------|-------|
| PRD §4.x B/F 表新增/删除/改名 | 改 PRD 原文，重跑 `python3 scripts/extract-prd-elements.py` |
| PRD §4.x 表格结构变了（如某页改成简化模板） | 抽取器已支持【B. UI 结构】表 + `- **主要结构**：` 两种；若 PD 引入新结构，需修 `extract-prd-elements.py` |
| 节点名与 PRD 关键词差异大（同义词） | 编辑 `scripts/_prd_elements_override.py`，在对应 PRD anchor 下追加关键词；重跑 Phase 5。**优先改 PRD 让其用统一术语**才是治本，override 只是工程兜底 |
| 某 P 页 0 命中 | 看 `figma-prd-elements.md` 的「🟡 Figma 业务命名但未命中 PRD」桶，定位是 Figma 命名 vs PRD 命名不一致，按"PRD 是主"原则改 Figma 命名 |

**为什么元素字典是自动生成而非手写**：
- PRD §4.x 已有结构化表格（B0XX / F0XX 编号 + 业务名 + 行号），手写会双份维护
- 自动抽取保证 anchor `§4.3.F031 (line 1688)` 始终指向真实 PRD 行
- PRD 改动后 1 命令重抽，无需 review 字典 diff

---

## 同义词 override 维护（element-level 桥接）

文件：`scripts/_prd_elements_override.py` —— **手工维护、纳入 Git**。

设计稿命名与 PRD 业务术语经常不一致：

| PRD §4.x 元素名 | Figma 节点常见命名 |
|----------------|-------------------|
| `任务奖励领取` (F114) | `立即领取`、`可领取` |
| `Q 版跟随层` (B033) | `瓷灵` |
| `纪念印章` (B-2) | `印章` |
| `任务胶囊` (B034) | `胶囊` |
| `底部 TabBar` (B037) | `tab`、`底部 tab` |

**写 override 的工作流**：

1. 跑完 Phase 5，打开 `prd/figma-refs/figma-prd-elements.md`
2. 对每个低命中 P 页：
    1. 看「⚠️ PRD 有但 Figma 没找到」列出的 anchor
    2. 看「🟡 Figma 业务命名但未命中 PRD」桶里高频节点名
    3. 在脑里做一对一映射；写到 override 文件对应 anchor 下
3. 重跑 Phase 5，命中率应明显上升

**override 红线**：

| ❌ 不要 | ✅ 应该 |
|--------|--------|
| 写跨页通用词（如 `地图`、`列表`）| 用页内独有词（如 `底层微信地图`、`景点卡列表`）|
| 写 < 2 字符的词 | mapper 会过滤掉 |
| 给同一 Figma 节点关键词放到多个 P 页同 anchor 类型 | 每个关键词应只在节点会经过的那个 P 页对应 anchor 下 |
| 改 `_prd_elements.py`（自动生成）| 改 `_prd_elements_override.py` |
| 改 PRD 让一个元素 keyword 太冗长 | 既改 PRD 又补 override 双保险，长期看 PRD 与 Figma 统一术语是上策 |

**override 不是治本**：长期目标应当是设计师统一在 Figma 命名时用 PRD 术语（或反之），减少桥接负担。override 是工程兜底，反映了"PRD 语义 vs Figma 设计师习惯"的差异。

---

## 路径表示约定（comments-prd-map.md）

```text
路径：`顶层FrameID` **顶层Frame名** > `子节点ID` 子节点名 (TYPE) > … > `叶子ID` 叶子名 (TYPE)
```

- 评论挂在顶层 Frame 自身时显示 `（评论挂在顶层 Frame 本身）`
- 回复评论无 `client_meta` 时继承父评论位置，标 `解析：inherited_from_<id>`
- `node_id` 不在文件树（已删除 / instance 内部） → 落入「无顶层 Frame 定位」桶
- 画布级评论（仅 x/y）→ 同样落入「无定位」桶，标注画布坐标

---

## 约束

| # | 约束 |
|---|------|
| 1 | Token 仅环境变量传入；**禁止**写入脚本、配置、文档、Git，禁止在对话里二次粘贴明文 |
| 2 | 五份产物只写在 `prd/figma-refs/`，不动 PRD / Figma / 代码 |
| 3 | PRD 页面级关键词字典是单一事实源（`figma-build-prd-map.py:PRD_PAGES`）；Phase 3 / Phase 5 通过 `importlib` 复用，不允许重复维护 |
| 4 | PRD 元素级字典完全自动生成（`extract-prd-elements.py` → `_prd_elements.py`），**禁手改**该字典文件 |
| 5 | 整份覆盖，不做增量 patch；持久化结论以「字典 + 重跑」承载 |
| 6 | 只匹配 Figma 顶层 Frame（CANVAS 直接子节点）做页面归属；评论 / 元素的子节点向上回溯到首个顶层 Frame 即停 |
| 7 | 未命中 PRD 的 Frame / 节点单独成桶（`## 未命中 Frame` / `🟡 业务命名但未命中 PRD`），不强行归属、不臆造 |
| 8 | 无定位评论保留全部元数据，绝不丢弃 |
| 9 | 不修改 Figma 评论（不 POST 回复、不 resolve、不删除）；接口仅 GET |
| 10 | 元素级映射只看 type ∈ {FRAME, COMPONENT, INSTANCE, GROUP, TEXT, COMPONENT_SET}，剔除 VECTOR/RECTANGLE 等装饰元素；命名匹配最低 2 字符，避免噪音 |
| 11 | 若 Figma Desktop MCP 可用，可在汇报中提示「评论中 nodeId 可直接在 Figma 里 Cmd 点开链接定位」，但本 skill 不强依赖 MCP |

---

## 不做的事

- 不调 Figma `POST /comments` / `DELETE /comments`（只读）
- 不写 OAuth 流程（用户自备 PAT，scope 文档化）
- 不解析评论里 @mention 的人员 / 不去 Figma Users API 反查
- 不做评论情感分析 / 不做评论自动归类（除 PRD 页面外）
- 不在脚本中硬编码 Token、文件 key（key 提供默认值但可被覆盖）
- 不写 Pen 文件对照逻辑（如需对 Pen 见 `ai-docs/figma-vs-pen-diff.md`，单独维护）
- 不修改 `prd/specs/product-requirement.md`（仅作为关键词与元素锚点来源）
- 不手改 `scripts/_prd_elements.py`（自动生成，改 PRD 重抽）
- 不做 Figma INSTANCE 内部节点深挖（component 内部不在文件树，REST API 拿不到）
- 不解析 SVG / Canvas 像素信息（视觉一致性是另一类 skill 的事，不在 figma-prd-sync 范围）

---

## 故障排查

| 现象 | 原因 | 处理 |
|------|------|------|
| `Figma API error: {"status":403,"err":"Invalid token"}` | Token 失效 / 撤销 / scope 缺失 | 在 Settings → Security 重新生成，并勾全所需 scope |
| `Figma API error: {"status":404, ...}` | file key 错或账号无权访问 | 让用户确认 Figma 链接里的 file key；用其账号能正常打开文件 |
| `SSL: CERTIFICATE_VERIFY_FAILED` | macOS Python 证书未安装 | 脚本已优先用 `curl`，仍失败时让用户 `Install Certificates.command` |
| Phase 3 「无顶层 Frame 定位」数量异常 | 评论挂在 component instance 内部 / 节点已删 | 正常；评论原始视图在 `comments.md` 仍可查 |
| Phase 2 命中率低（<70%） | Figma 命名与 PRD 关键词字典脱节 | 翻 `## 未命中 Frame` 桶，按真实命名补关键词 |
| Phase 1 巨大评论数（>1000）超时 | 大文件 + 多评论 | 加 `--file-key` 缩小到子文件；或直接重跑（脚本 timeout=300s） |
| Phase 4 某 P 页 elements = 0 | PRD §4.x 该页缺【B. UI 结构】也缺 `- **主要结构**：` bullet | 让 PD 在 PRD 补结构化描述，不要在脚本里硬塞元素 |
| Phase 5 全局命中率 <30% | 大量 Figma 节点用 `Frame N` / `Vector N` 默认名 | 让设计师在 Figma 给关键 button/text/group 改业务名；命中率会指数级提升 |
| Phase 5 某 P 页 0 命中但 Phase 2 命中了 | 该 P 页顶层 Frame 命中了，但 Frame 内部子节点全是默认名 | 优先优化 Figma 命名；其次看「🟡 Figma 业务命名但未命中 PRD」桶有无被忽略 |
| Phase 5 同名元素被绑到多个 Figma 节点 | 同名节点出现在多个 status frame 里（如 `任务胶囊` 出现在 `-default` / `-sensing` Frame） | 当前规则：每个元素 anchor 在每个顶层 Frame 内只绑一次，但不同顶层 Frame 各算一次。属正常多状态映射 |

---

## 汇报格式

执行完成后简洁告知：

```
✅ Figma ↔ PRD 同步完成（MODE={mode}）
   评论: {C} 条（已解决 {R}/未解决 {U}）→ prd/figma-refs/comments.md
   顶层 Frame: {F} 个，PRD 命中 {M}/{T}，覆盖 P 页 {P}/19 → prd/figma-refs/figma-prd-map.md
   三层对照: 已定位 Frame {Y}/{C}、已匹配 PRD {Z}/{C} → prd/figma-refs/comments-prd-map.md
   元素对照: PRD 元素 {EP} 个，Figma 命中 {EM} ({EPCT}%)，孤儿 {EO} 个 → prd/figma-refs/figma-prd-elements.md
   改名建议: missing {EX} 个 = 可改名 {ER} + 行为锚点 {EB} + 待补 Frame {EN} → prd/figma-refs/figma-rename-suggestions.md

提示:
- 页面级字典: scripts/figma-build-prd-map.py 顶部 PRD_PAGES（手动维护）
- 元素级字典: scripts/_prd_elements.py（PRD §4.x 抽取，禁手改；PRD 改后重跑 extract-prd-elements.py）
- 重跑元素对照: FIGMA_TOKEN=... python3 scripts/figma-build-element-map.py
- 重跑改名建议: python3 scripts/figma-build-rename-suggestions.py  # 不调 API
- Token 建议跑完即撤销并重新生成（曾出现在对话/历史里则强烈建议）
- 💡 命中率提升优先级: ① 让设计师按 figma-rename-suggestions.md 改名（最治本）② 补 _prd_elements_override.py 同义词（边际） ③ 调 PRD_PAGES（只在页面整体错位时）
```

只在以下情况追加补充段：

- 某个 PRD 页 0 命中（设计稿没画 / 字典未覆盖） → 标 `⚠️ P0XX 0 命中，建议核对`
- 未匹配 PRD 的顶层 Frame 评论数 > 5 → 标 `🟡 N 条评论挂在未归属 Frame`
- Phase 1 出现画布级评论 → 标 `ℹ️ {K} 条画布级评论，已用坐标 hit-test 兜底`
- Phase 5 全局元素命中率 <30% → 标 `⚠️ 元素命中率 X%，建议设计师统一节点业务命名（参考 figma-prd-elements.md 的「🟡 业务命名但未命中」桶）`
- Phase 5 高命中页 PRD 元素缺失数 > 50% → 标 `⚠️ P0XX PRD 元素 {N}/{T} 在 Figma 找不到，疑设计稿未画/未命名`
