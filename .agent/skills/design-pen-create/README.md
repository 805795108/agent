# design-pen-create

从 PRD v3 一键生成 / 刷新 `prd-v3/designs/design.pen`。

## 一句话

> 先把每个 frame 拆成有名字的 part 和有定义的 state（page detail），再把它们落到 .pen 的图层与变体里——跨页通用的零件抽成 `Common/*`，能还原截图的就还原。

## 文件索引

| 文件 | 角色 |
|------|------|
| `SKILL.md` | 主入口、阶段编排、17 条硬约束 |
| `phase-collect.md` | Step 1：盘点 page / extracted / raw → manifest |
| `phase-analyze.md` | Step 2：**逐 frame 拆 part / 标 stateful / 写 state 含义 → analysis/{frame_id}.md** |
| `phase-design-spec.md` | Step 3：基于 analysis 合成规范 + 通用组件计划 |
| `phase-pen-build.md` | Step 4：UI Designer 子代理按 analysis 通过 Pencil MCP 写 .pen |
| `phase-verify.md` | Step 5：export_nodes 比对 + 结构核对 + 6 类核对（含 frame 腐化检测）+ 出验收报告 |
| `phase-restore.md` | Step 6（可选）：截图驱动单 frame 视觉精修，**v2 重建路径**——为 fail 帧或视觉差距大的 frame 兜底 |
| `spec/naming-convention.md` | 不变契约：节点命名规则 |
| `spec/layer-structure.md` | 不变契约：4 层图层划分 |
| `spec/common-components.md` | 不变契约：通用组件抽取四档决策 + size variants |
| `spec/frame-description-template.md` | 不变契约：page detail 模板（Parts + Stateful Parts） |

## 快速使用

```
1. /start-iteration                        # 若没有活跃迭代
2. /design-pen-create
3. 等 UI Designer 跑完 phase-analyze（产出 analysis/*.md，可抽样审阅）
4. 在「设计规范确认」门控处确认通用组件抽取决策与 promoted 候选
5. 等 UI Designer 子代理跑完 phase-pen-build
6. 看 verify-report.md（parts 完整性 / stateful 表达 / 视觉对照三维），决定是否重跑修复
```

## 与其它技能的关系

```
prd-format-v3   →  写 prd-v3/pages、designs/extracted
                          ↓
                   design-pen-create  →  写 prd-v3/designs/design.pen
                          ↓
                   prd-opt-v3        →  对一致性做语义校验
```

## 不做的事（速查）

- 不写 prd-v3/pages、不动 extracted、不动 raw
- 不在 .pen 内放实现细节（API / 字段 / SQL）
- 不替代设计师的人手精修；只做结构化骨架与还原起点

## 故障速查（Pencil MCP 三大已知陷阱）

| 现象 | 根因 | 处置 |
|---|---|---|
| `export_nodes` 出来全白 / 大片缺失 | 顶层 frame.fill = `#FFFFFF`，children 在白底上肉眼不可辨 | 改顶层 fill 为非白色（约束 #15）。改完前别怀疑 children 没生成 |
| `batch_design` 报告成功 + `batch_get` 能查到节点 + 磁盘文件含 JSON，但 `export_nodes` 不渲染新增 children | 该 frame 历史经历过 batch 失败，状态被永久腐化（reload 也不能恢复） | **禁止**继续修补，转 phase-restore 的 v2 重建：建新 frame → 一次性下发 → 删旧 + 重命名替换（约束 #16） |
| `get_screenshot` 返回旧渲染（`batch_design` 已生效，截图却没变） | get_screenshot 缓存被会话状态污染 | 换用 `export_nodes(...)` 写文件 + Read 读图（约束 #17） |
| `find_empty_space_on_canvas` 报 `padding must be a number` | 该工具的 `padding` 是必传字段 | 显式传 `padding: 60`（或其它整数） |
| 给 frame 加 `borderColor` / `borderWidth` 报错 | Pencil schema 用 `stroke` 而非 border | `stroke: { align:"inside", thickness:1, fill:"$color/border/default" }` |
| `set_variables` 传 `type:"raw"` 报 invalid type | 合法 type 是 `string` / `number` / `color` | 用 `type:"string"` 存时间戳，`type:"number"` 存计数器 |
| **新建任何 frame export 都 8440B 全白**（旧 frame 仍正常） | **MCP 长 session 渲染管线挂死**（实测 ≥ 20 次 export / ≥ 30% 帧腐化 / session > 2h 后高发） | 用户**重启 Pencil**（关闭 IDE → 重启 → 重 open_document）；新 session 第一次 sanity 必过；phase-restore 已在 Step 0 强制跑此 sanity，命中即 ABORT |
