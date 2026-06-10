# Phase 6 (optional): Restore（截图驱动视觉还原）

> 当 .pen 已存在但**视觉与设计稿差距大**时使用。phase-verify 报 fail（视觉一致性 < 70%）或用户明确要求"按截图还原某 frame"是触发条件。
> 本阶段不替代 phase-pen-build——它是后期对单 frame 的精修闭环，不重跑全量。

## 何时跑

| 触发条件 | 处置 |
|---|---|
| `prd-v3/screenshot/` 或 `prd-v3/designs/raw/` 有截图，但 .pen 内对应 frame 视觉粗糙 | 跑 phase-restore（按 frame 选择性精修） |
| phase-verify 报 fail 且核对 4 视觉对照差距大 | 仅对 fail frame 跑 phase-restore |
| 用户指名某 frame "页面还是乱的" / "和设计稿对不上" | 单 frame 跑 phase-restore |
| 设计稿在 `prd-v3/screenshot/` 但**没有显式映射到 frame_id** | 先跑 Step 1（mapping），再跑 Step 2 |

## 输入

| 参数 | 必选 | 说明 |
|---|---|---|
| `SCREENSHOT_DIR` | 否 | 截图目录；默认 `prd-v3/screenshot/` 与 `prd-v3/designs/raw/` 都扫 |
| `TARGET_FRAMES` | 否 | 限定 frame 列表，如 `P005-fragment,P002-default`；默认所有有源稿的 frame |
| `STRATEGY` | 否 | `v2-rebuild` \| `inplace-patch`；默认 `v2-rebuild`（强烈推荐） |
| `PEN_PATH` | 否 | 默认 `prd-v3/designs/design.pen` |
| `ITER_NAME` | 否 | 缺省读 `ai-docs/.active-iteration` |

## 三大已知陷阱（必读，否则白干）

### 陷阱 A：旧 frame 状态腐化（**核心**）

**现象**：当某 frame 历史上经历过 `batch_design` 失败（即使 1 次），后续往该 frame 内 `I()` 新增 children 会出现：

| 项 | 状态 |
|---|---|
| `batch_design` 报告 | ✓ 成功 |
| `batch_get` 查询 | ✓ 节点存在，属性正确 |
| 磁盘 `.pen` 文件 | ✓ 含完整 JSON |
| `get_screenshot` / `export_nodes` | ✗ **新节点不渲染** |
| `open_document(...)` reload | ✗ 仍不渲染 |

**根因推断**：Pencil MCP 服务端在 batch 失败后，对该 frame 留下了某种渲染屏蔽 flag，无法通过 reload 清除。

**解决方案（唯一可靠）**：**v2 重建路径**——不要在腐化 frame 上修补，直接在画布空白区建一个新 frame，最后整 frame 替换。

### 陷阱 B：export_nodes 中 frame.fill 是底层

**现象**：v2 frame 顶层 `fill: "#FFFFFF"` 时，`export_nodes` 输出全白图，看似 children 都没渲染。

**真相**：children 实际在 fill 之上正常渲染，但白色 fill 把所有低对比度内容（金色徽章、浅色文字）染成肉眼不可辨。

**对策**：
- 顶层 frame 必须设非白色 fill（深色页用 `$color/bg/page` / `$color/bg/card`，浅色页用 `$color/bg/light` 或带轻微色调）
- `find_empty_space_on_canvas` 后立刻给新 frame 赋深色 fill，再开始填 children
- 验证时若发现 export 全白，第一时间检查 frame.fill 而不是怀疑 children 没生成

### 陷阱 C：get_screenshot 渲染缓存不可靠

**现象**：`batch_design` 成功 → `get_screenshot` 仍然返回旧画面（缓存）；reload 也不刷。

**对策**：**视觉验证一律用 `export_nodes`**，不用 `get_screenshot`。export_nodes 写文件后用 Read 工具读图，是确定性渲染。get_screenshot 只用于**结构层粗略目检**（看 mood）。

---

## 闭环工作流（核心）

```
┌──────────────────────────────────────────────────────────────────┐
│ Step 0：MCP 渲染管线健康检查（强制门，跳过 = 有可能浪费一整轮）  │
│   建最小 sanity frame（200×100 dark + 白色 "OK" text）           │
│   export_nodes 看 png ≥ 5KB；若 ≈ 8440B 全白 → ABORT，提示重启  │
├──────────────────────────────────────────────────────────────────┤
│ Step 1：截图映射（仅当截图未与 frame_id 对应时）                 │
│   子代理 explore 读 jpg/png，输出 screenshot-mapping.json        │
│   用户审阅 + 复制改名到 prd-v3/designs/raw/{frame_id}.png        │
├──────────────────────────────────────────────────────────────────┤
│ Step 2：单 frame 视觉对比                                        │
│   读源稿截图 + 当前 .pen frame export → 写 restore-{frame}.md    │
│   含：结构差异表 / 元素级差异 / 操作清单 / 待用户裁定的歧义点    │
├──────────────────────────────────────────────────────────────────┤
│ Step 3：v2 重建下发（推荐路径）                                  │
│   find_empty_space_on_canvas → I(root) 顶层非白 fill             │
│   一次性 batch_design 下发完整结构（≤ 25 ops，超则拆 batch）     │
│   每批次后 export_nodes + 与源稿对比                             │
├──────────────────────────────────────────────────────────────────┤
│ Step 4：替换 + 验证 + commit                                     │
│   D 旧 frame_id → U v2 改名为 frame_id + 移到原坐标              │
│   snapshot_layout(problemsOnly:true) 必须返回 []                 │
│   set_variables 心跳 + Shell wc -c 验证写盘                      │
│   git add {PEN_PATH} && git commit 锁定                          │
└──────────────────────────────────────────────────────────────────┘
```

## Step 0 的细节（**不可跳过**，否则可能整轮报废）

> **触发动机**：round-202604281540 的实测——上一轮 phase-verify 跑了 26 次 export（22 张 8436B 腐化）后，本轮第一次 `batch_design` 就直接命中"新 frame 不入渲染队列"状态。子代理建 P002-default-v2 + 最小化 test 都返回 8440B 全白，但旧 mZMDV 仍正常——说明长 session 累积污染了 Pencil 渲染 worker。

### 0.1 Sanity check（首次 batch_design 前必跑）

```javascript
// 在画布空白区建 200×100 测试 frame
spot = find_empty_space_on_canvas({direction:"right", width:240, height:140, padding:60})
test = I("", { name:"Test/Sanity", type:"frame", x:spot.x, y:spot.y, width:200, height:100, fill:"#1A1F33", clip:true, layout:"none" })
I(test, { name:"Element/Label", type:"text", content:"OK", x:80, y:40, fontSize:18, fontWeight:"700", fill:"#FFFFFF" })
```

```javascript
export_nodes([test], format:"png", outputDir:本轮目录)
// Read 该 png 后看文件大小
```

| png 大小 | 含义 | 处置 |
|---|---|---|
| ≥ 5 KB（含 "OK" 字样） | 渲染管线健康 | D(test) 清理 → 进 Step 1/2/3 |
| ≈ 8 440 B（仅空白 RGBA） | **MCP 渲染管线已损坏**（长 session 累积或上一轮腐化污染） | D(test) 清理 → **ABORT 本轮**，给编排者返回需重启 Pencil 的信号 |
| 失败/异常 | MCP 服务异常 | ABORT，建议重启 |

### 0.2 ABORT 的安全协议

子代理检测到 Step 0 失败时：

1. **不要继续 Step 3**——任何新建 v2 frame 都会变成 8440B 死节点，浪费 batch 配额且污染 .pen
2. `D(test)` 清理 sanity 节点
3. `set_variables({"marker/restore-aborted-at": {type:"string", value:"<ISO>"}, "marker/restore-aborted-reason": {type:"string", value:"mcp-render-pipeline-broken-sanity-failed"}})` 写入 abort 标记
4. 写 `restore-report.md`，状态 `ABORTED`，列出所有计划帧、源稿目检结果（让重启后续跑可直接接力）
5. 退出，返回中文摘要含"需重启 Pencil 后跑 sanity 再续"

### 0.3 用户重启后的续跑路径

编排者收到 ABORTED 信号 → 提示用户：

1. 关闭当前 IDE / 重启 Pencil 客户端
2. 重新打开 .pen 文件
3. 重跑同一个 round（或新建 round-{ts+1}）的 phase-restore，子代理在 Step 0 重做 sanity——通常 fresh session 第一次 sanity 必过
4. 沿用之前已落盘的 `restore-{frame_id}.md` plan，无需重新分析源稿

### 0.4 触发条件经验值

实测下列情况后 strongly 建议跑 Step 0：

- 同一 Pencil session 已发出 ≥ 20 次 `export_nodes` / `get_screenshot`
- 上一轮 phase-verify 报告 ≥ 30% 帧渲染腐化
- session 已持续 ≥ 2 小时
- 上一次 `batch_design` 报错或部分失败

## 编排者职责（不动手）

- 调用 `Task` 工具，`subagent_type="UI Designer"`，prompt 严格使用下方模板
- 不读 .pen；不调任何 Pencil MCP；只把规范文件路径与目标 frame 列表告诉子代理
- 收回 `restore-{frame_id}.md` + `restore-report.md` 后展示给用户

## 子代理 prompt 模板

```
你是 UI Designer 子代理，本任务是按设计截图对若干 frame 做精细视觉还原。

# 不可违反的硬约束

1. .pen 加密，禁止 Read/Grep；探查必须用 Pencil MCP。
2. 单次 batch_design ≤ 25 ops。
3. **必读三大陷阱 + Step 0 sanity**（见 phase-restore.md "三大已知陷阱"段与 "Step 0" 段）：
   A. 旧 frame batch_design 失败后会渲染腐化 → 必走 v2 重建路径
   B. 顶层 frame.fill 必须是非白色，否则 export_nodes 全白
   C. 视觉验证用 export_nodes，不用 get_screenshot（缓存不可靠）
   D. **首次 batch_design 前强制跑 Step 0 sanity check**——长 session 累积可能让"新 frame 不入渲染队列"，sanity 失败时立即 ABORT 让用户重启 Pencil
4. 每个 v2 frame 完成后，必须 snapshot_layout({problemsOnly:true}) 返回 [] 才算 pass。
5. 每完成 1 frame 必须 set_variables 心跳 + Shell wc -c 验证写盘增长 ≥ 5KB。
6. 严禁修改 prd-v3/screenshot/、prd-v3/designs/raw/（设计师权威源）。

# 输入

- 本轮目录：{ROUND_DIR}
- 目标 frame 列表：{TARGET_FRAMES}
- 截图目录：{SCREENSHOT_DIR}
- 源稿命名：prd-v3/designs/raw/{frame_id}.png（若不存在，跑 Step 1）
- 当前 .pen：{PEN_PATH}
- frame 清单：{ROUND_DIR}/frame-manifest.json
- 既有 analysis：{ROUND_DIR}/analysis/{frame_id}.md（参考用，不强制对齐）

# 执行流程

## Step 0：MCP 渲染管线 sanity check（首次 batch_design 前必跑）

按 phase-restore.md "Step 0 的细节"段执行：建 200×100 dark frame + "OK" text → export_nodes → 看 png 大小。

| png 大小 | 处置 |
|---|---|
| ≥ 5 KB | D(test) 清理 → 进 Step 1/2/3 |
| ≈ 8 440 B 全白 | D(test) 清理 → set_variables 写 abort marker → 写 ABORTED 状态的 restore-report.md → 退出（编排者会让用户重启 Pencil 后重跑） |

## Step 1：截图映射（仅当 screenshot/ 下截图未对应 frame_id）

跳过条件：所有 TARGET_FRAMES 都已在 prd-v3/designs/raw/ 有同名 png。

否则：

1. Glob `{SCREENSHOT_DIR}/*.{jpg,png,webp}` 列所有截图
2. 去重（如 `xxx.jpg` 与 `xxx(1).jpg` 是重复，跳后者）
3. 对每张截图：用 Read 工具读图（Read 支持图像）→ 看图识别主体 / 关键文案 / 主色 / 核心组件
4. 与 frame-manifest.json 中各 frame 的 description / state_note 比对
5. 输出 `{ROUND_DIR}/screenshot-mapping.json`：

   ```json
   {
     "scanned_at": "ISO8601",
     "stats": {"total_files": N, "unique_files": N', "mapped": M, "out_of_scope": K},
     "items": [
       {
         "src": "<原始文件名>",
         "frame_id": "P005-fragment | null",
         "confidence": "high | medium | low",
         "key_evidence": "≥ 3 个观察点（文案/主色/组件）",
         "proposed_filename": "{frame_id}.png | null",
         "notes": "歧义说明"
       }
     ]
   }
   ```

6. 不自动复制改名——返回给编排者请用户确认后再 cp/mv。

## Step 2：单 frame 视觉对比（每个 TARGET_FRAMES 都跑）

对每个 frame_id：

1. Read `prd-v3/designs/raw/{frame_id}.png`（源稿）
2. `export_nodes({nodeIds:[<frameId>], format:"png", outputDir:{ROUND_DIR}})` 拿当前 .pen 渲染
3. Read 当前渲染图
4. `batch_get([<frameId>])` 拿当前节点结构（id/x/y/w/h/fill/content）
5. 写 `{ROUND_DIR}/restore-{frame_id}.md`，必须含：

   ```markdown
   # Restore Plan · {frame_id}

   ## 0. 整体结构差异（最重要）
   | 维度 | 设计稿 | 当前 .pen | 差距 |
   |...|

   ## 1. 元素级差异表
   ### 1.1 容器调整
   ### 1.2 多余节点（删除）
   ### 1.3 文本/内容差异
   ### 1.4 缺失元素（新增）

   ## 2. 操作汇总（执行顺序，按 batch 拆分，每批 ≤ 25 ops）
   batch 1: ...
   batch 2: ...

   ## 3. 验证策略（每批后跑什么）

   ## 4. 待用户裁定的歧义点（结构性大改或视觉风格分歧）
   ```

6. 必要时（结构性大改）通过编排者向用户 AskQuestion 确认。

## Step 3：v2 重建下发（默认推荐路径）

> 即使当前 frame 看起来"只缺一两个元素"，也优先 v2 重建——已知 frame 一旦腐化无法恢复。

对每个 frame_id：

### 3.1 找空地建 v2 frame

```javascript
spot = find_empty_space_on_canvas({direction:"right", width:400, height:850, padding:60})
v2 = I("", {
  name: "Frame/{frame_id}-v2",
  type: "frame",
  x: spot.x, y: spot.y,
  width: 375, height: 812,    // 标准移动端尺寸；按场景调
  fill: "$color/bg/card",      // ← 关键：非白 fill，避免陷阱 B
  clip: true,
  layout: "none"
})
```

### 3.2 一次性 batch_design 下发完整结构

按 restore-{frame_id}.md 的"操作汇总"逐批下发。每批后：

1. `export_nodes([<v2Id>], format:"png", outputDir:{ROUND_DIR})`
2. Read export 出的 png 与源稿目检
3. `snapshot_layout({parentId:<v2Id>, problemsOnly:true})` 必须 `[]`
4. set_variables 打心跳 + Shell wc -c 验证字节增长

如果某批后发现 v2 也开始不渲染新增 children → **当前会话已损坏**，停下来报告 BLOCKED，不要继续。建议用户重启 Pencil 进程后重跑。

### 3.3 与设计稿收敛

视觉差异收敛阈值：
- 核心结构（容器形态 + 主标题 + 主按钮）：100% 必须对齐
- 文案：100% 一字不差对齐
- 颜色：≤ 5 个 token 之差（用 set_variables 调整全局，不一个个改节点）
- 间距 / 字号微调：肉眼可接受范围内不强求

### 3.4 替换旧 frame

```javascript
// 拿到旧 frame 坐标
old = batch_get([<frame_id>]).0
oldX = old.x; oldY = old.y

D(<oldFrameId>)
U(<v2Id>, {name: "Frame/{frame_id}", x: oldX, y: oldY})
```

### 3.5 验证 + commit

1. `snapshot_layout({parentId:<v2Id>, problemsOnly:true})` 必须 `[]`
2. `export_nodes([<v2Id>])` 最终视觉证据
3. `set_variables({"marker/restore-{frame_id}-at": {type:"string", value:"<ISO>"}})` 写盘心跳
4. Shell `wc -c {PEN_PATH}` 记录最终大小
5. **不要自己跑 git commit**——把锁定职责交给编排者

## Step 4：写本轮报告

写入 `{ROUND_DIR}/restore-report.md`：

```markdown
# Restore Report · round-{ts}

## 处理 frame 列表
| frame_id | 源稿 | 策略 | 视觉还原度 | snapshot_layout | 备注 |
|---|---|---|---|---|---|
| P005-fragment | screenshot/_37 | v2-rebuild | 100% | [] | 制瓷工艺信息卡 + 11 进度点 |
| P002-default  | screenshot/_48 | v2-rebuild | 95% | [] | 步骤图标位置略偏 |

## 写盘心跳
| 时点 | 操作 | wc -c | delta |
|---|---|---|---|

## 已知问题与跟进
- 若有 BLOCKED 帧（v2 也腐化），列出 frame_id 并建议用户重启 Pencil
```

# 完成条件

- 所有 TARGET_FRAMES 都已 v2 重建并完成替换
- 所有 v2 frame 的 snapshot_layout 返回 []
- restore-{frame_id}.md 与 restore-report.md 已落盘
- 退出时只返回 ≤ 100 字中文摘要：处理 frame 数 / 还原度均值 / BLOCKED 数 / wc -c 增量
```

## 编排者收尾

子代理结束后：

1. 检查 `{ROUND_DIR}/restore-report.md` 是否存在
2. **Shell `git add {PEN_PATH} ai-docs/{...}/restore-* && git commit`** 锁定二进制基线
   - commit message：`chore(design): restore {frame_ids} 视觉还原（{还原度}%）`
3. 若有 BLOCKED frame：向用户报告并建议重启 Pencil 后再跑一次
4. 展示最终 export 截图与源稿截图的 side-by-side 给用户

## 与其它 phase 的关系

```
phase-pen-build  →  全量构建（首次或大规模重建）
phase-verify     →  发现 fail 帧
       │
       ↓
phase-restore    →  对 fail 帧做精细化还原（v2 重建路径）
       │
       ↓
phase-verify     →  收敛验证
```

## 不做的事

- ❌ 不动 prd-v3/pages/ 与 designs/extracted/（这些归 prd-format-v3）
- ❌ 不在腐化 frame 上反复修补（必走 v2 重建）
- ❌ 不用 get_screenshot 做最终验证（用 export_nodes）
- ❌ 不在子代理内 git commit（编排者做，避免子代理触碰 git config）
