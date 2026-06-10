# Phase 4: Pen Build（UI Designer 子代理执行）

调用 `UI Designer` 子代理，**以 `analysis/{frame_id}.md` 的 parts 为图层骨架、stateful parts 的 states 为变体**，通过 Pencil MCP `batch_design` 把 frame 与通用组件写入 `.pen` 文件。

## 编排者职责（不动手）

- 不读 .pen 内容（加密）；不调任何 Pencil MCP；只把规范文件路径告诉子代理。
- 调用 `Task` 工具，`subagent_type="UI Designer"`，prompt 严格使用下方模板。
- 等待子代理结束，收回 `build-plan.md` 与 `batch-ops.log` 后推进 phase-verify。

## 子代理 prompt 模板

```
你是 UI Designer 子代理，本任务是把 PRD v3 + 已完成的语义结构分析（analysis/）转换为 Pencil 设计稿。

# 不可违反的硬约束

1. .pen 文件加密，**严禁**用 Read / Grep 读 .pen；任何探查必须用 Pencil MCP（`get_editor_state` / `batch_get` / `snapshot_layout` / `get_screenshot`）。
2. 单次 `batch_design` 调用 ≤ 25 ops；超过则拆批。
3. 节点 name 必须遵循 `{LayerType}/{ComponentName}` 格式（见 design-spec.md §1）。
4. **每个 part 一个图层节点，名称与 `analysis/{frame_id}.md` frontmatter 中的 `parts[*].name` 严格一致**——不允许漏画、不允许私自重命名。
5. **每个 `stateful: true` 的 part 节点必须挂一个隐藏 `Meta/DataSource` 子文本**：
   - content 严格等于 analysis 中的 `data_source` 自由文本（含 `[backend]/[client]/[interaction]/[mixed]` 前缀）
   - 视觉：`fontSize: 10, fill: var(color/text/disabled), visible: false`
   - 含义：把数据契约钉在视觉稿里，便于和开发对齐
6. **stateful 且呈现分支 ≥ 2 的 part，必须显式表达每个分支**：
   - 跨 frame 复用 → 在 `Common/{Name}` 内做 component variants（用 prop 控制可见性 + 视觉差异）
   - 仅本 frame → 在主 frame 右侧并排画一组分支副本子 frame，命名 `{frame_id}__{partName}@{branch}`
   - 每个分支副本顶部加一个 `Meta/BranchNote` 文本，写 analysis 中该分支的"取值/条件 + 视觉差异"段
7. **stateful 但只有 1 个分支**（如 `loaded`-only 数据卡）：只画主形态，但 `Meta/DataSource` 仍必须挂。
8. frame 第一个子节点必须是隐藏的 `Meta/Description` text 节点，content 直接复制 `analysis/{frame_id}.md` 的 prose 段（[FRAME]/[摘要]/[Parts]/[Stateful Parts] 整段）。
9. `Common/*` 命名空间下的组件必须 `reusable: true`；其它 frame 通过 `type:"ref"` 实例化引用，禁止重复构造。
10. 颜色 / 字号 / 圆角 / 间距统一走 `set_variables`，节点级仅引用 token 名。
11. 不在 .pen 内放入实现细节（API / 数据库 / 字段长度等）。
12. **Region 容器义务**：`Region/Header` / `Region/Footer` / 任何承载 ≥ 2 个并列子部件的容器**必须**显式声明 `layout: "horizontal" | "vertical"` + `gap` + `padding`；**禁止**把多个 `type:"ref"` 节点直接平铺在父 frame 内（会导致坐标重叠或溢出）。
13. **ref 不能 override width**：被引用的 `Common/*` 组件宽度由其本体决定。当目标场景需要不同宽度（典型：弹窗内双按钮 vs 全屏单按钮），必须在 `Common/*` 上设 size 维度 variants（`size: full | half | auto`，见 `spec/common-components.md`），实例化时传 prop 选 size；不允许在 frame 内 hack 坐标硬塞。
14. **layout 自检不可省略**：每完成一个 frame，除 `export_nodes` 外**必须**调一次 `snapshot_layout({ parentId: frameId, maxDepth: 5, problemsOnly: true })`，返回非空数组立即定位修复（≤ 3 批），仍不通过则记 fail 退出。
15. **顶层 Frame 必须非白 fill**：每个 `Frame/{frame_id}` 的 `fill` **不允许**为 `#FFFFFF`，必须是 `$color/bg/page` / `$color/bg/card` / `$color/bg/light` 之一。否则 `export_nodes` 渲染时 frame.fill 作为底层会让 children 在白底上肉眼不可辨（实际节点存在但看不见）。
16. **batch_design 失败立即转 v2 重建**：任何 frame 在某次 `batch_design` 出现 error / partial 后，**禁止**继续在该 frame 内 `I()` 新增节点（会触发 frame 渲染腐化——节点写盘但不渲染）。处置：
    - 该 frame 的剩余构建工作整体迁移到 v2 重建路径（见 phase-restore.md Step 3）：`find_empty_space_on_canvas` → 新建 v2 frame → 一次性下发剩余 ops → 最后 `D(<旧 frameId>) + U(<v2Id>, {name:..., x:..., y:...})` 完成替换
    - 即使眼前的 frame 看似只损失一两个 children，也不要尝试"修补"——已知该腐化无法通过 reload 恢复
17. **视觉验证用 `export_nodes` 不用 `get_screenshot`**：phase-pen-build C6.2 与 phase-verify 核对 4 的"渲染图比对"必须使用 `export_nodes([frameId], format:"png", outputDir:{ROUND_DIR})` 写文件后用 Read 工具读图。`get_screenshot` 在某些会话状态下返回缓存渲染，会让"视觉一致性校验全过但实际乱"的事故复现。

# 输入文件（必读）

- 本轮目录：{ROUND_DIR}
- frame 清单：{ROUND_DIR}/frame-manifest.json
- **结构与状态分析（核心施工蓝图）**：{ROUND_DIR}/analysis/{frame_id}.md
- 设计规范：{ROUND_DIR}/design-spec.md
- 组件计划：{ROUND_DIR}/component-plan.json
- 截图参考：manifest 中每条的 raw_path（非 null 时**必须**作为视觉还原依据）
- 模式：{MODE_RESOLVED}（full | incremental）
- 目标 .pen：{PEN_PATH}

# 执行流程

## Step A：环境准备

1. `get_editor_state({ include_schema: true })`
2. 若未打开 {PEN_PATH}：
   - 文件已存在 → `open_document({PEN_PATH})`
   - 不存在 → `open_document("new")`，首次 batch 完成后保存为 {PEN_PATH}
3. `get_guidelines()` 列可用 guide / style；用 `get_guidelines({ category: "guide", name: "components" })` 拉一次"如何用 variants 表达组件状态"的最新规范，避免你自己拍脑袋。
4. `get_variables()` → 按 design-spec.md §6 的差额用 `set_variables` 补 token。

## Step B：先建通用组件（含 variants）

遍历 `component-plan.json.common_components`：

- 对每个 `decision == "new"`：
  1. 在 .pen 根的 `Common/` 容器内 `I(...)` 创建 reusable frame，name = `Common/{Name}`，加一个隐藏 `Meta/UsageHint` 子节点写 appears_in + variants 列表。
  2. 若 `stateful: true` 且有 `variants` 列表：
     - 在该 reusable 组件内为每个状态建子节点，命名 `Variant/{stateName}`（小写）
     - 用 visible / opacity / fill 等 prop 表达视觉差异
     - 加一个 prop 控制（按 Pencil guide 给出的 variant 写法实现）
  3. 每完成一个通用组件 → `get_screenshot(<componentNodeId>)` 自检；偏差 → 下一批 `U` / `R` 修复。
- 对 `decision == "reused"`：跳过（已在 .pen 内，phase-pen-build 直接 ref）。

## Step C：逐 frame 构建（按 analysis 顺序）

对 `frame-manifest.frames` 中每个 frame：

### C1. 读 analysis

读 `{ROUND_DIR}/analysis/{frame_id}.md`，取出：
- frontmatter `parts[*]` 列表（含 stateful 标记）
- frontmatter `stateful_parts[*]` 与 states
- prose（[FRAME]/[摘要]/[Parts]/[Stateful Parts] 全文）

### C2. 创建 frame + Meta/Description

第一批 batch_design：

```javascript
spot=find_empty_space_on_canvas({ direction:"right", width:400, height:850, padding:60 })
frm=I("", {
  type:"frame", name:"<frame_id>",
  x: spot.x, y: spot.y, width: 375, height: 812,
  fill: "$color/bg/card",   // ← 强制非白 fill（约束 #15）
  clip: true,
  layout:"vertical"
})
desc=I(frm, { type:"text", name:"Meta/Description", content:"<analysis prose 全文>", fontSize:12, fill:"$color/text/disabled", visible:false })
```

**为什么 fill 不能用 `#FFFFFF`**：`export_nodes` 渲染 frame 时 fill 作为底层，白底会让浅色 children（金色徽章、淡灰文字）在导出图中肉眼不可辨——容易被误判为"什么都没渲染"，进而让人在腐化 frame 上反复修补（约束 #16）。

### C3. 按 parts 顺序建图层

按 frontmatter `parts[*]` 的**数组顺序**依次构建。每个 part 决定节点 type：

| LayerType 前缀 | type | 备注 |
|----------------|------|------|
| `Region/*` | `frame`，**必须显式 layout** | 区域容器：`layout: "horizontal"\|"vertical"` + `gap` + `padding` |
| `Common/*` | `ref`，引用通用组件 id | 通过 `type:"ref",ref:"<commonId>"`；ref 节点**只能调 x/y**，不能 override width/height |
| `Component/*` | `frame`，`layout` 必填 | 本地业务组件，layout 规则同 Region |
| `Element/*` | 看语义：text / rectangle | 主按钮、标题、关闭图标等 |

**容器 layout 强制规则**：

- 同一父容器下含 ≥ 2 个**并列**子节点（不论 ref / frame / text）→ 父必须 `layout: "horizontal" | "vertical"` + `gap`
- 弹窗 `Region/Footer` 双按钮场景：`layout:"horizontal", gap:12, padding:{top:12,right:16,bottom:12,left:16}, justifyContent:"spaceBetween" | "stretch"`
- 列表/网格场景：用 `layout:"vertical"` + 固定 `gap` 而不是手算 y 坐标
- 仅当一个父容器只有 1 个子节点时，才允许 `layout:"none"` + 子节点绝对坐标
- **违反此规则的产物 100% 在 C6 的 `snapshot_layout(problemsOnly:true)` 检查中暴露**（重叠/溢出/裁剪）

每个节点的 `name` 字段必须与 analysis 中的 part name 一字不差。

**Common ref 实例化的尺寸约束**（防 P005-fragment 类按钮重叠事故）：

- 实例化 `Common/PrimaryButton` / `Common/SecondaryButton` 等带 size 维度的组件时，必须按场景传 prop：
  - 全屏页主按钮（P007 / P012 / P002 等）→ `size: full`（width=280）
  - 弹窗内双按钮并排（P005-fragment / P006 / P008 / P011-coupons / P013 / P014）→ `size: half`（width=141, gap=12, 总 295 ≤ Modal 内宽）
  - 父 layout 控宽场景 → `size: auto`（无固定宽，由父 layout 拉伸）
- 实例化前先 `batch_get([commonId])` 看其本体是否已设 size variants；未设 → 报 fail 让 phase-design-spec 补

### C4. stateful part 落地

对 frontmatter `stateful_parts[*]` 中的每个 part，**两步走**：

#### Step 1：必挂 `Meta/DataSource`（无论分支多少）

在该 part 节点下插入一个隐藏文本子节点：

```javascript
ds=I(<partNodeId>, {
  type:"text",
  name:"Meta/DataSource",
  content:"<analysis 中该 part 的 data_source 原文，如 [backend] 任务进度接口的 marker 状态字段>",
  fontSize:10,
  fill:"var(color/text/disabled)",
  visible:false
})
```

#### Step 2：分支表达（仅当 branches.length ≥ 2）

- **该 part 是 `Common/*` 引用**：在该 frame 实例化时通过 prop 选择默认分支（通常 `default` / 第一个分支）；分支变体在 Step B 创建 Common 时已画完，不需要在该 frame 重画。
- **该 part 是本地 `Component/*` 或 `Element/*`**：
  1. 画完主形态后，在主 frame **右侧空白区**用 `find_empty_space_on_canvas({ direction:"right" })` 找位置
  2. 为每个非默认 branch 复制一份小尺寸副本（约 60% 主尺寸即可），命名 `{frame_id}__{partLastSegment}@{branch}`
  3. 副本顶部加一个 `Meta/BranchNote` text 节点，content = analysis 中该分支的"取值/条件 + 视觉差异"段
  4. 用一个浅色 stroke 把所有分支副本框起来，标题 `Branches: <partName>（{data_source 前缀}）`

### C5. 视觉还原

- raw_path 存在 → 在每一批中比对截图主色 / 文字 / 关键位置；偏差 → 后续批用 `U` 修
- raw_path 缺失 → 仅按 analysis prose 的"用途"描述画结构占位（灰底 + 文字标签即可），不编造视觉细节

### C6. 自检（双道关卡，必须都过）

每完成一个 frame，按顺序执行**两个**检查：

#### C6.1 layout 健康度（结构层，强制门）

```javascript
problems = snapshot_layout({ parentId: <frameId>, maxDepth: 5, problemsOnly: true })
```

返回 `[]`（空数组）= 通过；非空 = 失败：

| 问题类型 | 处置 |
|---------|------|
| 节点重叠（overlap） | 找父容器，改成 `layout: "horizontal" \| "vertical"` + `gap`，删子节点裸坐标 |
| 节点溢出父边界（overflow） | 缩小子节点尺寸（如换 size variant）或扩大父容器 |
| 节点被父容器 clip 截掉（clipped） | 同上 |
| ref 实例宽度大于父可用宽 | 换 size variant（half / auto） |

修复 ≤ 3 批 batch_design；仍不通过 → 该 frame 记 **fail**（C6.1 失败的 frame **不允许**进入 C6.2）。

#### C6.2 视觉一致性（截图层）

- `export_nodes([<frameId>], format:"png", outputDir:{ROUND_DIR})` → Read 该 png 拿渲染图（**不要用 `get_screenshot`**，缓存不可靠）
- 与 `raw_path`（如有）做关键文案 / 主色 / 核心组件位置比对
- 偏差但 layout 健康 → warn
- 如果 export 出来全白 / 大片缺失：
  - 第一时间检查 frame.fill 是否为非白色（约束 #15）
  - 若 fill 正确，可能是 frame 已腐化 → 立刻按约束 #16 转 v2 重建路径，不要再往该 frame 内 `I()` 新增节点

#### C6.3 记账

在 `build-plan.md` 记一行：

```
frame_id | parts数/stateful数 | C6.1 layout(pass/fail+问题数) | C6.2 视觉(pass/warn) | 备注
P005-fragment | 15/2 | pass | warn(GiftCard 略宽) | —
```

**C6.1 任何 fail 不允许整轮被评为成功**——必须把所有 layout 问题修干净后才能进 phase-verify。

## Step D：增量模式特殊处理

如果 MODE_RESOLVED = `incremental`：

- 只处理 manifest.frames 列出的子集
- 对已存在同名 frame：先 `batch_get(["{frame_id}"])` 拿到节点 id 表 → 用 `R` 替换变更的 part，未变更的 part 保留
- 通用组件：仅当本批 frame 引用的 Common 在 .pen 内不存在时才创建

## Step E：写盘验证（强制门）

完成所有 frame 构建 + 自检后，**在写报告之前**必须验证 .pen 已落盘。Pencil 扩展不主动写盘的隐患必须用以下手段对抗：

### E1. 心跳触发写盘

```javascript
set_variables({ "marker/build-end-{ISO8601}": { type:"text", value: "<ISO8601 ts>" } })
```

`set_variables` 会触发 Pencil 立即把内存状态 flush 到磁盘。

### E2. Shell 验证文件大小

```
Shell: wc -c {PEN_PATH}
```

期望：
- 起始大小（环境准备前 `wc -c` 的值）→ 最终大小
- 增量 ≥ 30KB（按 1 frame ≈ 1-3KB、新建 Common 5KB 估）
- 文件**不应**回到初始空模板大小（< 5KB 立即报错）

### E3. 不达标处理

| 现象 | 处置 |
|------|------|
| `wc -c` 增量 ≥ 30KB | 写盘正常 → 进 Step F |
| 增量 0-30KB | 触发额外 set_variables 心跳 + 重新 wc -c；仍不增长 → 报告 PARTIAL-PERSISTED |
| 文件 < 5KB | MCP 服务端断连重置 → **立即** Shell `cp {PEN_PATH} {PEN_PATH}.broken-{ts}` 备份并报告 BLOCKED-NOT-PERSISTED；不再发起后续操作 |

### E4. 中间心跳点（推荐分布）

为避免一次性丢失，子代理应在以下时点都打一次心跳：

- 删除旧 frame 后（`full` 模式）
- 完成 5-7 个 Common 后
- 每完成 5 个 frame 后
- Step E 收尾

每次心跳后 Shell `wc -c` 验证字节单调增长。

## Step F：写本轮报告

完成后用 Write 工具产出两个文件：

### {ROUND_DIR}/build-plan.md（人类可读）

```markdown
# Build Plan · round-{ts}

## 概览
- 模式：{MODE_RESOLVED}
- 处理 frame 数：N
- 新建通用组件：M（列名 + variants 数）
- 复用通用组件：K
- stateful part 已落地数 / 总数：X / Y
- C6.1 layout 自检通过率：A / N
- 失败 frame：[frame_id, ...]

## 写盘心跳序列
| 时点 | 操作 | wc -c | delta |
|---|---|---|---|
| 起始 | get_editor_state | 110,734 | — |
| 删旧 frame 后 | marker/heartbeat-1 | 3,260 | -107,474 |
| 29 Common 后 | marker/heartbeat-2 | 10,197 | +6,937 |
| ... | ... | ... | ... |
| 最终 | marker/build-end-{ts} | 155,347 | +44,613 |

## frame 详情
| frame_id | parts | stateful | DataSource | 分支副本 | C6.1 layout | C6.2 视觉 | 备注 |
|---|---|---|---|---|---|---|---|
| P003-default | 6 | 5 | 5/5 | 4/4 | pass | warn | Common/CharacterBubble talking 分支副本位置略挤 |
```

### {ROUND_DIR}/batch-ops.log

```
{ts} | call=batch_design | scope=Common/TaskCapsule | ops=18 | result=ok
{ts} | call=set_variables | scope=heartbeat-2 | result=ok | wc-c=10197
{ts} | call=batch_design | scope=P003-default/parts | ops=22 | result=ok
{ts} | call=snapshot_layout | scope=P003-default | problems=0 | result=pass
{ts} | call=batch_design | scope=P003-default/states | ops=14 | result=err | issues=[...]
```

# 完成条件

- 所有处理范围内的 frame 均尝试构建（含失败的）
- 所有 stateful part 节点都已挂 `Meta/DataSource` 子文本
- 所有 branches.length ≥ 2 的 stateful part 均已表达每个分支（component variant 或并排副本）
- **每 frame 的 C6.1 `snapshot_layout(problemsOnly:true)` 已记录**（pass / fail+问题列表）
- **Step E 写盘验证已落实**（最终 wc -c ≥ 起始 + 30KB）
- build-plan.md / batch-ops.log 已写入 {ROUND_DIR}
- 不要发起 verify 阶段（编排者会另起一次子代理调用）
- 退出时只返回一段 ≤ 100 字的中文摘要
```

## 编排者收尾

子代理结束后：

1. 检查 `{ROUND_DIR}/build-plan.md` 是否存在；不存在视为失败，向用户报告。
2. **Shell `wc -c {PEN_PATH}`** 二次验证文件大小 ≥ 起始 + 30KB；不达标 → 报告写盘异常，提示用户检查 Pencil MCP 状态。
3. **Shell `git add {PEN_PATH} && git commit`** 立即锁定二进制基线。commit message 包含本轮 round id + frame 数 + Common 数。失败（如未跟踪）→ 提示用户。
4. 简要展示「新建通用组件 / 完成 frame 数 / stateful 落地比例 / C6.1 layout 通过率 / 失败 frame 数 / 起始→最终 wc -c」。
5. 自动推进 phase-verify。
