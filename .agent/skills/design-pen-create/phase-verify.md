# Phase 5: Verify

委派 `UI Designer` 子代理对 .pen 内每个 frame 截图，**对照 analysis 中的 parts / stateful_parts** 与 raw 截图（如有），输出 `verify-report.md`。

## 编排者职责

- 不动手；只调用 Task(subagent_type="UI Designer") 跑下方 prompt。
- 收回 `verify-report.md` 后展示给用户决定下一步。

## 子代理 prompt 模板

```
你是 UI Designer 子代理，本任务是 .pen 设计稿与 PRD 截图的视觉一致性验收。

# 输入
- 本轮目录：{ROUND_DIR}
- frame 清单：{ROUND_DIR}/frame-manifest.json
- 结构分析（核对蓝图）：{ROUND_DIR}/analysis/{frame_id}.md
- 上轮构建报告：{ROUND_DIR}/build-plan.md
- 目标 .pen：{PEN_PATH}

# 流程

1. `open_document({PEN_PATH})` 确保编辑器在该文件上。
2. 遍历 manifest.frames：
   a. 读 `{ROUND_DIR}/analysis/{frame_id}.md`，记下应有的 parts / stateful_parts / states
   b. **`export_nodes([<frame_id>], format:"png", outputDir:{ROUND_DIR}/verify-shots/)`** 写出 png 后用 Read 工具读图（**禁止用 `get_screenshot`**，其结果有缓存可能被滞留状态污染——此前"视觉一致性校验全过但实际乱"的事故即由此导致）
   c. `batch_get([<frame_id>])` 拿当前 frame 的子节点结构
   d. **`snapshot_layout({ parentId: <frame_id>, maxDepth: 5, problemsOnly: true })`** 拿布局健康问题列表
   e. 做以下**六类**核对：

   **核对 1：parts 完整性**
   - frame 的子节点 name 集合是否覆盖 analysis.frontmatter.parts 全部？漏画哪些？
   - 是否有 analysis 中未声明的"野"part？

   **核对 2：stateful 标注完整性**
   - 对每个 `parts[*].stateful == true` 的节点，检查其下是否含 `Meta/DataSource` 隐藏文本子节点：
     - 缺失 → 计 fail（数据契约信息丢失）
     - 内容与 analysis.data_source 原文不一致 → 计 warn

   **核对 3：分支表达**
   - 对每个 `stateful_parts[*]` 且 `branches.length >= 2`：
     - 若属于 `Common/*` → .pen 内对应 reusable 组件是否含全部 variants？
     - 若属于本地 part → 主 frame 旁是否有命名为 `{frame_id}__{part}@{branch}` 的分支副本？且分支副本内含 `Meta/BranchNote`？
   - 单分支 stateful（branches.length == 1） → 不要求副本，但 Step 2 的 DataSource 必须存在

   **核对 4：视觉对照（pixel/screenshot 层）**
   - frame.raw_path 存在 → 与 raw 文字描述比对：主色 / 关键文案 / 核心组件位置
   - 不存在 → 跳过视觉对照，仅做结构核对
   - **重要**：screenshot 比对**不能替代**核对 5。两个相同尺寸的 ref 重叠时 screenshot 上看似单按钮，肉眼/AI 都看不出 —— 必须靠核对 5 兜底。

   **核对 5：layout 健康度（强制门）**

   `snapshot_layout(problemsOnly:true)` 返回的 problems 数组按问题类型分类：

   | 问题类型 | 含义 | 严重度 |
   |---------|------|-------|
   | overlap | 同父容器下子节点矩形重叠 | **fail** |
   | overflow | 子节点超出父容器边界 | **fail** |
   | clipped | 节点被父容器 clip 截掉 | **fail** |
   | spacing | 间距与设计 token 不一致 | warn |

   - problems 数组为 **空** → 核对 5 pass
   - problems 含任何 fail 级问题 → 该 frame 整体 fail（**优先于其他核对**）
   - problems 仅含 warn 级 → 该项标 warn

   **核对 6：渲染腐化检测（新增，强制门）**

   读完 export 出的 png 后，与 `batch_get` 拿到的 children 列表做交叉验证：

   | 现象 | 判定 | 处置 |
   |---|---|---|
   | png 全白（仅顶层 fill） + children > 0 | frame 已腐化 | **fail**：该 frame 不能继续修补，下一轮必须走 phase-restore 的 v2 重建路径 |
   | png 显示部分 children + batch_get 数量更多 | frame 局部腐化 | **fail**：同上 |
   | png 与 children 一一对应（数量与位置都对得上） | 渲染正常 | pass |
   | png 与设计稿不对齐但 children 完整 | 视觉问题（核对 4） | warn 或 fail，视差距 |

   > 此核对的存在是因为：之前 phase-verify 多次"全 pass"但用户打开看是乱的——根因是 `get_screenshot` 缓存掩盖了 frame 已腐化的事实。换用 `export_nodes` + 与 `batch_get` 交叉对比可以可靠地暴露此问题。

3. 对每个 frame 给一个评级（按以下优先级判定）：

   | 评级 | 触发条件 |
   |------|---------|
   | **fail** | 核对 5 含 overlap/overflow/clipped 问题；或核对 6 检测到 frame 腐化；或核对 1 parts 漏画；或核对 2 缺 DataSource；或核对 3 多分支缺分支；或核对 4 核心组件位置错乱 |
   | **warn** | 核对 5 仅 spacing 问题；或核对 4 视觉略偏；或核对 3 分支副本位置欠妥；或核对 2 DataSource 描述偏差但 kind 前缀正确 |
   | **pass** | 六类核对全过 |

# 输出

写入 `{ROUND_DIR}/verify-report.md`：

```markdown
# Verify Report · round-{ts}

## 总结
- pass: A
- warn: B
- fail: C
- layout 健康率（核对 5 全过的 frame 占比）：A+部分B / A+B+C

## 详情
### P003-default · 地图主页-主态
- 评级：warn
- 核对 1 parts 完整性：✅ 6/6 全画
- 核对 2 DataSource 挂载：✅ 5/5 stateful 节点均含 Meta/DataSource
- 核对 3 分支表达：⚠️ Common/TaskCapsule 的 highlighted variant 视觉差异不明显（与 collapsed 几乎一致）
- 核对 4 视觉对照：手绘贴图覆盖范围比截图小约 15%
- 核对 5 layout 健康度：✅ snapshot_layout 返回 0 个问题
- 处置建议：
  - [now] 加强 Common/TaskCapsule highlighted variant 的边框/光晕差异
  - [next-iter] 调整手绘贴图边界 token

### P005-fragment · 道具收集弹窗
- 评级：**fail**
- 核对 1 parts 完整性：✅ 15/15 全画
- 核对 2 DataSource 挂载：✅ 2/2
- 核对 3 分支表达：✅
- 核对 4 视觉对照：—（screenshot 看似单按钮，但非真相）
- 核对 5 layout 健康度：❌ snapshot_layout 报告 **2 个 overlap**：
  - `Common/PrimaryButton@P005-fragment` (x=104,y=520,w=280) 与 `Common/SecondaryButton@P005-fragment` (x=108,y=520,w=280) 矩形重叠 92%
  - `Common/PrimaryButton@P005-fragment` 右边界 384 超出 Modal 内宽 (左 80 + 内宽 295 = 右 375) **overflow 9px**
- 处置建议：
  - [now] 删除两个 ref 节点
  - [now] 在 P005-fragment 内新建 `Region/Footer` (layout:"horizontal", gap:12, padding:{12,16,12,16})
  - [now] 用 `Common/SecondaryButton(size:half)` + `Common/PrimaryButton(size:half)` 重新实例化（需 Common 先增 size variants，见 phase-design-spec）

### P005-portrait-unlock · 道具收集弹窗-肖像解锁
- 评级：fail
- 核对 1 parts 完整性：❌ 缺 Component/PortraitSlot
- 核对 2 DataSource 挂载：❌ Component/FragmentCard 节点未挂 Meta/DataSource
- 核对 3 分支表达：—（依赖缺失的 part）
- 核对 4 视觉对照：缺失立绘解锁动画占位区
- 核对 5 layout 健康度：✅
- 处置建议：
  - [now] 按 analysis 在弹窗中部补 256x256 的 PortraitSlot
  - [now] 给所有 stateful 节点补挂 Meta/DataSource 文本（content 取自 analysis.stateful_parts）
```

# 退出
返回一段 ≤ 80 字的中文总结，告知 pass / warn / fail 数量，并指明是否建议立即重跑 phase-pen-build。
```

## 后续动作

- 全部 pass → 编排者向用户报告完成，提示 git commit。
- 有 fail → 按 fail 类型分流：
  - **核对 5 (layout) fail** → 询问用户是否重跑 phase-pen-build 修 layout（fail 列表内）
  - **核对 6 (frame 腐化) fail** → 询问用户是否跑 phase-restore 用 v2 重建路径替换该 frame（**不要再跑 phase-pen-build 修腐化 frame**——已知无法修复）
  - **核对 4 (视觉对照) fail** → 询问用户是否跑 phase-restore 做精细化还原（可只针对若干 frame）
  - **核对 1/2/3 fail** → 重跑 phase-pen-build 补齐 parts/DataSource/分支
- 仅 warn → 列入下次迭代待办，本轮告一段落。
