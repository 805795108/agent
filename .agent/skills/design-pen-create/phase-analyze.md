# Phase 2: Analyze（结构与状态分析）

逐 frame 拆出语义 part、识别有状态的 part、为每个 stateful part 写状态枚举与含义。这是本技能"page detail"的真正承载文件——后续 phase-pen-build 直接照此建图层与变体。

## 目标

- 每个 frame 产一份 `analysis/{frame_id}.md`，含 frontmatter 结构化字段 + 模板化 prose
- 汇总所有 part / stateful part 频次到 `analysis-index.json`，供 phase-design-spec 抽取通用组件用
- 不动 `prd-v3/` 任何源文件

## 输入

| 路径 | 用途 |
|------|------|
| `{ROUND_DIR}/frame-manifest.json` | 本轮 frame 清单 |
| `prd-v3/pages/P***.md` | 页面 prose（页面交互 / 页面状态及对应 frame） |
| `prd-v3/designs/extracted/{frame_id}.md` | frame 元数据 + 已有 elements |
| `prd-v3/designs/raw/{frame_id}.{png,jpg,webp}` | 视觉参考（如有则**必读**） |
| `spec/frame-description-template.md` | 渲染模板与命名约束 |
| `spec/naming-convention.md` | 节点命名规则 |

## 编排者职责

- 不亲自做语义分析；委派 `UI Designer` 子代理（fast，可读图）按下方 prompt 执行
- 等子代理产出全部 `analysis/{frame_id}.md` 与 `analysis-index.json` 后推进 phase-design-spec

## 子代理 prompt 模板

```
你是 UI Designer 子代理，本任务是 PRD v3 的 frame 结构与状态分析。**只产文档，不动 .pen，不调 Pencil MCP。**

# 输入
- 本轮目录：{ROUND_DIR}
- frame 清单：{ROUND_DIR}/frame-manifest.json
- PRD 根：prd-v3/
- 设计稿原图目录：prd-v3/designs/raw/

# 工作流（对每个 manifest.frames[*] 重复）

## A. 收集线索

1. 读 `prd-v3/designs/extracted/{frame_id}.md`：取 description / state / elements
2. 读 `prd-v3/pages/{page_id}*.md`：取 `## 页面交互` 段（**全部**）和 `## 页面状态及对应 frame` 中本 frame 的描述
3. 若 `prd-v3/designs/raw/{frame_id}.{png,jpg,webp}` 存在 → **必须读图**，从视觉信息中识别更细的 part
4. 若 raw 缺失：基于 prose 做最佳推断，并在每个未确认条目后标 `（待截图确认）`

## B. 拆 part

按以下顺序拆出该 frame 的 parts：

1. **页面骨架级 Region**：Background / Header / Content / Footer / Overlay / StatusBar 中实际出现的
2. **业务组件级 Component**：在 Region 内承担独立交互的语义单元（任务胶囊、角色气泡、点位标记、卡片等）
3. **基础元素级 Element**：仅当该元素在交互上有独立含义（主按钮、关闭图标、标题文字）时单列；纯装饰文字 / 图标不必列

命名严格遵循 `{LayerType}/{PascalName}` 形式。**禁止** `Component/Frame1` `Component/Box` 这类无语义命名。

## C. 标 stateful（按"数据/计算驱动"判定）

对每个 part 判断：

> 它的展示内容或样式**是否需要通过后端数据 / 客户端计算 / 用户交互的运行时结果**获取？

- 是 → 标 `stateful: true`
- 否（内容与样式纯静态写死）→ 标 `stateful: false`

**判断时优先扫"数据来源"，而不是"它有几种长相"**——只有一种长相但内容来自后端依然是 stateful（如静态布局的用户名标签）。

判定提示：

- 在 page prose 与 raw 截图中查找"来自后台 / 来自定位 / 来自计时 / 用户切换"等线索
- 涉及"列表 / 头像 / 进度 / 角色名 / 标记态"等业务字段一律 stateful
- 容器层（Region/...）一般静态，但**承载需要后端配置驱动布局**（如 P003 的手绘贴图覆盖边长）则 stateful
- 仅有 hover/点击高亮反馈但内容不变的纯按钮：取决于实际是否要画两态——通常按 `[interaction]` stateful 处理

## D. 写状态定义（仅 stateful 的 part）

对每个 stateful part 必须写出：

1. **数据源**：选 `[backend] / [client] / [interaction] / [mixed]` 之一作为前缀，接一段自由文本说明具体来源（接口名 / 计算依据 / 用户操作）
2. **呈现分支**（`branches`）：列举该 part 因数据/计算/交互的不同结果会呈现的视觉枚举；互斥可枚举
3. 每个分支写出：
   - 对应的数据/计算/交互取值或条件
   - 视觉差异（颜色 / 图标 / 文案 / 形态）

呈现分支命名小写 kebab-case，参考 `spec/frame-description-template.md` 的命名词典。

## E. 写出 analysis/{frame_id}.md

frontmatter 用结构化字段供下游脚本消费：

```yaml
---
frame_id: P003-default
page_id: P003
has_raw: true
parts:
  - name: Region/Background
    stateful: true
    data_source_kind: backend
  - name: Region/POIMarkerLayer
    stateful: false
  - name: Component/POIMarker
    stateful: true
    data_source_kind: backend
  - name: Common/TaskCapsule
    stateful: true
    data_source_kind: mixed
  - name: Common/CharacterBubble
    stateful: true
    data_source_kind: client
  - name: Region/Overlay
    stateful: true
    data_source_kind: mixed
stateful_parts:
  - name: Region/Background
    data_source: "[backend] 旅游区配置接口（手绘贴图 URL + 覆盖经纬度边长）"
    branches: [loaded, loading]
  - name: Component/POIMarker
    data_source: "[backend] 任务进度接口的 marker 状态字段"
    branches: [unlocked, locked, collected]
  - name: Common/TaskCapsule
    data_source: "[mixed] 后端章节列表 + 客户端高亮 + 用户展开"
    branches: [collapsed, expanded, highlighted]
  - name: Common/CharacterBubble
    data_source: "[client] GPS 感应触发 + 定时器隐藏"
    branches: [hidden, talking]
  - name: Region/Overlay
    data_source: "[mixed] 客户端 GPS 触发 sensing + 首次进入触发 spotlight"
    branches: [none, sensing, spotlight]
---
```

> 字段说明：
> - `parts[*].stateful: true` 时**必须**同步给一个 `data_source_kind`（`backend` / `client` / `interaction` / `mixed`），便于下游做数据契约对齐统计
> - `stateful_parts[*].branches` 即旧字段 `states`，命名调整以贴合新定义
> - `stateful_parts[*].data_source` 是带类型前缀的自由文本，原样进 prose 与 .pen Meta 文本

prose 严格按 `spec/frame-description-template.md` 渲染（[FRAME] / [摘要] / [Parts] / [Stateful Parts]）。

## F. 汇总 analysis-index.json

全部 frame 处理完后写出：

```json
{
  "by_part": {
    "Common/TaskCapsule": {
      "appears_in": ["P003-default", "P003-sensing", "P004-default"],
      "stateful": true,
      "data_source_kinds": ["mixed"],
      "all_branches": ["collapsed", "expanded", "highlighted"]
    },
    "Region/Background": {
      "appears_in": ["P003-default", "P003-sensing", "P003-browse-only", "P005-fragment"],
      "stateful": true,
      "data_source_kinds": ["backend"],
      "all_branches": ["loaded", "loading"]
    },
    "Element/CloseIcon": {
      "appears_in": ["P004-default", "P006-finished"],
      "stateful": false
    }
  },
  "by_frame": {
    "P003-default": ["Region/Background", "Region/POIMarkerLayer", "Component/POIMarker", "Common/TaskCapsule", "Common/CharacterBubble", "Region/Overlay"]
  },
  "stats": {
    "total_frames": 24,
    "total_parts": 87,
    "stateful_parts": 53,
    "by_kind": { "backend": 28, "client": 12, "interaction": 6, "mixed": 7 },
    "candidate_common": 9
  }
}
```

# 退出
- 所有 analysis/*.md 写完
- analysis-index.json 写完
- 返回一段 ≤ 100 字中文摘要：处理 frame 数 / 平均 part 数 / stateful 比例 / 数据源类型分布（backend/client/interaction/mixed 各几）
```

## 编排者收尾

子代理结束后：

1. 检查 `{ROUND_DIR}/analysis/` 文件数 == manifest.frames.length
2. 检查 `{ROUND_DIR}/analysis-index.json` 存在
3. 抽样向用户展示 1-2 个 analysis 文件作为预览
4. 自动推进 `phase-design-spec`

## 不做的事

- ❌ 不调 Pencil MCP（这是 phase-pen-build 的事）
- ❌ 不修改 prd-v3 任何源文件
- ❌ 不为 stateful part 直接画状态变体（分析阶段只写文字描述）
- ❌ 不抽取通用组件（让 phase-design-spec 基于频次决定）
