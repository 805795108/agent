# 图层划分规则（不变契约）

> 适用对象：每个 frame 内部的层级组织。  
> 目标：让任何人打开 .pen 后能在 30 秒内定位到「哪一段是布局 / 哪一段是组件 / 哪一段是基础元素」。

## 4 层结构

```
Frame {page_id}-{state}
├── Meta/Description           ← Layer 0：元信息（隐藏）
├── Region/Header              ← Layer 1：功能区域
│   ├── Common/Header          ← Layer 2：通用组件实例
│   └── Component/...          ← Layer 2：业务组件
├── Region/Content
│   ├── Component/TaskCapsule  ← Layer 2
│   │   ├── Slot/ChapterChips  ← Layer 3：实例内可覆盖槽
│   │   └── Element/...        ← Layer 3：基础元素
│   └── Element/...
├── Region/Footer
└── Region/Overlay             ← 仅在弹层 / 引导态出现
```

### Layer 0 · Meta

- **必填**：每个 frame 第一个子节点必须是 `Meta/Description` 文本节点。
- 内容：来自 `phase-design-spec.md` 渲染的 FRAME 说明文案块。
- 视觉：`fontSize: 12, fill: token(color/text/disabled), visible: false`（或 opacity: 0），不影响最终视觉。
- 用途：在 Pencil 编辑器里可直接看到本页用途，避免设计师临场猜。

### Layer 1 · Region

固定枚举，按需出现：

| Region | 用途 | 出现条件 |
|--------|------|----------|
| `Region/StatusBar` | 顶部系统栏（手机刘海/状态） | 移动端页面默认有 |
| `Region/Header` | 业务级顶栏（导航 / 标题 / 返回） | 大部分页面 |
| `Region/Content` | 主内容区（**必有**） | 所有页面 |
| `Region/Footer` | 底部栏 / Tab Bar / 主操作 | 看页面 |
| `Region/Overlay` | 浮层（弹窗、遮罩、聚光灯、气泡） | 弹窗页与引导态 |
| `Region/Background` | 全屏背景图 / 装饰底（地图、贴图） | 仅有视觉底图的页面 |

> Region 是布局容器，不允许直接放 `Element/*`；Element 必须包在 `Component/*` 或子 `Region/*` 内。  
> 例外：极简页面（如 P001 loading）允许 `Region/Content > Element/*` 直挂。

### Layer 2 · Component / Common

业务组件层。三种来源：

1. **Common 实例**：`type:"ref", ref:"<commonId>"`，name = `Common/{Name}`
2. **本地业务组件**：name = `Component/{Name}`，仅在该页使用
3. **复合组件**：内部含 Slot，slot name = `Slot/{Purpose}`

> 复合组件优先用 Slot 暴露可变内容；不要在父组件外部用 ID 路径深挖修改子节点（脆弱）。

### Layer 3 · Element / Slot

最小语义单元。允许的节点 type：

- `text`（文本）
- `frame`（容器，但只能装 Element 或更小的 Component）
- `rectangle`（背景 / 占位 / 图片填充载体）
- `ref`（嵌套组件实例，但通常归属 Layer 2）

不允许在 Element 层再嵌套 Region。

## 命名 + 层级一致性

| 节点 name 前缀 | 必须出现的层级 | 不可出现的层级 |
|----------------|----------------|----------------|
| `Meta/*` | Frame 直接子（首位） | 任何其他位置 |
| `Region/*` | Frame 直接子 | Component 内 / Element 内 |
| `Common/*` | Region 内 / Component 内 | Frame 直接子（特殊：弹窗页除外） |
| `Component/*` | Region 内 / Common 内 | Frame 直接子 |
| `Element/*` | Component 内 / Common 内 / Region 内（极简页例外） | Frame 直接子 |
| `Slot/*` | reusable 组件定义内 | 普通 frame / 普通 Component |

## 弹窗 / 模态页特殊布局

弹窗类页面（`Px-modal-*` / `Px-empty` / `Px-overlay`）允许：

```
Frame Px-state
├── Meta/Description
├── Region/Background     ← 半透明遮罩
└── Region/Overlay        ← 弹窗主体容器
    ├── Component/Px-Card
    │   ├── Region/Header（弹窗内部 region 允许嵌套）
    │   ├── Region/Content
    │   └── Region/Footer
    └── Element/CloseIcon
```

## Region / Component 容器 layout 强制规则

> 此规则是 P005-fragment 双按钮重叠事故的根本对策——**容器没声明 layout 就靠绝对坐标定位 ref，是事故温床**。

### 何时必须显式声明 `layout`

| 容器情形 | layout 要求 |
|---------|------------|
| `Region/*` 含 ≥ 2 并列 Common ref / Component / 子 Region | **必须**：`layout: "horizontal" \| "vertical"` + `gap` + `padding` |
| `Region/*` 含 1 个子节点 | 允许 `layout: "none"` + 子节点绝对坐标 |
| `Component/*` 含 ≥ 2 并列子部件 | 同 Region |
| 弹窗 `Region/Footer` 双按钮 | 必须 `layout:"horizontal", gap:12, padding:{12,16,12,16}, justifyContent:"stretch" \| "spaceBetween"` |
| 列表 / 卡片网格 | `layout:"vertical"` + 固定 `gap`，**禁止**手算 y 坐标 |
| `Region/Background` 仅作底图 | 允许 `layout:"none"`，子节点装饰用绝对定位 |
| `Region/Overlay` 弹窗 / 遮罩 | layout 视情况；遮罩本身不需要 layout，但其内部弹窗主体（含 ≥ 2 区域）必须 layout:"vertical" |

### ref 节点的位置约束

- `type:"ref"` 节点**只能**调 `x` / `y`，**不允许** override `width` / `height`
- 当父容器是 `layout:"horizontal"|"vertical"`，ref 节点甚至**不应**写 x/y（让 layout 引擎算）
- 需要不同宽度 → 在 Common 本体加 `size: full|half|auto` variants（见 `common-components.md`）
- 违反此规则 → `snapshot_layout` 必报 overlap / overflow

### 反例 vs 正例（与 P005 同形）

❌ **反例**：

```javascript
footer = I(rootId, { type:"frame", name:"Region/Footer", layout:"none", x:0, y:520, width:375, height:80 })
btnSec = I(footer, { type:"ref", ref:secondaryId, x:104, y:0 })  // 280 宽
btnPri = I(footer, { type:"ref", ref:primaryId, x:108, y:0 })    // 280 宽 ← 与上重叠
```

✅ **正例**：

```javascript
footer = I(rootId, {
  type:"frame", name:"Region/Footer",
  layout:"horizontal", gap:12,
  padding:{ top:12, right:16, bottom:12, left:16 },
  justifyContent:"stretch",
  x:0, y:520, width:375, height:80
})
btnSec = I(footer, { type:"ref", ref:secondaryId, props:{ size:"half" } })
btnPri = I(footer, { type:"ref", ref:primaryId,   props:{ size:"half" } })
```

## 检查清单（子代理自查用）

构建完成每个 frame 后子代理应自查：

- [ ] 第一个子节点是 `Meta/Description`
- [ ] 至少存在 `Region/Content`
- [ ] 没有 `Element/*` 直接挂在 Frame 下（除极简页例外）
- [ ] 没有 `Region/*` 嵌在 `Component/*` 或 `Element/*` 内（弹窗内部 region 例外）
- [ ] 通用组件全部以 `type:"ref"` 引用 Common，无重复构造
- [ ] 节点 name 与 LayerType 前缀符合 `naming-convention.md`
- [ ] **所有含 ≥ 2 子部件的容器都显式声明了 `layout` + `gap` + `padding`**
- [ ] **没有 ref 节点 override 了 width / height**
- [ ] **`snapshot_layout({ parentId: <frameId>, problemsOnly: true })` 返回 `[]`**（核对 5 强制门）
