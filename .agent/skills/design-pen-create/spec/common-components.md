# 通用组件抽取规则（不变契约）

> 决策对象：哪些元素值得抽成 `Common/*` reusable 组件，哪些应保持本地。  
> 执行时机：`phase-design-spec` 自动跑出候选 → 用户确认 → `phase-pen-build` 落地。

## 抽取的目的

1. **一致性**：同一种交互组件在多页保持视觉与行为统一。
2. **效率**：通用组件改一处 → 所有引用 frame 同步更新。
3. **可读性**：阅读 .pen 时一眼看出「这是公共组件 vs 这是页面特例」。

## 抽取四档决策

| 决策 | 触发条件 | 动作 |
|------|---------|------|
| `new` | 跨 ≥ 2 frame 出现，命名后缀一致，语义一致 | 必须抽取 |
| `reused` | .pen 内已存在同名 `Common/*` | 直接 `type:"ref"` 引用 |
| `promoted` | 仅 1 frame 出现，但属于通用容器语义（Header / Footer / Bubble / RedDot 等） | 询问用户是否升格；用户拍板 |
| `keep_local` | 跨 frame 出现但形态/交互差异大；或仅本页使用 | 不抽取，标 `Component/*` 即可 |

## 命名后缀语义识别（自动）

`phase-design-spec` 在聚合候选时按元素 id 末段做语义匹配：

| 末段关键词 | 语义类别 | 默认决策 |
|------------|----------|----------|
| `header`、`top-bar`、`nav-bar` | 顶栏 | `new`（≥2 出现）/ `promoted`（=1 出现） |
| `footer`、`bottom-bar`、`tab-bar` | 底栏 | 同上 |
| `bubble`、`tooltip`、`popover` | 浮层提示 | 同上 |
| `red-dot`、`badge`、`unread-mark` | 红点徽标 | `new` 必然 |
| `button`、`btn`、`primary-cta` | 主按钮 | `new`（≥2）/ `keep_local`（视觉差异大） |
| `card`、`item`、`row` | 列表项 / 卡片 | 看视觉一致性 |
| `modal`、`drawer`、`dialog` | 模态容器 | `new`（≥2）/ `promoted`（=1） |
| `loading`、`empty-state`、`error-state` | 占位状态 | `new` 必然 |

> 该表只是默认推断；最终决策由用户在 phase-design-spec 的确认门控里拍板。

## 视觉差异判断

判定「是同一个组件 / 还是只是看着像」用以下要点：

- **结构相似度**：根容器布局 + 子元素数量级是否相同？
- **核心元素一致**：图标位置 / 文字位置 / 主操作位置 是否在同一象限？
- **状态可统一**：能否用 props/variants 表达差异（深浅色、有无角标）？

任何一项不满足 → 不抽取，保持本地或拆为多个 Common（如 `Common/HeaderHome` / `Common/HeaderDetail`，但慎用）。

## 通用组件结构契约

每个 `Common/*` reusable 组件必须：

- 设 `reusable: true`
- name = `Common/{PascalCaseName}`
- 提供至少一个隐藏的 `Meta/UsageHint` 文本子节点（`fontSize:10, visible:false`），写明该组件的用途、props、典型实例化位置
- 暴露需要被覆盖的内容点为 `Slot/{Purpose}` 节点

## Size variants（防 ref 重叠/溢出事故）

> **背景**：Pencil ref 节点不能 override 被引用组件的 width/height；当一个 `Common` 同时被「全屏单按钮」与「弹窗双按钮」两种场景使用时，单一固定宽必出问题（典型：P005-fragment 双 ref 完全重叠）。

### 强制规则

带宽度变化场景的 `Common/*` 组件必须在本体内预置 **size variants** 维度：

| size | 适用场景 | 默认 width | 备注 |
|------|---------|-----------|------|
| `full` | 全屏页底部主 CTA / 全屏单按钮列 | `var(spacing/screen-content-width)` 或固定 280 | 默认 size |
| `half` | 弹窗内双按钮并排（取消 + 确认） | `(modal_inner_width - gap) / 2`，常见 141 | gap 默认 12 |
| `auto` | 父容器有 layout 控宽（如 `Region/Footer{layout:horizontal,justifyContent:stretch}`） | 不写死，由 layout 拉伸 | 推荐场景 |

### 谁要加 size variants（识别清单）

凡符合以下任一条件的 `Common/*` → **必须**在 phase-design-spec 阶段就标注 `size_variants_required: true`：

- 名称含 `Button` / `Btn` / `Cta` / `Action`
- 名称含 `Card` 且在弹窗与列表两种场景都被引用
- 名称含 `Chip` / `Tag` 且明显有「正文标签 vs 工具栏标签」两种宽度
- 跨 frame 复用且其中至少一个为弹窗场景（`P005-*` / `P006-*` / `P008-*` / `P011-*` / `P013-*` / `P014-*`）

### 落 .pen 的写法

#### 方法 A：单 Common + variants（推荐）

```javascript
btn = I("rootId", {
  type: "frame",
  name: "Common/PrimaryButton",
  reusable: true,
  variants: {
    size: { full: { width: 280 }, half: { width: 141 }, auto: { width: "fill" } }
  },
  ...
})
```

实例化：

```javascript
inst = I(footerId, { type: "ref", ref: btn, props: { size: "half" }, x: 0, y: 0 })
```

#### 方法 B：拆多个 Common（仅 variants 不被 Pencil 当前版本支持时降级）

```
Common/PrimaryButton          // 默认 280 宽（保留旧名兼容）
Common/PrimaryButton/Half     // 141 宽
```

> 当前以方法 A 为主；若 Pencil MCP 报 variants schema 错，按方法 B 降级且在 component-plan.json 标 `degraded_to_split: true`。

### 反例 vs 正例

❌ **反例（P005-fragment 当前问题）**：

```
P005-fragment / Region/Body
├── ref: Common/SecondaryButton  x=104  y=520  ← ref 节点裸坐标
├── ref: Common/PrimaryButton    x=108  y=520  ← 与上面重叠 92%
```

✅ **正例（应有结构）**：

```
P005-fragment / Region/Footer (layout:horizontal, gap:12, padding:{12,16,12,16})
├── ref: Common/SecondaryButton  props:{size:"half"}
└── ref: Common/PrimaryButton    props:{size:"half"}
```

→ Region 的 layout 引擎自动算出 x/y，gap 强制不重叠；snapshot_layout 0 problems。

### 示例：Common/TaskCapsule

```
Common/TaskCapsule (reusable)
├── Meta/UsageHint  → "胶囊任务条 + 章节 chip 横向滚动；用于 P003/P004"
├── Region/Header
│   └── Element/Title
├── Region/Content
│   └── Slot/ChapterChips      ← 实例处通过 R(<inst>/Slot/ChapterChips, {...}) 覆盖
└── Element/Indicator
```

实例化与覆盖：

```javascript
// 在 P003-default 里实例化 TaskCapsule
cap=I("regionHeaderId", { type:"ref", ref:"commonTaskCapsuleId" })
// 覆盖章节 chip 内容
chips=R(cap+"/Slot/ChapterChips", { type:"frame", layout:"horizontal", children:[...] })
```

## 反例

| 反例 | 错误原因 | 正确做法 |
|------|----------|----------|
| 把页面级 `Region/Header` 直接复用到另一个页面 | Region 不是组件 | 在 Region/Header 内部抽 `Common/Header` |
| 给每个状态建一个 Common（HeaderLight / HeaderDark） | 状态膨胀命名 | 一个 `Common/Header` + variant `theme` |
| 把单页出现的小图标也升格 Common | 噪声多于收益 | 仅升格语义级容器；图标用 stock/AI 图填充 |
| Common 内部直接放 `Element/Title` 而不留 Slot | 失去可定制性 | 用 `Slot/Title` 暴露给实例覆盖 |

## 升格触发的人工确认

`phase-design-spec` 检测到 `promoted` 候选时，必须向用户呈现：

```
建议升格为通用组件：
- Common/CharacterBubble（仅 P003-sensing 出现，但属于跨场景气泡容器）
  → 是否升格？[Y/N]
- Common/CityPicker（仅 P013-cities 出现，未来 P015 可能复用）
  → 是否升格？[Y/N]
```

用户拍板后才进入 phase-pen-build。
