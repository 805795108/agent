# 命名规范（不变契约）

> 适用对象：`prd-v3/designs/design.pen` 内所有节点。  
> 谁遵守：UI Designer 子代理 + 后续手工编辑设计师。

## 1. Frame（页面态）命名

```
{page_id}-{state}
```

- `page_id`：来自 PRD `pages/P***.md`，形如 `P001` / `P003`。
- `state`：小写 kebab-case，与 `prd-v3/designs/extracted/{frame_id}.md` 的 `state` 字段**完全一致**。
- 示例：`P003-default` / `P003-sensing` / `P011-cards` / `P011-coupons`。

> Frame 节点的 `name` 字段 == frame_id；不允许使用 `Frame 1` `Untitled` 等默认名。

## 2. 节点 name 字段（所有非 Frame 节点）

```
{LayerType}/{ComponentName}
```

| LayerType | 含义 | 示例 |
|-----------|------|------|
| `Meta` | 元信息（页面说明 / 调试标签 / hidden 注释） | `Meta/Description` |
| `Region` | 功能区域容器（页面级布局） | `Region/Header` `Region/Content` `Region/Footer` `Region/Overlay` |
| `Component` | 业务组件（独立语义单元） | `Component/TaskCapsule` `Component/CharacterBubble` |
| `Element` | 基础元素（text / icon / image / button 单体） | `Element/Title` `Element/SubmitButton` |
| `Common` | 通用组件（reusable，跨 frame 共享） | `Common/Header` `Common/TaskCapsule` |
| `Slot` | 占位槽（用于组件实例覆盖） | `Slot/Title` `Slot/Content` |

### ComponentName 规则

- **PascalCase**（即使 LayerType 是 `Element`/`Region`）。
- 必须**业务语义化**，禁止纯布局描述：
  - ✅ `Component/TaskCapsule`、`Element/CharacterBubble`、`Region/CollectModal`
  - ❌ `Component/Frame1`、`Component/HBox`、`Component/RedBox`、`Element/Text2`
- 状态变体不进 ComponentName，走 props/variants：
  - ✅ `Common/Header` 一个组件 + `props.theme = light/dark`
  - ❌ 不要建两个 `Common/HeaderLight` `Common/HeaderDark`

## 3. 通用组件命名空间 `Common/`

跨 ≥ 2 frame 出现的组件 → 必须置于 `Common/` 命名空间，并设 `reusable: true`：

| 已识别的项目通用组件（示例） | 出现位置 |
|------------------------------|----------|
| `Common/TaskCapsule` | P003-* / P004-* |
| `Common/CharacterBubble` | P002 / P003 / P008 / P010 |
| `Common/Header` | P011 / P012 |
| `Common/RedDot` | P004 / P011 / P012 |
| `Common/PrimaryButton` | 多页 |
| `Common/IconButton` | 多页 |
| `Common/PortraitSlot` | P005 / P010 |

> 实际清单由 `phase-design-spec` 基于 manifest 计算后写入 `component-plan.json`。

## 4. Variables / Tokens 命名

通过 Pencil `set_variables` 注册的 token：

```
color/primary
color/bg/page
color/bg/card
color/text/primary
color/text/secondary
color/text/disabled
color/border/default
color/state/success
color/state/warn
color/state/danger
font/size/title
font/size/body
font/size/caption
radius/sm
radius/md
radius/lg
spacing/xs
spacing/sm
spacing/md
spacing/lg
spacing/xl
```

- 节点级**禁止硬编码** `#FFAA00` `fontSize:14`，必须引用 token。
- 例外：纯装饰性插画 / AI 生成图（G 操作生成的图片填充）允许保留原色。

## 5. ID（自动生成，不参与命名）

- 节点 `id` 由 Pencil 自动生成（短 hash），永远**不要**人为指定。
- 引用节点用 binding（同一次 batch_design 内）或 `{instanceId}/{descendantId}`（跨调用）。

## 6. 反例对照表

| 错误命名 | 错误原因 | 正确写法 |
|----------|----------|----------|
| `Frame 1` | 默认名 | `P003-default` |
| `MainContent` | 缺 LayerType 前缀 | `Region/Content` |
| `task_capsule` | snake_case，非 PascalCase | `Component/TaskCapsule` |
| `Common/HeaderDark` | 状态进了名字 | `Common/Header` + variant |
| `Component/HBox` | 纯布局描述 | `Region/Toolbar` 或 `Component/StatusBar` |
| `Element/Text` | 无业务语义 | `Element/Title` `Element/CtaLabel` |
