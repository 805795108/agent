# Phase 3: Design Spec

合成本轮设计规范快照 `design-spec.md` + 通用组件抽取计划 `component-plan.json`。

> 数据源已经从"原始 manifest 频次"升级为"phase-analyze 产出的 part 频次"——更稳定、更带语义。

## 目标

- 把 `spec/` 下不变契约 + 本轮分析结果合成一份"子代理直接照做即可"的指令文档
- 算出哪些 part 升格为 `Common/` 通用组件
- 对每个 stateful part，确认 .pen 内通过 variants / 并排子 frame 哪种方式表达多状态

## 输入

| 路径 | 用途 |
|------|------|
| `{ROUND_DIR}/frame-manifest.json` | frame 清单（fall-back 元信息） |
| `{ROUND_DIR}/analysis/{frame_id}.md` | 每帧的 part / state 分析（**核心**） |
| `{ROUND_DIR}/analysis-index.json` | 跨 frame 聚合的 part 频次 + 状态全集 |
| `spec/naming-convention.md` | 命名规范（不变） |
| `spec/layer-structure.md` | 4 层图层结构（不变） |
| `spec/common-components.md` | 通用组件抽取规则（不变） |
| `spec/frame-description-template.md` | 页面说明模板（不变） |

## 步骤

### 1. 通用组件检测

读 `analysis-index.json.by_part`，对每个 part 应用 `spec/common-components.md` 的四档规则：

| 决策 | 触发条件 | 动作 |
|------|---------|------|
| `new` | `appears_in.length >= 2` 且 part 名已是 `Common/*` 或语义为通用容器 | 必须抽取，写入 component-plan |
| `reused` | .pen 内已存在同名 `Common/*`（由 phase-pen-build 子代理首次执行时探测） | 标记复用 |
| `promoted` | `appears_in.length == 1` 但属于跨场景通用容器（Header / Bubble / RedDot 等） | 强制用户确认 |
| `keep_local` | 跨 frame 出现但形态差异大；或仅本页使用 | 不抽取 |

> 这一步**只看 part 名**与 `appears_in` 数组，不再看裸 elements 字段，结果更稳。

### 2. 呈现分支表达决策

对 `analysis-index.json.by_part` 中 `stateful: true` 的每个 part，决定 .pen 内表达分支的方式：

| 分支数 | 复用范围 | 推荐表达 | component-plan 字段 |
|--------|---------|----------|---------------------|
| 2-3 | 跨多 frame | `Common/{Name}` + variants（reusable 内用 prop 控制） | `branches: [...]` |
| 2-3 | 仅本 frame | 主图层 + 旁边并排画分支副本（小尺寸） | `branch_replicas: [...]` |
| ≥ 4 | 跨多 frame | `Common/{Name}` + variants（多 prop 维度） | `branches: [...]` |
| ≥ 4 | 仅本 frame | 升格 Common 候选（询问用户） | 进 `promoted_candidates` |

> 注：分支数 = 1 但仍 stateful（如 `loaded`-only 数据卡）的 part，依然要在 .pen 内**显式标注 data_source**（写在节点的 description / Meta 文本里），但不需要画分支副本。

### 2.1 数据契约对齐表（新增产出）

把所有 stateful part 的 `data_source` 汇总到 `design-spec.md` 的"数据契约对齐"章节，按 `data_source_kind` 分组，便于和后端/客户端开发对齐。例如：

| Part | 数据源类型 | 数据源描述 | 出现 frame |
|------|-----------|-----------|-----------|
| Region/Background | backend | 旅游区配置接口（手绘贴图 URL + 覆盖经纬度边长） | P003-* |
| Common/TaskCapsule | mixed | 后端章节列表 + 客户端高亮 + 用户展开 | P003-* / P004-* |
| Common/CharacterBubble | client | GPS 感应触发 + 定时器隐藏 | P002 / P003 / P008 / P010 |

### 2.5 size_variants 检测（防 ref 重叠/溢出）

> 这一步是 P005-fragment 按钮重叠事故的预防针：在升格 / 复用 Common 时就把"是否需要 size variants"标清楚，phase-pen-build 才能正确实例化。

对每个 `decision == "new" | "reused" | "promoted"` 的 Common，按 `spec/common-components.md` 的"识别清单"判断 `size_variants_required`：

- 名称含 `Button` / `Btn` / `Cta` / `Action` → `true`
- 名称含 `Card` 且 appears_in 同时含全屏页（P003/P007/...）和弹窗页（P005/P006/...） → `true`
- 名称含 `Chip` / `Tag` 且明显有正文标签 vs 工具栏标签两种宽度 → `true`
- appears_in 中至少一个为弹窗场景（`P005-*` / `P006-*` / `P008-*` / `P011-*` / `P013-*` / `P014-*`）且自身能横排 → `true`

每个 `size_variants_required: true` 的 Common 必须在 component-plan 中给出 `sizes` 数组（默认 `["full", "half", "auto"]`），由 phase-pen-build 子代理在创建 Common 本体时落 variants。

### 3. 输出 component-plan.json

```json
{
  "common_components": [
    {
      "name": "Common/TaskCapsule",
      "decision": "new",
      "appears_in": ["P003-default", "P003-sensing", "P004-default"],
      "stateful": true,
      "data_source_kind": "mixed",
      "data_source": "[mixed] 后端章节列表 + 客户端高亮 + 用户展开",
      "branches": ["collapsed", "expanded", "highlighted"],
      "size_variants_required": false,
      "rationale": "三 frame 复用 + 分支可枚举"
    },
    {
      "name": "Common/PrimaryButton",
      "decision": "new",
      "appears_in": ["P002-default", "P005-fragment", "P006-finished", "P007-default", "P012-default"],
      "stateful": false,
      "branches": [],
      "size_variants_required": true,
      "sizes": ["full", "half", "auto"],
      "rationale": "全屏页用 full=280 / 弹窗双按钮用 half=141 / 父 layout 控宽用 auto；防 ref 重叠"
    },
    {
      "name": "Common/SecondaryButton",
      "decision": "new",
      "appears_in": ["P005-fragment", "P006-finished", "P008-default", "P011-coupons", "P013-cities"],
      "stateful": false,
      "branches": [],
      "size_variants_required": true,
      "sizes": ["full", "half", "auto"],
      "rationale": "与 PrimaryButton 配对横排，必须有 size variants"
    },
    {
      "name": "Common/POIMarker",
      "decision": "new",
      "appears_in": ["P003-default"],
      "stateful": true,
      "data_source_kind": "backend",
      "data_source": "[backend] 任务进度接口的 marker 状态字段",
      "branches": ["unlocked", "locked", "collected"],
      "size_variants_required": false,
      "rationale": "虽然只出现在一个 frame，但作为地图标记原子组件，预期 P006、P011 会复用 → 升格"
    },
    {
      "name": "Common/CharacterBubble",
      "decision": "new",
      "appears_in": ["P002-default", "P003-sensing", "P008-default", "P010-default"],
      "stateful": true,
      "data_source_kind": "client",
      "data_source": "[client] GPS 感应触发 + 定时器隐藏",
      "branches": ["hidden", "talking"],
      "size_variants_required": false,
      "rationale": "四 frame 复用，分支可枚举"
    }
  ],
  "promoted_candidates": [
    {
      "name": "Common/CityPicker",
      "appears_in": ["P013-cities"],
      "data_source_kind": "backend",
      "size_variants_required": false,
      "rationale": "单 frame 出现，但语义为跨场景城市选择器，建议升格"
    }
  ],
  "keep_local": [
    {
      "name": "Component/PortraitUnlockBurst",
      "appears_in": ["P005-portrait-unlock"],
      "stateful": true,
      "data_source_kind": "client",
      "rationale": "仅本 frame 的特效爆裂动画，无复用预期"
    }
  ]
}
```

### 4. 写出 design-spec.md

输出文件：`{ROUND_DIR}/design-spec.md`

结构（建议章节）：

```markdown
# 本轮设计规范（{ITER_NAME} · round-{ts}）

## 1. 命名规范
（include `spec/naming-convention.md` 主体）

## 2. 图层划分
（include `spec/layer-structure.md` 主体）

## 3. 通用组件抽取计划
| 名称 | 决策 | 数据源类型 | 呈现分支 | 出现位置 | 备注 |
|------|------|------------|----------|----------|------|

## 4. 待用户确认的升格候选（promoted_candidates）

## 5. 数据契约对齐表（含所有 stateful part）
按 data_source_kind 分组：

### [backend] 后端驱动
| Part | 数据源描述 | 呈现分支 | 出现 frame |
|------|-----------|----------|-----------|

### [client] 客户端计算驱动
...

### [interaction] 用户交互驱动
...

### [mixed] 综合驱动
...

## 6. 每 frame 的结构与分支摘要
> 这是 phase-pen-build 子代理逐 frame 建图层的"操作清单"。
> 每条来自 analysis/{frame_id}.md。

### P003-default · 地图主页-主态
[Parts]
- Region/Background（stateful: backend）
- Region/POIMarkerLayer
- Component/POIMarker（stateful: backend / branches: unlocked / locked / collected）
- Common/TaskCapsule（stateful: mixed / branches: collapsed / expanded / highlighted）
- Common/CharacterBubble（stateful: client / branches: hidden / talking）
- Region/Overlay（stateful: mixed / branches: none / sensing / spotlight）

[Stateful Parts 详情]
- Component/POIMarker
  · 数据源：[backend] 任务进度接口的 marker 状态字段
  · unlocked：高饱和图标，可点开 P006 弹窗
  · locked：灰阶图标，点击拦截
  · collected：带勾选印章
...

## 7. 视觉 Token（可选）
（颜色 / 字号 / 圆角 / 间距，由 STYLE_PROFILE 推断或留空给子代理在 Pencil 内决定）

## 8. 子代理执行约束（再次强调）
- 单次 batch_design ≤ 25 ops
- 先建 Common/* 再实例化
- frame 顶部首子节点必须是隐藏 Meta/Description
- 节点 name = {LayerType}/{ComponentName}
- 每个 part 一个图层节点，名称与 analysis 严格一致
- **每个 stateful part 节点必须挂一个隐藏 Meta/DataSource 子文本**，content = "[kind] 数据源描述"，便于和开发对齐
- stateful part 多分支必须画出 variants（或并排分支副本）；单分支 stateful 仍要标 data_source
```

## 用户确认门控

`design-spec.md` 写出后，编排者**必须**向用户展示以下摘要并等待确认：

- 本轮处理 frame 数 / 截图覆盖率
- 通用组件抽取计划（含 `promoted_candidates`，强制 UD）
- **`size_variants_required: true` 的 Common 列表**（弹窗双按钮等场景的关键防错信号，让用户感知是否漏标）
- stateful part 总数 / 按数据源类型分布（backend/client/interaction/mixed 各几）
- 数据契约对齐表头几条（让用户感知是否要调整数据源描述）

用户确认后才进入 phase-pen-build。

## 不做的事

- ❌ 不调用任何 Pencil MCP 工具（phase-pen-build 才动手）
- ❌ 不修改 prd-v3/ 任何文件
- ❌ 不重新分析 part / state（直接吃 analysis 产物）
- ❌ 不为 `pending_raw: true` 的 frame 编造视觉细节
