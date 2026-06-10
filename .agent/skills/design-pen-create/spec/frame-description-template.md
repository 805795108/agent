# 页面说明模板（不变契约）

> 用途：每个 frame 顶部第一个子节点 `Meta/Description` 的内容来源；同时也是 `analysis/{frame_id}.md` 中「page detail」prose 的渲染规则。  
> 谁写：`phase-analyze` 的 UI Designer 子代理；UI Designer 在 phase-pen-build 时直接复制使用。

## 设计原则

> **frame 内部"有什么 part / 哪些 part 的内容或样式来自外部 / 各自有哪些可能的呈现"才是真正指导建模的信息。**  
> 至于这个 frame 从哪儿来、跳哪儿去、关联哪些模块，对 .pen 里画什么不重要——这些信息归 prd-v3/pages 的 frontmatter，不在视觉稿里重复。

## stateful 的定义

> **stateful = 该 part 的展示内容或样式不是静态写死的，需要通过后端数据 / 客户端计算 / 用户交互的运行时结果获取。**

判定结果决定该 part 是否需要在 .pen 内显式表达多种「呈现分支」并标出数据源。

### 数据来源四类（`data_source` 标签）

| 标签 | 含义 | 例 |
|------|------|----|
| `[backend]` | 内容/样式来自后端接口 | 用户头像、任务进度、章节列表、贴图覆盖边长 |
| `[client]` | 内容/样式来自客户端运行时计算 | GPS 距离、定时器、滚动位置、动画时序 |
| `[interaction]` | 内容/样式由用户即时操作切换 | 折叠/展开、点击切换 tab、按钮按下态 |
| `[mixed]` | 综合上述多种来源 | 任务胶囊（后端章节 + 客户端高亮 + 用户展开） |

### stateful vs 非 stateful 例子

| Part | 是否 stateful | 原因 |
|------|---------------|------|
| `Element/CloseIcon` | ❌ | 形态固定，无数据驱动 |
| `Element/Title`（页面静态标题） | ❌ | 文案写死 |
| `Element/UserAvatar` | ✅ `[backend]` | 头像来自后端 |
| `Region/Background`（地图 + 手绘贴图） | ✅ `[backend]` | 贴图 URL 与覆盖边长来自后台 |
| `Component/POIMarker` | ✅ `[backend]` | 标记的解锁/收集态来自任务接口 |
| `Common/TaskCapsule` | ✅ `[mixed]` | 章节来自后端 + 当前高亮来自客户端 + 展开/收起来自用户 |
| `Common/CharacterBubble` | ✅ `[client]` | 由 GPS 感应触发后定时器隐藏 |
| `Element/PrimaryButton`（仅静态主按钮） | ❌ | 文案 + 样式写死 |
| `Element/PrimaryButton`（受 disabled 控制） | ✅ `[interaction]` 或 `[client]` | 状态由其他逻辑/用户操作改变 |

> 提示：当 part 既有静态部分又有动态部分时，看「**主要承载的内容/样式**」是否依赖外部；只要主体动态就是 stateful。

## 模板

```
[FRAME] {frame_id} · {frame_name}
[摘要] {one_line_purpose}

[Parts]
- {LayerType}/{Name}
  · 用途：{purpose}
  · 是否有状态：是 | 否
- ...

[Stateful Parts]
- {LayerType}/{Name}
  · 数据源：{[backend]/[client]/[interaction]/[mixed]} {数据源自由描述}
  · 呈现分支：{branch_a} | {branch_b} | {branch_c}
  · {branch_a}：{对应数据/计算/交互的取值或条件 + 视觉差异}
  · {branch_b}：...
  · {branch_c}：...
- ...
```

> 「呈现分支」（`branches`）替代了原先模糊的「states」，强调它对应的是**数据/计算/交互的可枚举结果**。

## 字段映射

| 模板字段 | 数据来源 |
|----------|----------|
| `frame_id` | `extracted/{frame_id}.md` frontmatter |
| `frame_name` | 同上 `name` 字段 |
| `one_line_purpose` | `extracted/{frame_id}.md` 的 `description` 或 `pages/P***.md` prose 首句 |
| `Parts` | phase-analyze 子代理基于 page prose + raw 截图分析得出 |
| `Stateful Parts` | 同上，对每个 stateful part 列出数据源 + 呈现分支 |

## 命名要求（与 `naming-convention.md` 一致）

- 每个 Part 名字必须是 `{LayerType}/{PascalName}` 形式
  - LayerType ∈ `Region` / `Component` / `Common` / `Element`
  - PascalName 必须**业务语义化**

## 呈现分支命名

- 小写 kebab-case，互斥可枚举
- 名字描述**最终用户能感知的差异**，而非实现细节：
  - ✅ `loading` / `empty` / `error` / `unlocked` / `locked` / `collected` / `collapsed` / `expanded`
  - ❌ `state2` / `apiPending` / `tempVar`
- 推荐通用分支名集合（按类别）：
  - 数据加载类：`loading` / `loaded` / `empty` / `error` / `denied`
  - 解锁/进度类：`locked` / `unlocked` / `in-progress` / `completed` / `collected`
  - 折叠/展开类：`collapsed` / `expanded` / `highlighted`
  - 显隐类：`hidden` / `visible` / `talking` / `appearing` / `settled`
- 没有合适的内置词时按业务语义命名（如 `multi-character` / `single-character`）

## 示例 1：P003-default · 地图主页-主态

```
[FRAME] P003-default · 地图主页-主态
[摘要] 主玩法承载页：底层微信地图 + 中间手绘贴图 + 顶层任务胶囊 / 点位 / 感应反馈

[Parts]
- Region/Background
  · 用途：底层微信地图 + 中间手绘贴图（覆盖边长来自后台，随缩放等比缩放）
  · 是否有状态：是
- Region/POIMarkerLayer
  · 用途：顶层景点点位与碎片标记的承载层
  · 是否有状态：否（容器本身固定，每个 marker 自己有状态）
- Component/POIMarker
  · 用途：地图上的单个景点 / 碎片标记
  · 是否有状态：是
- Common/TaskCapsule
  · 用途：常驻顶部胶囊任务条 + 章节 chip 横向滚动
  · 是否有状态：是
- Common/CharacterBubble
  · 用途：当前激活瓷灵的气泡台词
  · 是否有状态：是
- Region/Overlay
  · 用途：感应反馈光晕 / 引导聚光灯
  · 是否有状态：是

[Stateful Parts]
- Region/Background
  · 数据源：[backend] 旅游区配置接口（手绘贴图 URL + 覆盖经纬度边长）
  · 呈现分支：loaded | loading
  · loaded：贴图加载完成，正常叠加在微信地图上
  · loading：贴图未到，仅微信地图底图（短暂出现，无 spinner）

- Component/POIMarker
  · 数据源：[backend] 任务进度接口的 marker 状态字段
  · 呈现分支：unlocked | locked | collected
  · unlocked：高饱和图标，可点开 P006 弹窗
  · locked：灰阶图标，点击拦截
  · collected：带勾选印章的图标

- Common/TaskCapsule
  · 数据源：[mixed] 后端章节列表 + 客户端当前章节高亮 + 用户点击展开
  · 呈现分支：collapsed | expanded | highlighted
  · collapsed：默认胶囊态，仅显示当前章节名 + 进度（数据：当前章节）
  · expanded：用户点击 → 章节 chip 横向滚动条（数据：完整章节列表）
  · highlighted：客户端感应触发整体高亮 1.2s 后回 collapsed

- Common/CharacterBubble
  · 数据源：[client] GPS 感应触发 + 定时器隐藏
  · 呈现分支：hidden | talking
  · hidden：默认无气泡
  · talking：随感应反馈出现，3s 定时器到期渐隐

- Region/Overlay
  · 数据源：[mixed] 客户端 GPS 触发 sensing + 首次进入触发 spotlight
  · 呈现分支：none | sensing | spotlight
  · none：默认无叠加
  · sensing：全屏径向光晕（GPS 进入感应距离触发）
  · spotlight：首次进入引导，圆形挖孔聚光灯指向 task-capsule
```

## 示例 2：P005-fragment · 道具收集弹窗-碎片阶段

```
[FRAME] P005-fragment · 道具收集弹窗-碎片阶段
[摘要] 走进收集距离自动弹出，展示拾取的碎片卡

[Parts]
- Region/Background
  · 用途：半透明遮罩
  · 是否有状态：否
- Component/FragmentCard
  · 用途：弹窗主体卡片，展示碎片插画 + 名称 + 简介
  · 是否有状态：是
- Element/PrimaryButton
  · 用途：底部「继续」按钮
  · 是否有状态：是

[Stateful Parts]
- Component/FragmentCard
  · 数据源：[backend] 碎片图鉴接口（插画 URL + 名称 + 简介）+ [client] 入场动画时序
  · 呈现分支：appearing | settled
  · appearing：从底部上升 + 缩放入场动画（动画进行中）
  · settled：动画结束稳定居中，文案与插画完成绘制

- Element/PrimaryButton
  · 数据源：[interaction] 与 FragmentCard 动画状态联动
  · 呈现分支：disabled | enabled
  · disabled：FragmentCard 在 appearing 时按钮置灰
  · enabled：FragmentCard 进入 settled 后变亮可点
```

## 示例 3：raw 缺失的 pending frame

仍要尽可能写出 parts、stateful 标记和数据源初稿（基于 page prose 推断），并在每条记录后注明 `（待截图确认）`：

```
[FRAME] P008-default · 彩蛋发现弹层-主态
[摘要] 首次收集且后台已配寻宠时延迟 350ms 弹出的发现弹层

[Parts]
- Region/Background：半透明遮罩（待截图确认）
- Component/PetEggCard：发现弹层主卡（待截图确认）
- Element/PrimaryButton：「去找」主按钮（待截图确认）
- Element/SecondaryButton：「稍后」次按钮（待截图确认）

[Stateful Parts]
- Component/PetEggCard
  · 数据源：[backend] 寻宠配置接口（彩蛋图 + 文案 + 倒计时秒数）
  · 呈现分支：counting | timeout
  · counting：进度条滚动倒计时
  · timeout：倒计时归零自动跳 P003

[备注] 设计稿待补，本 frame 为结构占位
```

## 渲染到 .pen 的视觉参数

写入 `Meta/Description` 文本节点：

```javascript
{
  type: "text",
  name: "Meta/Description",
  content: "<上方模板渲染结果>",
  fontSize: 12,
  fill: "var(color/text/disabled)",
  visible: false
}
```

> 设计师在 Pencil 内显示隐藏图层即可看到本 frame 由哪些 part 组成、哪些 part 依赖外部数据/计算、对应有哪些呈现分支，方便和后端/客户端开发对齐数据契约。
