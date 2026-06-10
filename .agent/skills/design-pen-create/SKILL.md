---
name: design-pen-create
description: |
  从 prd-v3 的 pages/ + designs/extracted/ 出发（可选叠加 designs/raw/ 截图），
  生成或刷新单一 .pen 设计稿：每页面/状态一个 frame，按统一命名规范与 4 层图层
  结构组织，跨页面通用组件抽取为 reusable component，每个 frame 顶部嵌入页面用
  途说明。本 skill 只做编排与规范产出；实际 .pen 操作委派 `UI Designer` 子代理
  通过 Pencil MCP 完成。
  触发词："生成设计稿"、"创建 design.pen"、"design-pen-create"、"PRD 转设计稿"、
  "页面转 frame"、"按页面建 frame"、"还原设计截图"、"build pen"、"render pen"、
  "design from prd"
---

# Design Pen Create

> **交互纪律**：本技能受 [`../shared/interaction-protocol.md`](../shared/interaction-protocol.md) 约束。下文所有"默认 X / 缺省 / 自动选择"在用户未显式传值时**不得**静默使用，必须用 `AskQuestion` 询问并暂停执行。

将「PRD v3 页面 + 设计截图」结构化转换为 `prd-v3/designs/design.pen`，作为开发与 UI 评审的单一视觉权威源。

## 协议版本

- **protocol**: `design-pen-v1`
- **skill_root**: `.agent/skills/design-pen-create/`
- **prd_root**: `prd-v3/`
- **pen_path**: `prd-v3/designs/design.pen`（缺省路径，可由参数覆盖）
- **build_root**: `ai-docs/{ITER_NAME}/design-pen-create/round-{yyyyMMddHHmm}/`

## 与其它技能的分工

| 关注点 | /prd-format-v3 | /design-pen-create |
|--------|----------------|---------------------|
| `prd-v3/pages/*.md` 文档 | ✅ 写 | ❌ 只读 |
| `designs/extracted/*.md` frame 元数据 | ✅ 写 | ❌ 只读，作为权威清单 |
| `designs/raw/**` 设计原稿 | ❌ 不修改 | ❌ 不修改，仅作截图参考 |
| `designs/design.pen` 视觉文件 | ❌ 不写 | ✅ 唯一写入者 |
| 通用组件库 `Common/*` | ❌ | ✅ 在 .pen 内抽取与维护 |
| 设计规范文档 | ❌ | ✅ 输出本轮规范快照 |

## 输入

| 参数 | 必选 | 说明 |
|------|------|------|
| `ITER_NAME` | 否 | 迭代目录名；缺省读 `ai-docs/.active-iteration` |
| `PEN_PATH` | 否 | 目标 .pen 文件路径；默认 `prd-v3/designs/design.pen` |
| `MODE` | 否 | `auto` \| `full` \| `incremental`；默认 `auto` |
| `SCOPE` | 否 | 限定页面集合，如 `P001,P003,P005`；默认全部 |
| `RAW_DIR` | 否 | 设计截图目录；默认 `prd-v3/designs/raw/`（含 `.png/.jpg/.webp`） |
| `STYLE_PROFILE` | 否 | 视觉风格配置名（见 `spec/style-profiles.md`，可选） |

### Mode 行为

| MODE | 行为 |
|------|------|
| `full` | 删除 .pen 内非 `Common/` 命名的全部 frame，重建所有页面 frame |
| `incremental` | 仅创建/覆写 `extracted/*` 中本迭代变更过的 frame，保留其他 |
| `auto` | `meta.md` 含 `BASE_REF` 且 `git diff` 非空 → `incremental`；否则 `full` |

## 阶段

| # | 文件 | 作用 | 执行者 |
|---|------|------|--------|
| 1 | `phase-collect.md` | 盘点 pages + extracted frames + raw 截图，产出 `frame-manifest.json` | 编排者（脚本/Read） |
| 2 | `phase-analyze.md` | **逐 frame 做语义结构分析**：拆 part → 标 stateful → 写 state 含义 → 产出 `analysis/{frame_id}.md` | `UI Designer` subagent（fast；可看 raw 截图） |
| 3 | `phase-design-spec.md` | 基于 analysis 合成 `design-spec.md` + 通用组件抽取计划 `component-plan.json` | 编排者（合成） |
| 4 | `phase-pen-build.md` | 调用 `UI Designer` 子代理，**以 analysis 中的 part 为图层骨架、state 为 variant**，通过 Pencil MCP `batch_design` 创建/更新 frame | `UI Designer` subagent + Pencil MCP |
| 5 | `phase-verify.md` | 子代理 `export_nodes` + `snapshot_layout` 与 `raw/{frame_id}.png` 比对，输出 `verify-report.md` | `UI Designer` subagent |
| 6 (可选) | `phase-restore.md` | **截图驱动单 frame 视觉精修**（v2 重建路径），用于 verify 后 fail 帧或用户指名"和设计稿对不上"的 frame | `UI Designer` subagent |

> 每阶段独立可跑，支持 `--only phase-*` 调试。失败可重入；建议每阶段后人工抽查。
> **核心信条**：先把 frame 拆成有名字的 part、把数据驱动的 part 标 stateful 并写出数据源与呈现分支（phase-analyze），再开 Pencil MCP 落地（phase-pen-build）。

## stateful 的定义（贯穿全 skill）

> **stateful = 该 part 的展示内容或样式不是静态写死的，需要通过后端数据 / 客户端计算 / 用户交互的运行时结果获取。**

每个 stateful part 必须配两件信息：

1. `data_source_kind` ∈ `backend` / `client` / `interaction` / `mixed`
2. `data_source` 自由文本（含 kind 前缀），描述具体来源（接口名 / 计算依据 / 用户操作）

落到 .pen 时：

- 每个 stateful part 节点下挂一个隐藏 `Meta/DataSource` 文本，content = data_source 原文
- 多分支（`branches.length ≥ 2`）必须画出每个分支：跨 frame 复用走 Common variants，仅本 frame 走右侧并排副本

> 详细判定标准与例子见 `spec/frame-description-template.md`。

## 运行时产物目录

```
ai-docs/{ITER_NAME}/design-pen-create/round-{yyyyMMddHHmm}/
├── run.log
├── frame-manifest.json    # phase-collect 产物：frame_id → {page_id, state, raw, source_elements, status}
├── analysis/              # phase-analyze 产物（每 frame 一个，本技能"page detail"）
│   ├── P001-default.md
│   ├── P003-default.md
│   └── ...
├── analysis-index.json    # phase-analyze 汇总：part 出现频次、stateful part 全集（供 design-spec 抽取通用组件用）
├── design-spec.md         # phase-design-spec 产物：本轮规范快照
├── component-plan.json    # phase-design-spec 产物：通用组件抽取计划（new / reused / promoted）
├── build-plan.md          # phase-pen-build 产物
├── batch-ops.log          # phase-pen-build 产物
└── verify-report.md       # phase-verify 产物
```

## 执行步骤总览

### Step 0：迭代上下文解析

1. 若用户传 `ITER_NAME` → 用之；否则读 `ai-docs/.active-iteration`。
2. 文件不存在 → 提示：先跑 `/start-iteration`，**不自动创建**。
3. 创建本轮目录 `ai-docs/{ITER_NAME}/design-pen-create/round-{yyyyMMddHHmm}/`。

### Step 1：phase-collect

读取以下输入并产出 `frame-manifest.json`：

- `prd-v3/pages/*.md`：取每个页面的 `page_id` / `name` / `## 页面交互` / `## 页面状态及对应 frame`
- `prd-v3/designs/extracted/*.md`：取 `frame_id` / `name` / `description` / `state` / `pending_raw` / `elements`
- `prd-v3/designs/raw/{frame_id}.{png,jpg,webp}`：若存在则记录路径

> 不再保存 entry_from / exit_to / modules 等流转元信息——这些与生成 pen 无关。

详见 `phase-collect.md`。

### Step 2：phase-analyze（核心结构化产出）

对 `frame-manifest.frames` 中每个 frame，由 `UI Designer` 子代理（fast，可读 raw 图片）逐帧产出 `analysis/{frame_id}.md`，结构如下：

```markdown
---
frame_id: P003-default
parts:
  - name: Region/Background
  - name: Region/Header
  - name: Component/TaskCapsule
    stateful: true
  - name: Component/CharacterBubble
    stateful: true
  - name: Region/POIMarkerLayer
stateful_parts:
  - name: Component/TaskCapsule
    states: [collapsed, expanded, highlighted]
  - name: Component/CharacterBubble
    states: [hidden, talking]
---

## 摘要
（一句话：这个 frame 在干什么）

## Parts（结构组成）
### Region/Background
- 用途：底层微信地图 + 中间手绘贴图 + 顶层点位/碎片标记的视觉底座
- 是否有状态：否

### Component/TaskCapsule
- 用途：常驻顶部的胶囊任务条 + 章节 chip 横向滚动
- 是否有状态：是 → 见 §状态定义

...

## 状态定义（仅 stateful 的 part）
### Component/TaskCapsule · collapsed
- 视觉：仅显示当前章节名 + 进度
- 进入条件：默认初始态
- 退出：用户点击 → expanded；GPS 触发感应 → highlighted

### Component/TaskCapsule · expanded
- 视觉：向下展开章节 chip 横向滚动条
- 进入条件：用户点击胶囊
- 退出：再次点击 / 5s 无操作 → collapsed

...
```

> 「Parts」是 frame 内有明确语义的组成部分，每个 part 在 .pen 里都对应一个有名字的图层节点。  
> 「Stateful Parts」是其中需要在 .pen 内表达多个状态变体的 part；它们的状态会通过 component variants 或并排子 frame 实现。

详见 `phase-analyze.md` 与 `spec/frame-description-template.md`。

### Step 3：phase-design-spec

合成本轮 `design-spec.md`：

- 引用 `spec/naming-convention.md`（命名规范，不变契约）
- 引用 `spec/layer-structure.md`（4 层图层划分）
- 消费 `analysis-index.json`：
  - 跨 ≥ 2 frame 出现且语义一致的 part → 标记为 `Common/{Name}` 待抽取
  - stateful part 跨 frame 复用 → 必须抽取，且把 states 集合记录到 component-plan.json 的 `variants` 字段
  - 已存在于 .pen 内 `Common/` 命名空间的 → 标记为复用
- 把每个 frame 的 analysis prose 嵌进 design-spec.md（作为 phase-pen-build 子代理的可读总览）

详见 `phase-design-spec.md`。

### Step 4：phase-pen-build（核心执行）

调用 `UI Designer` 子代理，prompt 严格使用 `phase-pen-build.md` 模板，注入：

- 当前轮目录路径
- `frame-manifest.json` / `design-spec.md` / `component-plan.json` / `analysis/{frame_id}.md` 的绝对路径
- `PEN_PATH` 与 `MODE`
- 强制约束：
  - **禁止**用 Read/Grep 读 .pen 文件（加密）；必须走 Pencil MCP `batch_get`
  - 每次 `batch_design` ≤ 25 ops
  - 优先建 `Common/` 组件 → 再用 `type:"ref"` 实例化到各 frame
  - frame 顶部第一个子节点必须是隐藏的 `description` text 节点（按 frame-description-template 填）
  - 节点 `name` 字段使用 `{LayerType}/{ComponentName}` 形式
  - **每个 part 一个图层节点，与 analysis 中的 parts 名称严格一致**
  - **stateful part 必须在 .pen 内显式表达每个 state**（component variants 优先；不支持时在主 frame 右侧并排画状态副本 frame）

子代理在执行过程中：

1. `get_editor_state` → `open_document(PEN_PATH | "new")`
2. `get_guidelines` 拉一次 Pencil 默认指南
3. 第一次执行时调 `set_variables` 写入色板/字体 token（基于 `STYLE_PROFILE`）
4. 按 frame 遍历：先读 `analysis/{frame_id}.md` → 按 parts 顺序逐部分构建 → stateful part 建 variants
5. 每完成一 frame 调 `get_screenshot` 自检
6. batch 失败读响应 issues → 下一批修复

详见 `phase-pen-build.md`。

### Step 5：phase-verify

委派 `UI Designer` 子代理：

- 对每个 `frame_id` 调 `get_screenshot` 取当前 .pen 渲染图
- 若 `designs/raw/{frame_id}.{png,jpg,webp}` 存在 → 文字描述比对（结构 / 主色 / 关键文案）
- 输出 `verify-report.md`：每行一条 `frame_id | status(pass|warn|fail) | gap`
- 仅 `fail` 进入下一轮重建；`warn` 列入下个迭代待办，**本轮不强行修**

详见 `phase-verify.md`。

## 不做的事

- ❌ 不修改 `prd-v3/pages/**` 与 `prd-v3/designs/extracted/**`（这些归 `/prd-format-v3`）
- ❌ 不修改 `prd-v3/designs/raw/**`（设计师权威源）
- ❌ 不在 .pen 内放置实现细节（API / 数据库 / 字段长度等），仅放视觉与交互
- ❌ 不做语义校验（让 `/prd-opt-v3` 干）
- ❌ 不在 .pen 内嵌入需要执行的脚本

## 约束（必读）

| # | 约束 | 说明 |
|---|------|------|
| 1 | .pen 文件加密 | 所有读写必须经 Pencil MCP；禁止 Read/Grep .pen |
| 2 | 单次 batch ≤ 25 ops | 超过则拆批；编排者在 prompt 中重申 |
| 3 | 一 frame 一页面态 | `frame_id = {page_id}-{state}`，与 `extracted/` 1:1 |
| 4 | 通用组件命名空间 | `Common/{PascalCaseName}`，`reusable: true`，跨 frame 共享 |
| 5 | 节点命名规则 | 见 `spec/naming-convention.md`；不允许 `Frame 1` 这类默认名 |
| 6 | 页面说明必填 | 每个 frame 顶部第一个子节点必须是 description 文本（按模板） |
| 7 | 数据源标注必填 | 每个 stateful part 节点下必须挂 `Meta/DataSource` 隐藏文本；多分支 stateful 还要画 variants/副本 |
| 8 | 视觉 token 走 variables | 颜色 / 字号 / 圆角 / 间距用 `set_variables` 注册，禁止节点级硬编码 |
| 9 | 失败回滚 | `batch_design` 失败由 Pencil 自动回滚整批；编排者不重做整轮 |
| 10 | **layout 健康度强制门** | phase-pen-build C6.1 与 phase-verify 核对 5 都必须调 `snapshot_layout({problemsOnly:true})`，返回非空（含 overlap/overflow/clipped）→ 该 frame 评 fail；不允许靠 screenshot 兜底（重叠 ref 在截图里看不出） |
| 11 | **Region 容器义务** | 任何含 ≥ 2 个并列子部件的父容器必须显式 `layout: "horizontal"\|"vertical"` + `gap` + `padding`；禁止把多个 ref 节点平铺在父 frame 内裸坐标定位 |
| 12 | **ref 不能 override width** | `Common/*` 上必须按场景预设 `size: full \| half \| auto` variants；实例化时通过 prop 选 size，禁止在 frame 内 hack 坐标硬塞 |
| 13 | **写盘心跳 + git commit 锁定** | phase-pen-build 子代理结束前必须用 `set_variables` 心跳 + Shell `wc -c` 验证最终大小 ≥ 起始 + 30KB；编排者收尾时必须 `git add {PEN_PATH} && git commit` 立即锁定二进制基线（防 MCP 服务端崩溃丢盘） |
| 14 | **AI 生成图复用** | `phase-pen-build` 通过 `image G(...)` 操作生成的资产 Pencil 会自动落到 `prd-v3/designs/raw/images/`；同一资产**禁止重复生成**（增加 token 成本 + 拖慢心跳），先 Glob 该目录是否已有同语义文件 → 复用 `image_url` |
| 15 | **顶层 frame 必须非白 fill** | 每个新建顶层 Frame（Frame/{frame_id}）的 `fill` 必须是非 `#FFFFFF` 颜色（深色页用 `$color/bg/page`/`$color/bg/card`，浅色页用 `$color/bg/light`）。**否则 `export_nodes` 渲染时 frame.fill 是底层会盖住所有 children**，导致全白图被误判为"什么都没渲染" |
| 16 | **旧 frame 腐化必须 v2 重建** | 当某 frame 历史上经历过 `batch_design` 失败（即使 1 次），后续往该 frame 内 `I()` 新增 children 会写盘成功但**不渲染**（包括 `get_screenshot`/`export_nodes`/`open_document` reload 后）。**禁止**在腐化 frame 上反复修补，必须走 phase-restore 的 v2 重建路径：在画布空白区建新 frame → 一次性下发完整结构 → D 旧 + 改名 v2 替换 |
| 17 | **视觉验证一律用 `export_nodes`** | `get_screenshot` 在某些会话状态下会返回旧渲染（缓存），且无法通过 reload 刷新。最终视觉验证（phase-verify 核对 4、phase-restore Step 3.2）必须用 `export_nodes(...)` 写文件后 Read 工具读图。`get_screenshot` 仅用于结构粗略目检 |

## 执行示例

### 主流程（首次生成 / 全量重建）

```
用户：生成设计稿
↓
本 skill：解析迭代 → phase-collect
↓
phase-analyze（UI Designer 子代理逐 frame 拆 part / 写 state）→ analysis/*.md
↓
phase-design-spec（合成 spec + 通用组件计划）
↓
向用户展示 design-spec.md + component-plan.json，请求确认
↓
用户确认 → phase-pen-build（UI Designer + Pencil MCP）
↓
phase-verify → 输出 verify-report.md
↓
若全 pass / 仅 warn → 完成
若有 fail（视觉对照差距大）→ 询问用户是否 phase-restore
```

### 还原分支（已有 .pen 但视觉与设计稿差距大）

```
用户：P00X-state 页面还是乱的 / 截图对不上
↓
phase-restore Step 1（仅当截图未对应 frame_id 时）
  子代理 explore 读 screenshot/，输出 screenshot-mapping.json
  用户审阅 + 复制改名到 designs/raw/{frame_id}.png
↓
phase-restore Step 2：单 frame 视觉对比，输出 restore-{frame_id}.md
↓
phase-restore Step 3：v2 重建（推荐）—— 在空白处建新 frame，一次性 batch_design 下发
↓
phase-restore Step 4：D 旧 + 改名 v2，snapshot_layout zero issues，git commit
↓
phase-verify 收敛验证
```

## 与 UI Designer 子代理的协作约定

- 编排者**不预读** .pen 文件内容（也读不了），只把规范和清单文件路径告诉子代理。
- 子代理**自己**用 `get_editor_state` + `batch_get` 探查现状，避免编排者注入偏见。
- 子代理输出 `build-plan.md` + `batch-ops.log` 到本轮目录后再退出。
- 编排者收到子代理结束信号 → 推进 `phase-verify`。
