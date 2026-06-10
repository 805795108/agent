# PRD：设置面板重构 — 从 Dialog 升级为独立路由页面

## 1. 执行摘要

### 问题陈述

当前 DeerFlow 前端的设置面板以 Dialog 弹窗承载 8 个子页面（账户、外观、通知、记忆、模型、工具、Skills、关于），在 75vh 的模态框内通过 220px 侧边栏 + 内容区布局。存在以下问题：

- **空间受限**：Dialog 本质是浮层，高度固定 75vh，模型配置、Skills 管理等复杂页面内容密集时滚动体验差
- **不可收藏/分享**：设置页无独立 URL，无法直接导航到特定设置（如 `/settings/models`）
- **与 FastGPT 控制台风格不一致**：FastGPT 采用独立路由页面 + 侧边栏导航的经典控制面板布局，DeerFlow 的 Dialog 方案显得"轻量但不够专业"

### 解决方案

将设置从 Dialog 升级为独立的 Next.js App Router 路由页面 `/workspace/settings`，采用 FastGPT 风格的控制面板布局：左侧固定侧边栏 + 右侧内容区，支持子路由直达（`/workspace/settings/models` 等）。

### 成功标准

- [ ] 设置页面视觉风格与 FastGPT 控制台对齐（侧边栏配色、间距、字体层级、卡片样式）
- [ ] 所有 8 个子设置页均可通过独立 URL 直接访问
- [ ] Dialog 模式完全移除，原触发入口（导航菜单、Command Palette）改为路由跳转
- [ ] 页面性能不退化：首次加载 ≤ 500ms，子页面切换 ≤ 100ms
- [ ] 通过 `pnpm lint` + `pnpm typecheck` 零错误

---

## 2. 用户体验与功能

### 用户画像

| 用户 | 场景 | 需求 |
|------|------|------|
| AI 应用开发者 | 配置模型参数、管理 Skills/Tools | 快速定位配置项、即时生效预览 |
| 终端用户 | 调整外观主题、通知偏好 | 直观的开关和选择器 |
| 系统管理员 | 管理账户、查看版本信息 | 清晰的分类导航 |

### 用户故事

**US-001：独立页面访问**
> 作为用户，我想在浏览器地址栏直接输入 `/workspace/settings/models` 来打开模型配置页，以便分享给同事或加入书签。

**验收标准：**
- [ ] `/workspace/settings` 默认显示外观设置页
- [ ] `/workspace/settings/models` 直接打开模型管理页
- [ ] `/workspace/settings/skills` 直接打开 Skills 管理页
- [ ] `/workspace/settings/memory` 直接打开记忆设置页
- [ ] 其他子页面同理（account/appearance/notification/tools/about）
- [ ] URL 参数在侧边栏中正确高亮对应菜单项

**US-002：控制面板布局**
> 作为用户，我想看到和 FastGPT 类似的左侧导航 + 右侧内容区布局，以便在多个设置项之间快速切换。

**验收标准：**
- [ ] 左侧侧边栏固定宽度 240px，标题为"设置"，下方为 8 个导航项
- [ ] 每个导航项包含图标 + 中文标签 + 激活指示条
- [ ] 侧边栏在滚动时保持固定（sticky），可视区域独立滚动
- [ ] 右侧内容区最大宽度 800px，居中显示
- [ ] 在小屏幕（< 768px）下侧边栏收缩为汉堡菜单或顶部 tabs
- [ ] 布局与 FastGPT 控制台的侧边栏配色（背景色、选中态、hover 态）一致

**US-003：导航入口迁移**
> 作为用户，我想从工作区导航菜单和 Command Palette 里打开设置时，不再弹出 Dialog，而是跳转到新的设置页面。

**验收标准：**
- [ ] `WorkspaceNavMenu` 中"设置与更多"菜单项点击后跳转到 `/workspace/settings`
- [ ] `CommandPalette` 中 Setting 指令跳转到 `/workspace/settings`
- [ ] 原有 `SettingsDialog` 组件删除，相关 import 清理干净
- [ ] 设置页左上角有返回工作区的链接（面包屑或返回按钮）

**US-004：子设置页内容迁移**
> 作为开发者，我想把现有 8 个 `*-settings-page.tsx` 组件直接复用到新路由页面中，不改动它们的内部逻辑。

**验收标准：**
- [ ] 8 个子页面组件（AccountSettingsPage、AppearanceSettingsPage 等）不做改动
- [ ] 仅调整其容器布局（从 Dialog 内嵌 → 独立页面内容区）
- [ ] 各子页面的状态管理、API 调用逻辑不受影响

### 非目标

- 不改动任何子设置页面的业务逻辑
- 不新增设置项或修改现有设置项
- 不调整后端 API
- 不动聊天消息区、侧边栏对话列表等其他布局
- 不对标 FastGPT 的 Flow 编辑器、数据集管理等高级功能

---

## 3. 技术规格

### 架构概述

```
路由结构（新增）：
src/app/workspace/settings/
├── layout.tsx                    ← SettingsLayout：侧边栏 + 内容区壳
├── page.tsx                      ← 默认重定向到 /workspace/settings/appearance
└── [section]/
    └── page.tsx                  ← 动态路由，按 section 参数渲染对应子页面

数据流：
URL (section param) → layout.tsx (侧边栏高亮) → page.tsx (加载对应设置页组件)
```

**调用方向**：`SettingsLayout (Server Component) → SettingsSidebar (Client Component) → SettingsPage (Client Component)`。

### 集成点

| 集成 | 说明 |
|------|------|
| 现有组件复用 | `components/workspace/settings/*-settings-page.tsx` 直接导入，不改动 |
| 导航入口 | `workspace-nav-menu.tsx` 中 Settings 菜单项：`useRouter().push('/workspace/settings')` |
| Command Palette | `command-palette.tsx` 中 Setting 指令：同上 |
| 国际化 | 使用现有 `useI18n()`，新增侧边栏标题等文案 |
| UI 组件 | 复用 Shadcn UI 的 Sidebar 相关组件（项目已有 `components/ui/sidebar`） |

### 安全与隐私

- 设置页面需登录态（与现有 Dialog 一致，由 workspace 父路由的鉴权保护）
- 不涉及新数据暴露

---

## 4. 路由与文件变更

### 新增文件

| 文件 | 说明 |
|------|------|
| `src/app/workspace/settings/layout.tsx` | 设置页 Layout：左侧 Sidebar + 右侧 `<main>` 内容区 |
| `src/app/workspace/settings/page.tsx` | 默认页：`redirect('/workspace/settings/appearance')` |
| `src/app/workspace/settings/[section]/page.tsx` | 动态路由，根据 `section` 渲染对应子页面组件 |

### 修改文件

| 文件 | 改动 |
|------|------|
| `components/workspace/workspace-nav-menu.tsx` | 删除 `<SettingsDialog>`，菜单项改为 `router.push('/workspace/settings')` |
| `components/workspace/command-palette.tsx` | 删除 `<SettingsDialog>`，Settings 指令改为路由跳转 |

### 删除文件

| 文件 | 原因 |
|------|------|
| `components/workspace/settings/settings-dialog.tsx` | Dialog 容器不再需要 |
| `components/workspace/settings/index.ts` | 原导出 SettingsDialog，改为从 settings 目录直接导出子页面组件（如需） |

### 保留不动的文件

| 文件 | 原因 |
|------|------|
| `components/workspace/settings/account-settings-page.tsx` | |
| `components/workspace/settings/appearance-settings-page.tsx` | |
| `components/workspace/settings/notification-settings-page.tsx` | |
| `components/workspace/settings/memory-settings-page.tsx` | |
| `components/workspace/settings/model-settings-page.tsx` | |
| `components/workspace/settings/tool-settings-page.tsx` | |
| `components/workspace/settings/skill-settings-page.tsx` | |
| `components/workspace/settings/about-settings-page.tsx` | |
| `components/workspace/settings/settings-section.tsx` | 子页面共用组件 |
| `core/settings/*` | 设置状态管理逻辑 |

---

## 5. UI 规格（FastGPT 对齐点）

### 侧边栏

| 属性 | 规格 |
|------|------|
| 宽度 | 240px（与 FastGPT 控制台一致） |
| 背景 | `bg-muted/50` 或 Shadcn Sidebar 的默认背景 |
| 导航项 | 图标(18px) + 文字(14px, font-medium) |
| 激活态 | 左侧 3px 指示条 + 背景高亮（`bg-accent`） |
| 悬停态 | `bg-accent/50` |
| 间距 | 项内 padding: `py-2 px-3`，项间 gap: `2px` |
| 标题区 | 顶栏：图标 + "设置" + 描述文字 |

### 内容区

| 属性 | 规格 |
|------|------|
| 最大宽度 | 800px，居中（`mx-auto max-w-[800px]`） |
| 内边距 | `p-6 md:p-8` |
| 标题 | 24px font-semibold |
| 卡片 | 使用 Shadcn Card 组件，`shadow-sm` |
| 节间距 | 卡片之间 `space-y-6` |

### 响应式

| 断点 | 行为 |
|------|------|
| ≥ 768px | 侧边栏 + 内容区并排 |
| < 768px | 侧边栏隐藏，顶部显示 section tabs 或 Select 下拉切换 |

### 颜色/主题

- 跟随项目现有 Tailwind CSS 变量主题（`globals.css :root` 中定义）
- 暗色模式自动适配（项目已有 dark mode 支持）
- 不需要新增颜色 token

---

## 6. 风险与路线图

### 分阶段发布

| 阶段 | 内容 | 预估 |
|------|------|------|
| MVP | 路由页面 + 侧边栏 + 8 子页迁移，导航入口改造 | 一次发布 |
| v1.1 | 响应式适配完善、暗色模式细节调优 | 后续迭代 |
| v1.2 | 面包屑导航、页面标题动态更新（`metadata`） | 后续迭代 |

### 技术风险

| 风险 | 影响 | 缓解 |
|------|------|------|
| `[section]` 动态路由的组件映射不健壮 | 输入非预期 section 时报错 | 加 404 fallback，仅允许已知 section 值 |
| Sidebar 组件与 Shadcn Sidebar 行为冲突 | UI 异常 | 使用独立自定义侧边栏实现（不依赖 Shadcn Sidebar context） |
| 子页面组件内部可能依赖 Dialog context | 移出 Dialog 后功能异常 | 逐页测试确认，必要时调整 props |

---

## 7. 验收清单

- [ ] `pnpm typecheck` 零错误
- [ ] `pnpm lint` 零错误
- [ ] 所有 8 个子设置页可从侧边栏切换，内容正确渲染
- [ ] URL 直接访问 `/workspace/settings/{section}` 正确显示对应页面
- [ ] 原 Dialog 触发入口（NavMenu、Command Palette）均跳转到新页面
- [ ] `settings-dialog.tsx` 已删除，无其他文件引用
- [ ] 移动端（<768px）布局不崩
- [ ] 暗色模式切换正常
- [ ] 页面首次加载 Time to Interactive ≤ 500ms
