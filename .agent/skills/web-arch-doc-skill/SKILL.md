---
name: web-arch-doc-skill
description: >-
  基于现有项目代码和历史文档，梳理并生成前端项目架构文档体系。产出包括：系统架构
  文档、数据流文档、路由表、各模块功能文档。适用于 mono-repo、多年迭代后台、多包
  H5 等超大仓时必读 references/large-frontend-repo.md（分阶段、入口驱动、SCOPE=module）。
  触发：梳理架构、路由表、数据流、模块文档、项目地图。
license: MIT
metadata:
  author: kker
  version: "1.1"
  created: 2026-04-16
  last_reviewed: 2026-04-16
  review_interval_days: 90
  domain: web
  tags:
    - web
    - architecture
    - documentation
    - dataflow
    - routing
    - module
  dependencies:
    required: []
    optional: []
  inputs:
    SCOPE:
      description: 梳理范围 full（全量）| module（指定模块）
      required: false
      default: "full"
    MODULE_SCOPE:
      description: 指定模块名称或路径（SCOPE=module 时使用）
      required: false
  outputs:
    - description: 系统架构文档
      path: "$DOCS_ARCH_DIR/system-architecture.md"
    - description: 数据流文档
      path: "$DOCS_ARCH_DIR/dataflow.md"
    - description: 路由表文档
      path: "$DOCS_ARCH_DIR/routes.md"
    - description: 模块功能文档
      path: "$DOCS_PAGES_DIR/**/*.md"
---

# Web 前端项目架构文档梳理

## 角色与边界

共用基线：必读 [orchestration-boundary.md](../web-shared-skill/references/orchestration-boundary.md)。

目录变量定义见 [orchestration-boundary.md](../web-shared-skill/references/orchestration-boundary.md) 的「项目目录约定」，项目可通过 [project-dirs.md](../web-shared-skill/references/project-dirs.md) 自定义覆盖。

| 声明项 | 本 skill |
|--------|----------|
| **allowed_paths** | `$DOCS_DIR/**`（仅写入文档，不修改业务代码） |
| **read_paths** | 项目全部源码（只读分析）、`$CONTRACTS_DIR/**`（只读）、`$DEV_CONTEXT_DIR/**`、`$DESIGN_RULES` 所在目录、已有历史文档 |
| **allowed_skills** | 无（本 skill 独立运行） |
| **forbidden_actions** | 共用文档「通用 forbidden_actions」。**另：** 不得修改任何业务代码；不得编造不存在的模块或接口。 |

## 超大型 / 历史遗留仓库（必读）

mono-repo、十年级后台、多包 H5 等活动仓：**不要默认全量深读源码**。先读 [large-frontend-repo.md](references/large-frontend-repo.md)，采用 **分阶段（骨架 → 主航道 → 按模块）**、**入口与路由驱动**、优先 **`SCOPE=module` + `MODULE_SCOPE`**，控制单次会话的读取范围与文档粒度。

## 触发场景

- 用户要求"梳理/整理项目架构"
- 用户要求"生成架构文档"或"输出项目文档体系"
- 用户要求"整理路由表"或"梳理数据流"
- 用户要求"生成各模块的功能文档"
- 新成员入项需要了解项目全貌
- `web-tech-design-skill` 发现缺少架构文档时，引导执行本 skill

## 产出物概览

本 skill 基于项目源码和已有文档，产出以下四类文档：

| 产出物 | 默认路径 | 说明 |
|--------|---------|------|
| 系统架构文档 | `$DOCS_ARCH_DIR/system-architecture.md` | 整体分层、技术栈、核心基础设施 |
| 数据流文档 | `$DOCS_ARCH_DIR/dataflow.md` | 状态管理、API 请求链路、缓存策略 |
| 路由表 | `$DOCS_ARCH_DIR/routes.md` | 路由结构、守卫/中间件、动态路由、布局嵌套 |
| 模块功能文档 | `$DOCS_PAGES_DIR/{module}.md` | 每个模块的职责、组件、状态、接口、交互 |

## 执行步骤

### Step 1：项目扫描与技术栈识别

1. **若判定为超大仓**（多 package、源码体量极大、或用户声明）：按 [large-frontend-repo.md](references/large-frontend-repo.md) 先做 **阶段 A**（拓扑与入口），再决定是否进入全量 Step 2～5；默认与用户确认 **`SCOPE` / `MODULE_SCOPE`**。
2. 读取项目配置文件（`package.json`、`tsconfig.json`、workspace 配置、构建配置等）
3. 识别技术栈：框架（React/Vue/Next/Nuxt 等）、状态管理、请求库、样式方案、路由方案
4. 识别项目目录结构与模块划分方式（mono-repo 以 **包** 为边界）
5. 读取已有历史文档（`$DOCS_DIR/**`），避免重复梳理已有内容

### Step 2：系统架构梳理

分析代码并产出 `$DOCS_ARCH_DIR/system-architecture.md`：

- **技术栈概览**：框架版本、核心依赖、构建工具
- **分层架构**：页面层 / 容器层 / 展示组件层 / Hooks 层 / 数据服务层 / 基础设施层
- **目录结构说明**：各顶层目录的职责与约定
- **核心基础设施**：请求客户端、鉴权、错误处理、国际化、主题/Token、埋点
- **构建与部署**：构建流程、环境变量、部署模式

### Step 3：数据流梳理

分析代码并产出 `$DOCS_ARCH_DIR/dataflow.md`：

- **状态管理方案**：全局状态（Redux/Zustand/Pinia 等）、服务端状态（React Query/SWR 等）、本地状态
- **API 请求链路**：请求客户端封装 → 拦截器 → 错误处理 → 数据转换
- **数据流向图**：`用户操作 → 组件 → Store/Query → API → 响应 → 状态更新 → UI 渲染`
- **缓存策略**：缓存键设计、失效机制、乐观更新模式
- **跨模块通信**：事件总线、Context、共享 Store 等

### Step 4：路由表梳理

分析路由配置并产出 `$DOCS_ARCH_DIR/routes.md`：

- **路由结构表**：`| 路径 | 页面组件 | 布局 | 守卫/中间件 | 说明 |`
- **布局嵌套关系**：层级关系与共享布局
- **动态路由与参数**：参数说明、匹配规则
- **路由守卫/中间件**：鉴权、权限、重定向逻辑
- **代码分割策略**：懒加载边界

### Step 5：模块功能文档

对每个业务模块扫描源码并产出 `$DOCS_PAGES_DIR/{module}.md`：

- **模块概述**：职责边界、所属路由
- **组件清单**：`| 组件 | 类型 | 说明 |`（页面/容器/展示/共享）
- **状态与数据**：该模块使用的 Store/Query、关键状态字段
- **API 依赖**：调用的接口及数据模型
- **关键交互流程**：主路径 + 异常路径的简要说明
- **与其他模块的关系**：依赖与被依赖

### Step 6：一致性校验与输出

1. 检查四类文档之间的交叉引用一致性（模块文档中引用的路由需在路由表中存在等）
2. 标注信息缺失项（代码中存在但无法完全推断的部分标注 `⚠️ 待确认`）
3. 输出产出物清单

## 增量更新

当 `SCOPE=module` 时：
- 仅更新指定模块的 `$DOCS_PAGES_DIR/{module}.md`
- 检查是否需要同步更新路由表和数据流文档中的相关章节
- 已有内容进行增量合并，不覆盖手动维护的注释

## 输出格式

1. **扫描摘要**（技术栈、模块数量、已有文档状态）
2. **产出文档清单**（路径列表）
3. **待确认项**（无法从代码推断的部分）
4. **建议下一步**（如执行 `web-tech-design-skill` 进行新需求技术方案设计）
