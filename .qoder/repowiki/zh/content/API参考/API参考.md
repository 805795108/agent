# API参考

<cite>
**本文档引用的文件**
- [agent-demo/backend/docs/API.md](file://agent-demo/backend/docs/API.md)
- [agent-demo/backend/app/gateway/app.py](file://agent-demo/backend/app/gateway/app.py)
- [agent-demo/backend/app/gateway/routers/assistants_compat.py](file://agent-demo/backend/app/gateway/routers/assistants_compat.py)
- [agent-demo/backend/app/gateway/auth_middleware.py](file://agent-demo/backend/app/gateway/auth_middleware.py)
- [agent-demo/backend/app/gateway/langgraph_auth.py](file://agent-demo/backend/app/gateway/langgraph_auth.py)
- [agent-demo/backend/tests/test_auth_middleware.py](file://agent-demo/backend/tests/test_auth_middleware.py)
- [agent-demo/backend/tests/test_auth_type_system.py](file://agent-demo/backend/tests/test_auth_type_system.py)
- [agent-demo/frontend/src/core/config/index.ts](file://agent-demo/frontend/src/core/config/index.ts)
- [agent-demo/frontend/tests/e2e/utils/mock-api.ts](file://agent-demo/frontend/tests/e2e/utils/mock-api.ts)
- [FastGPT-main/document/content/openapi/chat.en.mdx](file://FastGPT-main/document/content/openapi/chat.en.mdx)
</cite>

## 目录
1. [简介](#简介)
2. [项目结构](#项目结构)
3. [核心组件](#核心组件)
4. [架构总览](#架构总览)
5. [详细组件分析](#详细组件分析)
6. [依赖关系分析](#依赖关系分析)
7. [性能考量](#性能考量)
8. [故障排查指南](#故障排查指南)
9. [结论](#结论)
10. [附录](#附录)

## 简介
本API参考文档面向代理演示项目（agent-demo），系统性梳理了后端网关提供的REST API与LangGraph兼容API，并补充了前端配置与测试中涉及的WebSocket/流式交互模式。内容涵盖：
- REST API：HTTP方法、URL模式、请求/响应结构、认证与授权机制
- LangGraph兼容API：统一运行生命周期、状态查询、流式输出等
- WebSocket/流式交互：SSE与SDK侧边栏集成方式
- 安全与合规：Cookie/JWT会话、CSRF防护、内部鉴权
- 版本与兼容性：OpenAI兼容层、LangGraph平台兼容stub
- 常见用例与客户端实现建议

## 项目结构
后端采用FastAPI应用作为统一入口，通过路由注册挂载多类API：
- LangGraph兼容API：/api/langgraph 路径下的运行、线程、助手等
- OpenAI兼容API：/v1/chat/completions
- 其他业务API：/api/threads、/api/agents、/api/knowledge、/api/share 等
- 认证API：/api/v1/auth

```mermaid
graph TB
Client["客户端/浏览器"] --> GW["FastAPI 网关应用<br/>/api 与 /v1 前缀"]
GW --> LG["LangGraph 兼容层<br/>/api/langgraph/*"]
GW --> OA["OpenAI 兼容聊天补全<br/>/v1/chat/completions"]
GW --> TH["线程与运行管理<br/>/api/threads/*, /api/runs/*"]
GW --> AG["代理与助手<br/>/api/agents/*, /api/assistants/*"]
GW --> KB["知识库<br/>/api/knowledge/*"]
GW --> SH["分享与反馈<br/>/api/share/*, /api/threads/*/runs/*/feedback"]
GW --> AU["认证中心<br/>/api/v1/auth/*"]
```

图表来源
- [agent-demo/backend/app/gateway/app.py:373-425](file://agent-demo/backend/app/gateway/app.py#L373-L425)

章节来源
- [agent-demo/backend/app/gateway/app.py:373-425](file://agent-demo/backend/app/gateway/app.py#L373-L425)

## 核心组件
- 网关应用与路由注册：集中定义各API前缀与挂载点
- 认证中间件：严格鉴权与CSRF校验
- LangGraph兼容层：提供运行生命周期、线程状态、助手兼容stub
- OpenAI兼容层：Chat Completions接口
- 前端配置：动态拼接后端与LangGraph基础URL

章节来源
- [agent-demo/backend/app/gateway/app.py:373-425](file://agent-demo/backend/app/gateway/app.py#L373-L425)
- [agent-demo/backend/app/gateway/auth_middleware.py:53-127](file://agent-demo/backend/app/gateway/auth_middleware.py#L53-L127)
- [agent-demo/backend/app/gateway/routers/assistants_compat.py:1-40](file://agent-demo/backend/app/gateway/routers/assistants_compat.py#L1-L40)
- [agent-demo/frontend/src/core/config/index.ts:11-44](file://agent-demo/frontend/src/core/config/index.ts#L11-L44)

## 架构总览
下图展示从客户端到后端服务的关键调用链路，包括认证、CSRF校验、路由分发与具体处理器。

```mermaid
sequenceDiagram
participant C as "客户端"
participant M as "认证中间件"
participant R as "路由分发"
participant H as "处理器"
participant S as "存储/LLM"
C->>M : 发起请求携带Cookie/JWT
M->>M : 校验公共路径/私有路径
alt 非公共路径
M->>M : 校验CSRFPOST/PUT/DELETE
M->>M : 解码JWT并验证用户
M-->>C : 拒绝或注入用户上下文
end
M->>R : 继续请求分发
R->>H : 匹配到具体路由
H->>S : 执行业务逻辑查询/调用模型
S-->>H : 返回结果
H-->>C : 响应JSON/SSE
```

图表来源
- [agent-demo/backend/app/gateway/auth_middleware.py:53-127](file://agent-demo/backend/app/gateway/auth_middleware.py#L53-L127)
- [agent-demo/backend/app/gateway/app.py:373-425](file://agent-demo/backend/app/gateway/app.py#L373-L425)

## 详细组件分析

### REST API 规范
- 基础URL：/api
- 认证方式：Cookie中的access_token + JWT解码；部分内部调用支持内部令牌
- CSRF保护：对非GET请求在LangGraph相关端点强制校验X-CSRF-Token与Cookie中的csrf_token一致性
- 公共路径：登录、注册、初始化、登出、设置状态等无需鉴权
- 私有路径：默认需要有效会话

章节来源
- [agent-demo/backend/app/gateway/auth_middleware.py:33-127](file://agent-demo/backend/app/gateway/auth_middleware.py#L33-L127)
- [agent-demo/backend/app/gateway/langgraph_auth.py:41-81](file://agent-demo/backend/app/gateway/langgraph_auth.py#L41-L81)
- [agent-demo/backend/tests/test_auth_middleware.py:51-98](file://agent-demo/backend/tests/test_auth_middleware.py#L51-L98)
- [agent-demo/backend/tests/test_auth_type_system.py:83-126](file://agent-demo/backend/tests/test_auth_type_system.py#L83-L126)

#### OpenAI 兼容聊天补全（/v1/chat/completions）
- 方法：POST
- 请求体：标准OpenAI参数（如messages、model等），但实际行为由工作流配置决定
- 响应：流式返回（SSE）或非流式JSON
- 兼容性：与OpenAI接口高度兼容，便于迁移

章节来源
- [FastGPT-main/document/content/openapi/chat.en.mdx:19-30](file://FastGPT-main/document/content/openapi/chat.en.mdx#L19-L30)

#### 线程与运行（/api/threads, /api/runs）
- 列表模型：/api/models
- 运行生命周期：创建、流式执行、历史查询
- 流式输出：Server-Sent Events（SSE），事件类型包括values、messages、end等

章节来源
- [agent-demo/backend/docs/API.md:100-175](file://agent-demo/backend/docs/API.md#L100-L175)

#### 助手与LangGraph兼容（/api/assistants）
- 提供最小兼容stub，满足React Hook的初始化需求（assistants.search/get）
- 返回结构包含assistant_id、graph_id、name、config、metadata等字段

章节来源
- [agent-demo/backend/app/gateway/routers/assistants_compat.py:1-40](file://agent-demo/backend/app/gateway/routers/assistants_compat.py#L1-L40)

#### 认证中心（/api/v1/auth）
- 登录/注册/登出/初始化/设置状态等端点为公共路径
- 其他受保护路径需有效会话

章节来源
- [agent-demo/backend/tests/test_auth_middleware.py:51-98](file://agent-demo/backend/tests/test_auth_middleware.py#L51-L98)

### LangGraph 兼容API
- 基础URL：/api/langgraph
- 关键端点：
  - 获取线程状态：GET /api/langgraph/threads/{thread_id}/state
  - 创建运行：POST /api/langgraph/threads/{thread_id}/runs
  - 流式运行：POST /api/langgraph/threads/{thread_id}/runs/stream
  - 运行历史：GET /api/langgraph/threads/{thread_id}/runs
- 流式格式：SSE事件，典型事件类型包括values、messages、end
- 配置项：recursion_limit、model_name、thinking_enabled、is_plan_mode等

```mermaid
sequenceDiagram
participant FE as "前端/SDK"
participant GW as "网关"
participant LG as "LangGraph 处理器"
participant LLM as "LLM/工具"
FE->>GW : GET /api/langgraph/threads/{thread_id}/state
GW->>LG : 查询线程状态
LG-->>GW : 返回values/next/metadata
GW-->>FE : JSON 响应
FE->>GW : POST /api/langgraph/threads/{thread_id}/runs (SSE)
GW->>LG : 启动运行含配置
LG->>LLM : 逐步推理/调用工具
LG-->>GW : 产生事件values/messages/end
GW-->>FE : SSE 事件流
```

图表来源
- [agent-demo/backend/docs/API.md:100-175](file://agent-demo/backend/docs/API.md#L100-L175)
- [agent-demo/frontend/tests/e2e/utils/mock-api.ts:149-183](file://agent-demo/frontend/tests/e2e/utils/mock-api.ts#L149-L183)

章节来源
- [agent-demo/backend/docs/API.md:100-175](file://agent-demo/backend/docs/API.md#L100-L175)
- [agent-demo/frontend/tests/e2e/utils/mock-api.ts:149-183](file://agent-demo/frontend/tests/e2e/utils/mock-api.ts#L149-L183)

### WebSocket 与流式交互
- SSE流式：LangGraph运行与OpenAI兼容接口均支持SSE事件推送
- SDK侧边栏：前端通过LangGraph SDK连接后端，SDK要求完整URL（含协议/主机/端口）
- 前端配置：NEXT_PUBLIC_LANGGRAPH_BASE_URL可覆盖默认/api/langgraph路径；无配置时自动推断当前origin

```mermaid
flowchart TD
Start(["开始"]) --> BuildURL["构建LangGraph基础URL<br/>优先使用NEXT_PUBLIC_LANGGRAPH_BASE_URL"]
BuildURL --> HasEnv{"是否配置环境变量？"}
HasEnv --> |是| UseEnv["使用环境变量值"]
HasEnv --> |否| Auto["根据当前origin拼接默认/api/langgraph"]
UseEnv --> Connect["SDK连接后端"]
Auto --> Connect
Connect --> SSE["建立SSE连接"]
SSE --> Receive["接收事件：values/messages/end"]
Receive --> End(["结束"])
```

图表来源
- [agent-demo/frontend/src/core/config/index.ts:21-44](file://agent-demo/frontend/src/core/config/index.ts#L21-L44)

章节来源
- [agent-demo/frontend/src/core/config/index.ts:21-44](file://agent-demo/frontend/src/core/config/index.ts#L21-L44)

## 依赖关系分析
- 认证中间件依赖Cookie/JWT解析与用户上下文注入
- LangGraph兼容层依赖CSRF校验与严格的用户身份验证
- 前端依赖运行时配置动态拼接后端URL

```mermaid
graph LR
AM["认证中间件"] --> |校验| Req["请求"]
AM --> |注入| Ctx["用户上下文"]
LGAuth["LangGraph鉴权"] --> |CSRF校验| Req
LGAuth --> |JWT解码| Ctx
FEConf["前端配置"] --> |构造URL| SDK["LangGraph SDK"]
SDK --> GW["网关"]
```

图表来源
- [agent-demo/backend/app/gateway/auth_middleware.py:53-127](file://agent-demo/backend/app/gateway/auth_middleware.py#L53-L127)
- [agent-demo/backend/app/gateway/langgraph_auth.py:41-81](file://agent-demo/backend/app/gateway/langgraph_auth.py#L41-L81)
- [agent-demo/frontend/src/core/config/index.ts:21-44](file://agent-demo/frontend/src/core/config/index.ts#L21-L44)

章节来源
- [agent-demo/backend/app/gateway/auth_middleware.py:53-127](file://agent-demo/backend/app/gateway/auth_middleware.py#L53-L127)
- [agent-demo/backend/app/gateway/langgraph_auth.py:41-81](file://agent-demo/backend/app/gateway/langgraph_auth.py#L41-L81)
- [agent-demo/frontend/src/core/config/index.ts:21-44](file://agent-demo/frontend/src/core/config/index.ts#L21-L44)

## 性能考量
- 流式输出：SSE减少首字节延迟，适合长对话与工具调用场景
- 递归限制：通过recursion_limit控制单次运行最大步数，避免深度子图导致的超时
- 并发与隔离：基于用户上下文的权限与资源隔离，避免跨用户数据泄露
- 缓存与预热：模型列表与配置可缓存，减少重复查询

## 故障排查指南
- 401 未认证：检查Cookie中access_token是否存在且未过期；确认JWT签名与token_version一致
- 403 CSRF错误：确保请求头包含X-CSRF-Token且与Cookie中的csrf_token一致；仅对非GET的修改型请求生效
- 404 路径错误：确认URL前缀正确；OpenAI兼容接口可能需要/v1后缀
- 403 访问被拒绝：确认当前用户对目标资源具备相应权限；必要时使用@require_permission进行细粒度授权

章节来源
- [agent-demo/backend/app/gateway/auth_middleware.py:53-127](file://agent-demo/backend/app/gateway/auth_middleware.py#L53-L127)
- [agent-demo/backend/app/gateway/langgraph_auth.py:41-81](file://agent-demo/backend/app/gateway/langgraph_auth.py#L41-L81)
- [agent-demo/backend/tests/test_auth_middleware.py:51-98](file://agent-demo/backend/tests/test_auth_middleware.py#L51-L98)
- [agent-demo/backend/tests/test_auth_type_system.py:83-126](file://agent-demo/backend/tests/test_auth_type_system.py#L83-L126)

## 结论
本项目提供了完整的REST API与LangGraph兼容API，配合严格的认证与CSRF防护，既保证了安全性，又兼顾了与OpenAI生态的兼容性。前端通过可配置的基础URL与SDK无缝对接后端流式能力，适用于多种代理与工作流场景。

## 附录
- 版本与兼容性：OpenAI兼容接口自v1起提供；LangGraph兼容层提供最小可用stub以满足SDK初始化需求
- 常见用例：快速接入OpenAI风格的聊天补全、基于线程的多轮对话、流式运行与状态查询
- 客户端实现建议：优先使用SDK自动拼接URL；在生产环境配置NEXT_PUBLIC_LANGGRAPH_BASE_URL；对修改型请求务必携带CSRF令牌