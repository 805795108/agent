# Web共享技能

<cite>
**本文引用的文件**
- [agent-demo/.agent/skills/smoke-test/SKILL.md](file://agent-demo/.agent/skills/smoke-test/SKILL.md)
- [agent-demo/backend/docs/README.md](file://agent-demo/backend/docs/README.md)
- [agent-demo/frontend/README.md](file://agent-demo/frontend/README.md)
- [agent-demo/services/kb/README.md](file://agent-demo/services/kb/README.md)
- [agent-demo/contracts/subagent_status_contract.json](file://agent-demo/contracts/subagent_status_contract.json)
- [FastGPT-main/document/next.config.ts](file://FastGPT-main/document/next.config.ts)
- [FastGPT-main/packages/global/package.json](file://FastGPT-main/packages/global/package.json)
- [FastGPT-main/packages/service/package.json](file://FastGPT-main/packages/service/package.json)
- [FastGPT-main/packages/web/package.json](file://FastGPT-main/packages/web/package.json)
- [FastGPT-main/projects/marketplace/package.json](file://FastGPT-main/projects/marketplace/package.json)
- [FastGPT-main/projects/volume-manager/package.json](file://FastGPT-main/projects/volume-manager/package.json)
- [FastGPT-main/sdk/storage/package.json](file://FastGPT-main/sdk/storage/package.json)
- [FastGPT-main/sdk/sandbox-adapter/package.json](file://FastGPT-main/sdk/sandbox-adapter/package.json)
- [FastGPT-main/sdk/otel/package.json](file://FastGPT-main/sdk/otel/package.json)
- [FastGPT-main/test/package.json](file://FastGPT-main/test/package.json)
- [FastGPT-main/turbo.json](file://FastGPT-main/turbo.json)
- [FastGPT-main/pnpm-workspace.yaml](file://FastGPT-main/pnpm-workspace.yaml)
- [FastGPT-main/eslint.config.mjs](file://FastGPT-main/eslint.config.mjs)
- [FastGPT-main/tsconfig.json](file://FastGPT-main/tsconfig.json)
- [FastGPT-main/dev.md](file://FastGPT-main/dev.md)
- [FastGPT-main/Makefile](file://FastGPT-main/Makefile)
- [FastGPT-main/deploy/README.md](file://FastGPT-main/deploy/README.md)
- [FastGPT-main/deploy/dev/docker-compose.yml](file://FastGPT-main/deploy/dev/docker-compose.yml)
- [FastGPT-main/deploy/helm/fastgpt/values.yaml](file://FastGPT-main/deploy/helm/fastgpt/values.yaml)
- [FastGPT-main/deploy/templates/docker-compose.dev.yml](file://FastGPT-main/deploy/templates/docker-compose.dev.yml)
- [FastGPT-main/deploy/version/main/README.md](file://FastGPT-main/deploy/version/main/README.md)
- [FastGPT-main/deploy/version/v4.14/README.md](file://FastGPT-main/deploy/version/v4.14/README.md)
- [FastGPT-main/document/package.json](file://FastGPT-main/document/package.json)
- [FastGPT-main/document/source.config.ts](file://FastGPT-main/document/source.config.ts)
- [FastGPT-main/document/cli.json](file://FastGPT-main/document/cli.json)
- [FastGPT-main/document/middleware.ts](file://FastGPT-main/document/middleware.ts)
- [FastGPT-main/document/mdx-components.tsx](file://FastGPT-main/document/mdx-components.tsx)
- [FastGPT-main/document/lib/schema.ts](file://FastGPT-main/document/lib/schema.ts)
- [FastGPT-main/document/lib/tokenizer.ts](file://FastGPT-main/document/lib/tokenizer.ts)
- [FastGPT-main/document/lib/i18n.ts](file://FastGPT-main/document/lib/i18n.ts)
- [FastGPT-main/document/lib/localized-navigation.ts](file://FastGPT-main/document/lib/localized-navigation.ts)
- [FastGPT-main/document/lib/page-tree.ts](file://FastGPT-main/document/lib/page-tree.ts)
- [FastGPT-main/document/lib/merge-refs.ts](file://FastGPT-main/document/lib/merge-refs.ts)
- [FastGPT-main/document/script/generateToc.js](file://FastGPT-main/document/script/generateToc.js)
- [FastGPT-main/document/script/checkDocRefs.js](file://FastGPT-main/document/script/checkDocRefs.js)
- [FastGPT-main/document/script/initDocTime.js](file://FastGPT-main/document/script/initDocTime.js)
- [FastGPT-main/document/script/removeInvalidImg.js](file://FastGPT-main/document/script/removeInvalidImg.js)
- [FastGPT-main/document/content/guide/README.md](file://FastGPT-main/document/content/guide/README.md)
- [FastGPT-main/document/content/openapi/README.md](file://FastGPT-main/document/content/openapi/README.md)
- [FastGPT-main/document/content/self-host/README.md](file://FastGPT-main/document/content/self-host/README.md)
- [FastGPT-main/document/content/faq/README.md](file://FastGPT-main/document/content/faq/README.md)
- [FastGPT-main/document/i18n/en/README.md](file://FastGPT-main/document/i18n/en/README.md)
- [FastGPT-main/document/i18n/zh-CN/README.md](file://FastGPT-main/document/i18n/zh-CN/README.md)
- [FastGPT-main/document/data/doc-last-modified.json](file://FastGPT-main/document/data/doc-last-modified.json)
- [FastGPT-main/document/public/favicon/README.md](file://FastGPT-main/document/public/favicon/README.md)
- [FastGPT-main/document/public/fonts/README.md](file://FastGPT-main/document/public/fonts/README.md)
- [FastGPT-main/document/public/icons/README.md](file://FastGPT-main/document/public/icons/README.md)
- [FastGPT-main/document/public/imgs/README.md](file://FastGPT-main/document/public/imgs/README.md)
- [FastGPT-main/document/components/ui/accordion.tsx](file://FastGPT-main/document/components/ui/accordion.tsx)
- [FastGPT-main/document/components/ui/sideBar.tsx](file://FastGPT-main/document/components/ui/sideBar.tsx)
- [FastGPT-main/document/components/CustomSearchDialog.tsx](file://FastGPT-main/document/components/CustomSearchDialog.tsx)
- [FastGPT-main/document/components/accordion.tsx](file://FastGPT-main/document/components/accordion.tsx)
- [FastGPT-main/document/components/sideBar.tsx](file://FastGPT-main/document/components/sideBar.tsx)
- [FastGPT-main/document/components/sidebarKeepOpen.tsx](file://FastGPT-main/document/components/sidebarKeepOpen.tsx)
- [FastGPT-main/document/components/sidebarScrollFix.tsx](file://FastGPT-main/document/components/sidebarScrollFix.tsx)
- [FastGPT-main/document/app/layout.config.tsx](file://FastGPT-main/document/app/layout.config.tsx)
- [FastGPT-main/document/app/global.css](file://FastGPT-main/document/app/global.css)
- [FastGPT-main/document/app/api/search/README.md](file://FastGPT-main/document/app/api/search/README.md)
- [FastGPT-main/document/app/robots.txt/README.md](file://FastGPT-main/document/app/robots.txt/README.md)
- [FastGPT-main/document/app/sitemap.xml/README.md](file://FastGPT-main/document/app/sitemap.xml/README.md)
- [FastGPT-main/document/app/static.json/README.md](file://FastGPT-main/document/app/static.json/README.md)
- [FastGPT-main/document/lib/cn.ts](file://FastGPT-main/document/lib/cn.ts)
- [FastGPT-main/document/lib/source.ts](file://FastGPT-main/document/lib/source.ts)
- [FastGPT-main/document/lib/merge-refs.ts](file://FastGPT-main/document/lib/merge-refs.ts)
- [FastGPT-main/document/lib/page-tree.ts](file://FastGPT-main/document/lib/page-tree.ts)
- [FastGPT-main/document/lib/schema.ts](file://FastGPT-main/document/lib/schema.ts)
- [FastGPT-main/document/lib/tokenizer.ts](file://FastGPT-main/document/lib/tokenizer.ts)
- [FastGPT-main/document/lib/i18n.ts](file://FastGPT-main/document/lib/i18n.ts)
- [FastGPT-main/document/lib/localized-navigation.ts](file://FastGPT-main/document/lib/localized-navigation.ts)
- [FastGPT-main/document/lib/merge-refs.ts](file://FastGPT-main/document/lib/merge-refs.ts)
- [FastGPT-main/document/lib/page-tree.ts](file://FastGPT-main/document/lib/page-tree.ts)
- [FastGPT-main/document/lib/schema.ts](file://FastGPT-main/document/lib/schema.ts)
- [FastGPT-main/document/lib/tokenizer.ts](file://FastGPT-main/document/lib/tokenizer.ts)
- [FastGPT-main/document/lib/i18n.ts](file://FastGPT-main/document/lib/i18n.ts)
- [FastGPT-main/document/lib/localized-navigation.ts](file://FastGPT-main/document/lib/localized-navigation.ts)
- [FastGPT-main/document/lib/merge-refs.ts](file://FastGPT-main/document/lib/merge-refs.ts)
- [FastGPT-main/document/lib/page-tree.ts](file://FastGPT-main/document/lib/page-tree.ts)
- [FastGPT-main/document/lib/schema.ts](file://FastGPT-main/document/lib/schema.ts)
- [FastGPT-main/document/lib/tokenizer.ts](file://FastGPT-main/document/lib/tokenizer.ts)
- [FastGPT-main/document/lib/i18n.ts](file://FastGPT-main/document/lib/i18n.ts)
- [FastGPT-main/document/lib/localized-navigation.ts](file://FastGPT-main/document/lib/localized-navigation.ts)
- [FastGPT-main/document/lib/merge-refs.ts](file://FastGPT-main/document/lib/merge-refs.ts)
- [FastGPT-main/document/lib/page-tree.ts](file://FastGPT-main/document/lib/page-tree.ts)
- [FastGPT-main/document/lib/schema.ts](file://FastGPT-main/document/lib/schema.ts)
- [FastGPT-main/document/lib/tokenizer.ts](file://FastGPT-main/document/lib/tokenizer.ts)
- [FastGPT-main/document/lib/i18n.ts](file://FastGPT-main/document/lib/i18n.ts)
- [FastGPT-main/document/lib/localized-navigation.ts](file://FastGPT-main/document/lib/localized-navigation.ts)
- [FastGPT-main/document/lib/merge-refs.ts](file://FastGPT-main/document/lib/merge-refs.ts)
- [FastGPT-main/document/lib/page-tree.ts](file://FastGPT-main/document/lib/page-tree.ts)
- [FastGPT-main/document/lib/schema.ts](file://FastGPT-main/document/lib/schema.ts)
- [FastGPT-main/document/lib/tokenizer.ts](file://FastGPT-main/document/lib/tokenizer.ts)
- [FastGPT-main/document/lib/i18n.ts](file://FastGPT-main/document/lib/i18n.ts)
- [FastGPT-main/document/lib/localized-navigation.ts](file://FastGPT-main/document/lib/localized-navigation.ts)
- [FastGPT-main/document/lib/merge-refs.ts](file://FastGPT-main/document/lib/merge-refs.ts)
- [FastGPT-main/document/lib/page-tree.ts](file://FastGPT-main/document/lib/page-tree.ts)
- [FastGPT-main/document/lib/schema.ts](file://FastGPT-main/document/lib/schema.ts)
- [FastGPT-main/document/lib/tokenizer.ts](file://FastGPT-main/document/lib/tokenizer.ts)
- [FastGPT-main/document/lib/i18n.ts](file://FastGPT-main/document/lib/i18n.ts)
- [FastGPT-main/document/lib/localized-navigation.ts](file://FastGPT-main/document/lib/localized-navigation.ts)
- [FastGPT-main/document/lib/merge-refs.ts](file://FastGPT-main/document/lib/merge-refs.ts)
- [FastGPT-main/document/lib/page-tree.ts](file://FastGPT-main/document/lib/page-tree.ts)
- [FastGPT-main/document/lib/schema.ts](file://FastGPT-main/document/lib/schema.ts)
- [FastGPT-main/document/lib/tokenizer.ts](file://FastGPT-main/document/lib/token......)
</cite>

## 目录
1. [引言](#引言)
2. [项目结构](#项目结构)
3. [核心组件](#核心组件)
4. [架构总览](#架构总览)
5. [详细组件分析](#详细组件分析)
6. [依赖关系分析](#依赖关系分析)
7. [性能考量](#性能考量)
8. [故障排查指南](#故障排查指南)
9. [结论](#结论)
10. [附录](#附录)

## 引言
本文件面向“Web共享技能”的通用开发支持，目标是帮助团队在多项目中建立统一的目录结构、命名规范、模块划分与共享配置，沉淀可复用的工具链与工作流，形成标准化的Web开发模式与协作规范。文档以仓库中的AgentDemo与FastGPT相关工程为参考样本，提炼出可迁移至其他项目的实践路径。

## 项目结构
本仓库包含两类主要工程：AgentDemo（前后端与知识库服务）与FastGPT（文档站点与多子包生态）。两者均采用分层清晰、职责明确的目录组织方式，便于跨项目复用与维护。

- AgentDemo
  - 前端：Next.js 16 App Router，模块化页面与组件，测试与脚本齐全
  - 后端：Python/异步框架，文档完善，涵盖认证、配置、API等主题
  - 知识库服务：独立RAG服务，通过HTTP对外提供能力
  - 合同与契约：跨语言状态字段约定，保障前后端一致性
  - 技能与运维：端到端冒烟测试技能，覆盖本地与Docker部署流程

- FastGPT
  - 文档站点：Next.js文档应用，内容驱动的多语言与导航体系
  - 多包生态：packages/ 与 projects/ 下的多个子包，统一工作区管理
  - 部署模板：dev、helm、版本化发布等多套模板
  - SDK与测试：SDK、测试包与全局配置，支撑上层复用

```mermaid
graph TB
subgraph "AgentDemo"
FE["前端<br/>Next.js App Router"]
BE["后端<br/>Python/异步框架"]
KB["知识库服务<br/>独立RAG服务"]
SK["技能与运维<br/>冒烟测试技能"]
CT["合同与契约<br/>subagent状态约定"]
end
subgraph "FastGPT"
DOC["文档站点<br/>Next.js 文档应用"]
PKG["多包生态<br/>packages/* 与 projects/*"]
DEP["部署模板<br/>dev/helm/version/templates"]
SDK["SDK与测试<br/>sdk/* 与 test/*"]
end
FE --- BE
BE --- KB
FE --- SK
BE --- SK
FE --- CT
BE --- CT
DOC --- PKG
PKG --- DEP
PKG --- SDK
```

图示来源
- [agent-demo/frontend/README.md:91-125](file://agent-demo/frontend/README.md#L91-L125)
- [agent-demo/backend/docs/README.md:40-58](file://agent-demo/backend/docs/README.md#L40-L58)
- [agent-demo/services/kb/README.md:5-11](file://agent-demo/services/kb/README.md#L5-L11)
- [agent-demo/.agent/skills/smoke-test/SKILL.md:21-40](file://agent-demo/.agent/skills/smoke-test/SKILL.md#L21-L40)
- [agent-demo/contracts/subagent_status_contract.json:1-99](file://agent-demo/contracts/subagent_status_contract.json#L1-L99)
- [FastGPT-main/document/package.json](file://FastGPT-main/document/package.json)
- [FastGPT-main/packages/global/package.json](file://FastGPT-main/packages/global/package.json)
- [FastGPT-main/deploy/README.md](file://FastGPT-main/deploy/README.md)

章节来源
- [agent-demo/frontend/README.md:91-125](file://agent-demo/frontend/README.md#L91-L125)
- [agent-demo/backend/docs/README.md:40-58](file://agent-demo/backend/docs/README.md#L40-L58)
- [agent-demo/services/kb/README.md:5-11](file://agent-demo/services/kb/README.md#L5-L11)
- [agent-demo/.agent/skills/smoke-test/SKILL.md:21-40](file://agent-demo/.agent/skills/smoke-test/SKILL.md#L21-L40)
- [agent-demo/contracts/subagent_status_contract.json:1-99](file://agent-demo/contracts/subagent_status_contract.json#L1-L99)
- [FastGPT-main/document/package.json](file://FastGPT-main/document/package.json)
- [FastGPT-main/packages/global/package.json](file://FastGPT-main/packages/global/package.json)

## 核心组件
- 前端工程（Next.js）
  - 页面与组件：app/、components/、hooks/、lib/、styles/ 等分层清晰
  - 测试：unit 与 e2e 分层，脚本完备
  - 开发工具：lint、format、typecheck、build、start 等命令
- 后端工程（Python/异步）
  - 文档体系：架构、API、认证、配置、上传、路径示例等专题文档
  - 运维与健康检查：Makefile、脚本、Docker部署
- 知识库服务（独立RAG）
  - 引擎与HTTP包装器分离，运行边界清晰
  - 通过网关调用，隔离重型依赖
- 技能与冒烟测试
  - 覆盖拉取代码、环境检查、部署、健康检查、报告生成的完整流程
  - 支持本地与Docker两种模式，自动降级策略
- 合同与契约
  - 统一的子代理状态值与断言样例，保障跨语言一致性

章节来源
- [agent-demo/frontend/README.md:91-125](file://agent-demo/frontend/README.md#L91-L125)
- [agent-demo/backend/docs/README.md:15-38](file://agent-demo/backend/docs/README.md#L15-L38)
- [agent-demo/services/kb/README.md:12-23](file://agent-demo/services/kb/README.md#L12-L23)
- [agent-demo/.agent/skills/smoke-test/SKILL.md:10-19](file://agent-demo/.agent/skills/smoke-test/SKILL.md#L10-L19)
- [agent-demo/contracts/subagent_status_contract.json:1-99](file://agent-demo/contracts/subagent_status_contract.json#L1-L99)

## 架构总览
下图展示AgentDemo与FastGPT两大工程的典型交互与模块关系，体现“前端-后端-知识库服务”以及“文档站点-多包生态-部署模板-SDK测试”的分层架构。

```mermaid
graph TB
subgraph "AgentDemo"
FE["前端<br/>Next.js App Router"]
GW["网关/后端<br/>Python/异步"]
KB["知识库服务<br/>独立RAG"]
SK["冒烟测试技能<br/>Shell脚本+模板"]
CT["状态契约<br/>JSON样例"]
end
subgraph "FastGPT"
DOC["文档站点<br/>Next.js 文档应用"]
PKG["多包生态<br/>packages/* 与 projects/*"]
DEP["部署模板<br/>dev/helm/version/templates"]
SDK["SDK与测试<br/>sdk/* 与 test/*"]
end
FE --> GW
GW --> KB
FE --> SK
GW --> SK
FE --> CT
GW --> CT
DOC --> PKG
PKG --> DEP
PKG --> SDK
```

图示来源
- [agent-demo/frontend/README.md:91-125](file://agent-demo/frontend/README.md#L91-L125)
- [agent-demo/backend/docs/README.md:40-58](file://agent-demo/backend/docs/README.md#L40-L58)
- [agent-demo/services/kb/README.md:12-23](file://agent-demo/services/kb/README.md#L12-L23)
- [agent-demo/.agent/skills/smoke-test/SKILL.md:79-107](file://agent-demo/.agent/skills/smoke-test/SKILL.md#L79-L107)
- [agent-demo/contracts/subagent_status_contract.json:1-99](file://agent-demo/contracts/subagent_status_contract.json#L1-L99)
- [FastGPT-main/document/package.json](file://FastGPT-main/document/package.json)
- [FastGPT-main/deploy/README.md](file://FastGPT-main/deploy/README.md)

## 详细组件分析

### 冒烟测试技能（端到端验证）
该技能提供标准化的部署与健康检查流程，支持本地与Docker两种模式，并通过模板生成报告，确保每次验证结果可追溯、可对比。

```mermaid
sequenceDiagram
participant U as "用户"
participant S as "冒烟测试技能"
participant SH as "Shell脚本集合"
participant T as "报告模板"
U->>S : 触发“运行冒烟测试”
S->>SH : 拉取最新代码
S->>SH : 环境检查本地/Docker
S->>SH : 配置准备config.yaml/.env
S->>SH : 执行部署本地/容器
S->>SH : 健康检查进程/容器、路由、网关
S->>T : 生成本地或Docker报告
S-->>U : 输出最终报告与建议
```

图示来源
- [agent-demo/.agent/skills/smoke-test/SKILL.md:10-19](file://agent-demo/.agent/skills/smoke-test/SKILL.md#L10-L19)
- [agent-demo/.agent/skills/smoke-test/SKILL.md:42-133](file://agent-demo/.agent/skills/smoke-test/SKILL.md#L42-L133)
- [agent-demo/.agent/skills/smoke-test/SKILL.md:115-131](file://agent-demo/.agent/skills/smoke-test/SKILL.md#L115-L131)

章节来源
- [agent-demo/.agent/skills/smoke-test/SKILL.md:10-19](file://agent-demo/.agent/skills/smoke-test/SKILL.md#L10-L19)
- [agent-demo/.agent/skills/smoke-test/SKILL.md:42-133](file://agent-demo/.agent/skills/smoke-test/SKILL.md#L42-L133)
- [agent-demo/.agent/skills/smoke-test/SKILL.md:115-131](file://agent-demo/.agent/skills/smoke-test/SKILL.md#L115-L131)

### 前端工程（Next.js App Router）
- 目录组织：app/（页面与API）、components/（UI与业务组件）、core/（业务逻辑与配置）、hooks/、lib/、server/、styles/
- 测试：unit 与 e2e，脚本与命令完备
- 开发体验：pnpm 工作区、Turbopack、环境变量校验、代理默认开启

```mermaid
flowchart TD
Start(["进入前端工程"]) --> CheckEnv["检查 Node.js 与 pnpm 版本"]
CheckEnv --> Install["安装依赖"]
Install --> Dev["启动开发服务器"]
Dev --> Pages["访问页面与API路由"]
Pages --> Tests["运行单元与E2E测试"]
Tests --> Build["构建生产包"]
Build --> StartProd["启动生产服务器"]
StartProd --> Done(["完成"])
```

图示来源
- [agent-demo/frontend/README.md:13-17](file://agent-demo/frontend/README.md#L13-L17)
- [agent-demo/frontend/README.md:18-67](file://agent-demo/frontend/README.md#L18-L67)
- [agent-demo/frontend/README.md:91-125](file://agent-demo/frontend/README.md#L91-L125)

章节来源
- [agent-demo/frontend/README.md:13-17](file://agent-demo/frontend/README.md#L13-L17)
- [agent-demo/frontend/README.md:18-67](file://agent-demo/frontend/README.md#L18-L67)
- [agent-demo/frontend/README.md:91-125](file://agent-demo/frontend/README.md#L91-L125)

### 后端工程（Python/异步）
- 文档组织：架构、API、认证、配置、上传、路径示例、流式传输、标题生成等专题
- 运维：Makefile、脚本、Docker部署、健康检查
- 安全与隔离：CSRF、用户隔离、权限中间件、安全终止检测

```mermaid
flowchart TD
A["阅读后端文档索引"] --> B["选择专题文档"]
B --> C["理解架构与API"]
C --> D["配置与环境准备"]
D --> E["启动服务与健康检查"]
E --> F["集成前端与知识库服务"]
F --> G["执行冒烟测试技能验证"]
```

图示来源
- [agent-demo/backend/docs/README.md:15-38](file://agent-demo/backend/docs/README.md#L15-L38)
- [agent-demo/backend/docs/README.md:40-58](file://agent-demo/backend/docs/README.md#L40-L58)
- [agent-demo/.agent/skills/smoke-test/SKILL.md:93-107](file://agent-demo/.agent/skills/smoke-test/SKILL.md#L93-L107)

章节来源
- [agent-demo/backend/docs/README.md:15-38](file://agent-demo/backend/docs/README.md#L15-L38)
- [agent-demo/backend/docs/README.md:40-58](file://agent-demo/backend/docs/README.md#L40-L58)
- [agent-demo/.agent/skills/smoke-test/SKILL.md:93-107](file://agent-demo/.agent/skills/smoke-test/SKILL.md#L93-L107)

### 知识库服务（独立RAG）
- 结构：engine/（引擎）、server/（HTTP包装器）、defect-kb.yaml（服务配置）、defect-kb-data/（知识库数据与索引）
- 边界：与主后端解耦，通过HTTP调用，避免重型依赖污染主环境

```mermaid
flowchart TD
Client["网关/工具"] --> API["HTTP API 包装器"]
API --> Engine["RAG 引擎"]
Engine --> Data["知识库数据与索引"]
```

图示来源
- [agent-demo/services/kb/README.md:5-11](file://agent-demo/services/kb/README.md#L5-L11)
- [agent-demo/services/kb/README.md:19-23](file://agent-demo/services/kb/README.md#L19-L23)

章节来源
- [agent-demo/services/kb/README.md:5-11](file://agent-demo/services/kb/README.md#L5-L11)
- [agent-demo/services/kb/README.md:19-23](file://agent-demo/services/kb/README.md#L19-L23)

### 合同与契约（子代理状态）
- 目的：统一前后端对子代理状态的理解，避免歧义
- 内容：有效状态值列表与多组断言样例，覆盖成功、失败、取消、超时等场景

```mermaid
flowchart TD
Cases["断言样例集"] --> Values["有效状态值"]
Values --> Agreement["前后端一致解析"]
Cases --> Agreement
```

图示来源
- [agent-demo/contracts/subagent_status_contract.json:1-99](file://agent-demo/contracts/subagent_status_contract.json#L1-L99)

章节来源
- [agent-demo/contracts/subagent_status_contract.json:1-99](file://agent-demo/contracts/subagent_status_contract.json#L1-L99)

### FastGPT 文档站点与多包生态
- 文档站点：Next.js 文档应用，内容驱动的导航、搜索与国际化
- 多包生态：packages/ 与 projects/ 下的多个子包，统一工作区与构建配置
- 部署模板：dev、helm、version、templates 提供多套发布与运维模板
- SDK与测试：sdk/* 与 test/*，配合全局 tsconfig、eslint、turbo 等配置

```mermaid
graph TB
DOC["文档站点<br/>document/*"]
PKG["多包生态<br/>packages/* 与 projects/*"]
DEP["部署模板<br/>deploy/*"]
SDK["SDK与测试<br/>sdk/* 与 test/*"]
DOC --> PKG
PKG --> DEP
PKG --> SDK
```

图示来源
- [FastGPT-main/document/package.json](file://FastGPT-main/document/package.json)
- [FastGPT-main/packages/global/package.json](file://FastGPT-main/packages/global/package.json)
- [FastGPT-main/deploy/README.md](file://FastGPT-main/deploy/README.md)
- [FastGPT-main/sdk/storage/package.json](file://FastGPT-main/sdk/storage/package.json)
- [FastGPT-main/test/package.json](file://FastGPT-main/test/package.json)

章节来源
- [FastGPT-main/document/package.json](file://FastGPT-main/document/package.json)
- [FastGPT-main/packages/global/package.json](file://FastGPT-main/packages/global/package.json)
- [FastGPT-main/deploy/README.md](file://FastGPT-main/deploy/README.md)
- [FastGPT-main/sdk/storage/package.json](file://FastGPT-main/sdk/storage/package.json)
- [FastGPT-main/test/package.json](file://FastGPT-main/test/package.json)

## 依赖关系分析
- 工作区与包管理
  - pnpm 工作区统一管理多包，packages/ 与 projects/ 下的子包相互依赖
  - turbo.json 提供统一的构建与缓存策略
- 质量与规范
  - eslint.config.mjs 全局ESLint配置
  - tsconfig.json 全局TypeScript配置
  - dev.md 提供开发与贡献指南
- 部署与版本
  - deploy/ 下提供 dev、helm、version、templates 等模板
  - Makefile 提供常用命令入口

```mermaid
graph LR
WS["pnpm 工作区<br/>pnpm-workspace.yaml"]
TURBO["构建与缓存<br/>turbo.json"]
ESL["代码规范<br/>eslint.config.mjs"]
TS["类型配置<br/>tsconfig.json"]
MK["开发命令<br/>Makefile"]
DEP["部署模板<br/>deploy/*"]
WS --> TURBO
WS --> ESL
WS --> TS
WS --> MK
WS --> DEP
```

图示来源
- [FastGPT-main/pnpm-workspace.yaml](file://FastGPT-main/pnpm-workspace.yaml)
- [FastGPT-main/turbo.json](file://FastGPT-main/turbo.json)
- [FastGPT-main/eslint.config.mjs](file://FastGPT-main/eslint.config.mjs)
- [FastGPT-main/tsconfig.json](file://FastGPT-main/tsconfig.json)
- [FastGPT-main/Makefile](file://FastGPT-main/Makefile)
- [FastGPT-main/deploy/README.md](file://FastGPT-main/deploy/README.md)

章节来源
- [FastGPT-main/pnpm-workspace.yaml](file://FastGPT-main/pnpm-workspace.yaml)
- [FastGPT-main/turbo.json](file://FastGPT-main/turbo.json)
- [FastGPT-main/eslint.config.mjs](file://FastGPT-main/eslint.config.mjs)
- [FastGPT-main/tsconfig.json](file://FastGPT-main/tsconfig.json)
- [FastGPT-main/Makefile](file://FastGPT-main/Makefile)
- [FastGPT-main/deploy/README.md](file://FastGPT-main/deploy/README.md)

## 性能考量
- 前端开发体验
  - 使用 Turbopack 加速开发构建
  - 环境变量校验可按需跳过（Docker场景）
- 后端与知识库服务
  - 将重型依赖置于独立服务，减少主后端负担
  - 通过HTTP接口调用，降低耦合度
- 文档站点
  - 内容驱动的导航与搜索，提升可发现性
  - 多语言与静态资源优化，平衡加载速度与体验

## 故障排查指南
- 冒烟测试常见问题
  - 网络问题导致镜像拉取缓慢：自动切换到本地模式
  - 端口占用：检查并释放端口（如2026、3000、8001）
  - 环境变量缺失：核对 .env 与 OPENAI_API_KEY 等关键变量
- 健康检查
  - 本地模式：确认进程状态、前端页面、网关健康端点、LangGraph兼容API
  - Docker模式：确认容器状态、前端页面、网关健康端点、LangGraph兼容API
- 契约一致性
  - 子代理状态字段解析不一致：依据合同样例进行断言与修复

章节来源
- [agent-demo/.agent/skills/smoke-test/SKILL.md:134-138](file://agent-demo/.agent/skills/smoke-test/SKILL.md#L134-L138)
- [agent-demo/.agent/skills/smoke-test/SKILL.md:93-107](file://agent-demo/.agent/skills/smoke-test/SKILL.md#L93-L107)
- [agent-demo/contracts/subagent_status_contract.json:1-99](file://agent-demo/contracts/subagent_status_contract.json#L1-L99)

## 结论
通过将AgentDemo与FastGPT的工程实践抽象为通用的“目录结构-命名规范-模块划分-共享配置-通用模式-协作规范”，团队可以在不同项目中快速落地一致的开发体验与质量标准。建议优先采用以下步骤：
- 建立统一的工作区与包管理策略
- 制定前端与后端的目录与命名规范
- 复用冒烟测试技能与健康检查流程
- 明确跨语言契约与状态约定
- 借鉴FastGPT的文档站点与多包生态，提升可维护性与可扩展性

## 附录
- 实际项目示例
  - AgentDemo：前端Next.js、后端Python、知识库服务、冒烟测试技能、状态契约
  - FastGPT：文档站点、多包生态、部署模板、SDK与测试
- 迁移指南（基于现有工程）
  - 目录迁移：将前端工程的 app/、components/、core/、tests/ 等结构迁移到新项目
  - 配置迁移：复用 pnpm-workspace.yaml、turbo.json、eslint.config.mjs、tsconfig.json
  - 工作流迁移：引入冒烟测试技能脚本与模板，统一健康检查流程
  - 契约迁移：在新项目中定义并维护状态契约样例，确保前后端一致解析

章节来源
- [agent-demo/frontend/README.md:91-125](file://agent-demo/frontend/README.md#L91-L125)
- [agent-demo/.agent/skills/smoke-test/SKILL.md:21-40](file://agent-demo/.agent/skills/smoke-test/SKILL.md#L21-L40)
- [FastGPT-main/pnpm-workspace.yaml](file://FastGPT-main/pnpm-workspace.yaml)
- [FastGPT-main/turbo.json](file://FastGPT-main/turbo.json)
- [FastGPT-main/eslint.config.mjs](file://FastGPT-main/eslint.config.mjs)
- [FastGPT-main/tsconfig.json](file://FastGPT-main/tsconfig.json)