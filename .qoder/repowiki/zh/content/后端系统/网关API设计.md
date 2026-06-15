# 网关API设计

<cite>
**本文档引用的文件**
- [app.py](file://agent-demo/backend/app/gateway/app.py)
- [auth_middleware.py](file://agent-demo/backend/app/gateway/auth_middleware.py)
- [csrf_middleware.py](file://agent-demo/backend/app/gateway/csrf_middleware.py)
- [authz.py](file://agent-demo/backend/app/gateway/authz.py)
- [deps.py](file://agent-demo/backend/app/gateway/deps.py)
- [services.py](file://agent-demo/backend/app/gateway/services.py)
- [threads.py](file://agent-demo/backend/app/gateway/routers/threads.py)
- [runs.py](file://agent-demo/backend/app/gateway/routers/runs.py)
- [thread_runs.py](file://agent-demo/backend/app/gateway/routers/thread_runs.py)
- [artifacts.py](file://agent-demo/backend/app/gateway/routers/artifacts.py)
</cite>

## 目录
1. [简介](#简介)
2. [项目结构](#项目结构)
3. [核心组件](#核心组件)
4. [架构总览](#架构总览)
5. [详细组件分析](#详细组件分析)
6. [依赖关系分析](#依赖关系分析)
7. [性能考虑](#性能考虑)
8. [故障排除指南](#故障排除指南)
9. [结论](#结论)
10. [附录](#附录)

## 简介
本文件为 AgentDemo 网关 API 的技术文档，面向后端工程师与集成开发者，系统性阐述 REST API 规范、路由设计模式、认证授权机制与中间件架构。重点覆盖以下主题：
- HTTP 端点设计原则与请求/响应格式
- 认证与授权（Cookie/JWT + 双重提交 CSRF）
- 中间件链：CORS、CSRF、全局认证
- 核心业务域：Threads API、Runs API、Artifacts API
- 错误处理策略与安全防护
- 客户端集成示例与最佳实践

## 项目结构
网关基于 FastAPI 构建，采用“模块化路由器 + 中间件 + 依赖注入”的分层架构：
- 应用入口与生命周期管理：app.py
- 路由器：routers 下按功能域划分（threads、runs、artifacts 等）
- 中间件：认证、CSRF、CORS
- 授权：装饰器与上下文
- 依赖注入：统一从 app.state 获取运行时单例
- 服务层：Runs 生命周期与 SSE 格式化

```mermaid
graph TB
subgraph "应用层"
APP["app.py<br/>应用创建与路由挂载"]
end
subgraph "中间件层"
AUTH["AuthMiddleware<br/>全局认证"]
CSRF["CSRFMiddleware<br/>双提交Cookie"]
CORS["CORSMiddleware<br/>跨域"]
end
subgraph "路由器层"
ROUTERS_THREADS["routers/threads.py<br/>Threads API"]
ROUTERS_RUNS["routers/runs.py<br/>Stateless Runs API"]
ROUTERS_THREAD_RUNS["routers/thread_runs.py<br/>Thread Runs API"]
ROUTERS_ARTIFACTS["routers/artifacts.py<br/>Artifacts API"]
end
subgraph "服务层"
SERVICES["services.py<br/>Run生命周期/SSE"]
DEPS["deps.py<br/>依赖注入/单例获取"]
AUTHZ["authz.py<br/>权限装饰器"]
AUTH_MW["auth_middleware.py<br/>认证中间件"]
CSRF_MW["csrf_middleware.py<br/>CSRF中间件"]
end
APP --> AUTH
APP --> CSRF
APP --> CORS
AUTH --> ROUTERS_THREADS
AUTH --> ROUTERS_RUNS
AUTH --> ROUTERS_THREAD_RUNS
AUTH --> ROUTERS_ARTIFACTS
CSRF --> ROUTERS_THREADS
CSRF --> ROUTERS_RUNS
CSRF --> ROUTERS_THREAD_RUNS
CSRF --> ROUTERS_ARTIFACTS
ROUTERS_THREADS --> SERVICES
ROUTERS_RUNS --> SERVICES
ROUTERS_THREAD_RUNS --> SERVICES
ROUTERS_ARTIFACTS --> SERVICES
SERVICES --> DEPS
AUTH_MW --> AUTHZ
CSRF_MW --> AUTHZ
```

**图表来源**
- [app.py:242-421](file://agent-demo/backend/app/gateway/app.py#L242-L421)
- [auth_middleware.py:53-128](file://agent-demo/backend/app/gateway/auth_middleware.py#L53-L128)
- [csrf_middleware.py:174-230](file://agent-demo/backend/app/gateway/csrf_middleware.py#L174-L230)
- [authz.py:197-302](file://agent-demo/backend/app/gateway/authz.py#L197-L302)
- [deps.py:244-389](file://agent-demo/backend/app/gateway/deps.py#L244-L389)
- [services.py:1-476](file://agent-demo/backend/app/gateway/services.py#L1-L476)

**章节来源**
- [app.py:242-421](file://agent-demo/backend/app/gateway/app.py#L242-L421)

## 核心组件
- 应用与生命周期：在 lifespan 中初始化 LangGraph 运行时、迁移“孤儿线程”、启动/停止通道服务；健康检查端点 /health。
- 中间件链：
  - 全局认证中间件：非公开路径强制校验会话 Cookie 与 JWT，失败返回 401。
  - CSRF 中间件：双提交 Cookie 模式保护状态变更请求；认证端点允许同源或显式 CORS 配置来源。
  - CORS 中间件：基于环境变量配置允许的来源列表。
- 授权装饰器：require_permission 支持资源级权限与拥有者检查（owner_check），结合 AuthContext 实现细粒度控制。

**章节来源**
- [app.py:163-241](file://agent-demo/backend/app/gateway/app.py#L163-L241)
- [auth_middleware.py:53-128](file://agent-demo/backend/app/gateway/auth_middleware.py#L53-L128)
- [csrf_middleware.py:174-230](file://agent-demo/backend/app/gateway/csrf_middleware.py#L174-L230)
- [authz.py:197-302](file://agent-demo/backend/app/gateway/authz.py#L197-L302)

## 架构总览
下图展示从客户端到运行时的调用链路，以及中间件如何拦截与增强请求。

```mermaid
sequenceDiagram
participant C as "客户端"
participant GW as "网关应用(app.py)"
participant AM as "认证中间件"
participant CM as "CSRF中间件"
participant RT as "路由器(threads/runs/artifacts)"
participant SVC as "服务层(services.py)"
participant DEP as "依赖注入(deps.py)"
C->>GW : 请求到达
GW->>AM : 全局认证拦截
AM-->>GW : 通过/拒绝(401)
GW->>CM : CSRF校验(仅状态变更)
CM-->>GW : 通过/拒绝(403)
GW->>RT : 分发至对应路由
RT->>SVC : 业务逻辑调用
SVC->>DEP : 获取运行时单例
DEP-->>SVC : 返回实例
SVC-->>RT : 结果/事件流
RT-->>C : 响应/事件流
```

**图表来源**
- [app.py:335-421](file://agent-demo/backend/app/gateway/app.py#L335-L421)
- [auth_middleware.py:76-128](file://agent-demo/backend/app/gateway/auth_middleware.py#L76-L128)
- [csrf_middleware.py:180-221](file://agent-demo/backend/app/gateway/csrf_middleware.py#L180-L221)
- [services.py:288-394](file://agent-demo/backend/app/gateway/services.py#L288-L394)
- [deps.py:244-296](file://agent-demo/backend/app/gateway/deps.py#L244-L296)

## 详细组件分析

### Threads API（线程管理）
- 路由前缀：/api/threads
- 主要端点：
  - 创建线程：POST /api/threads
  - 搜索线程：POST /api/threads/search
  - 获取线程详情：GET /api/threads/{thread_id}
  - 更新线程元数据：PATCH /api/threads/{thread_id}
  - 删除线程本地数据：DELETE /api/threads/{thread_id}
  - 获取线程状态：GET /api/threads/{thread_id}/state
  - 更新线程状态：POST /api/threads/{thread_id}/state
  - 获取历史：POST /api/threads/{thread_id}/history
- 关键特性：
  - 线程元数据写入 ThreadMetaStore，并写入空检查点以支持状态查询。
  - 状态推导：根据检查点元数据与待处理写入判断线程状态（idle/error/interrupted）。
  - 历史序列：仅最新检查点携带消息，避免重复。
  - 权限：所有端点使用 require_permission，支持 owner_check 与 require_existing。

```mermaid
flowchart TD
Start(["进入线程状态查询"]) --> ReadMeta["读取ThreadMetaStore记录"]
ReadMeta --> ReadCkpt["读取检查点(get_tuple)"]
ReadCkpt --> HasMeta{"存在记录?"}
HasMeta --> |否且无检查点| NotFound["返回404"]
HasMeta --> |否但有检查点| Synthesize["从检查点合成最小记录"]
HasMeta --> |是| Derive["从检查点派生状态"]
Synthesize --> Serialize["序列化通道值"]
Derive --> Serialize
Serialize --> End(["返回ThreadResponse"])
```

**图表来源**
- [threads.py:377-431](file://agent-demo/backend/app/gateway/routers/threads.py#L377-L431)

**章节来源**
- [threads.py:212-661](file://agent-demo/backend/app/gateway/routers/threads.py#L212-L661)

### Runs API（运行生命周期）
- Stateless Runs（无需预存线程）：/api/runs
  - 流式执行：POST /api/runs/stream
  - 等待完成：POST /api/runs/wait
  - 读取消息：GET /api/runs/{run_id}/messages
  - 读取反馈：GET /api/runs/{run_id}/feedback
- Thread Runs（基于线程）：/api/threads/{thread_id}/runs
  - 创建运行：POST /api/threads/{thread_id}/runs
  - 流式运行：POST /api/threads/{thread_id}/runs/stream
  - 等待完成：POST /api/threads/{thread_id}/runs/wait
  - 列表/详情：GET /api/threads/{thread_id}/runs, GET /api/threads/{thread_id}/runs/{run_id}
  - 取消运行：POST /api/threads/{thread_id}/runs/{run_id}/cancel
  - 加入现有运行：GET/POST /api/threads/{thread_id}/runs/{run_id}/join 或 /stream
  - 线程消息聚合：GET /api/threads/{thread_id}/messages
  - 运行消息分页：GET /api/threads/{thread_id}/runs/{run_id}/messages
  - 运行事件审计：GET /api/threads/{thread_id}/runs/{run_id}/events
  - 线程令牌用量：GET /api/threads/{thread_id}/token-usage
  - 全局运行令牌用量：GET /api/token-usage/runs

```mermaid
sequenceDiagram
participant Client as "客户端"
participant Router as "thread_runs.py"
participant Services as "services.py"
participant Deps as "deps.py"
participant Bridge as "StreamBridge"
participant Manager as "RunManager"
Client->>Router : POST /api/threads/{thread_id}/runs/stream
Router->>Services : start_run(...)
Services->>Deps : get_run_context/get_run_manager/get_stream_bridge
Services->>Manager : create_or_reject(...)
Services->>Bridge : subscribe(run_id)
Services-->>Router : StreamingResponse
Router-->>Client : SSE事件流
Client->>Router : POST /api/threads/{thread_id}/runs/{run_id}/cancel
Router->>Manager : cancel(run_id, action)
Manager-->>Router : 状态更新
Router-->>Client : 202/204
```

**图表来源**
- [thread_runs.py:140-333](file://agent-demo/backend/app/gateway/routers/thread_runs.py#L140-L333)
- [runs.py:35-90](file://agent-demo/backend/app/gateway/routers/runs.py#L35-L90)
- [services.py:288-394](file://agent-demo/backend/app/gateway/services.py#L288-L394)
- [deps.py:257-296](file://agent-demo/backend/app/gateway/deps.py#L257-L296)

**章节来源**
- [thread_runs.py:140-487](file://agent-demo/backend/app/gateway/routers/thread_runs.py#L140-L487)
- [runs.py:35-144](file://agent-demo/backend/app/gateway/routers/runs.py#L35-L144)

### Artifacts API（产物访问）
- 路由前缀：/api/threads/{thread_id}/artifacts
- 功能：
  - 获取产物文件：GET /api/threads/{thread_id}/artifacts/{path:path}
  - 支持 .skill 归档内文件提取与预览
  - 自动识别 MIME 类型与内容类型，主动内容（HTML/XHTML/SVG）强制下载
  - 文本文件可内联显示，二进制文件可选择下载
  - 查询参数 download 强制下载
- 安全：
  - 虚拟路径解析与路径遍历检测
  - 对 .skill 成员大小限制，防止过大文件导致内存压力

```mermaid
flowchart TD
Req["请求 /api/threads/{thread_id}/artifacts/{path}"] --> SkillCheck{"是否 .skill 内部路径?"}
SkillCheck --> |是| Extract["解压并读取内部文件(带大小限制)"]
SkillCheck --> |否| Resolve["解析虚拟路径为实际文件"]
Resolve --> Exists{"文件存在且为文件?"}
Exists --> |否| Err404["404 未找到"]
Exists --> |是| Mime["检测MIME类型"]
Mime --> ForceDL{"强制下载或主动内容?"}
ForceDL --> |是| DL["FileResponse/Attachment"]
ForceDL --> |否| Text{"文本类型?"}
Text --> |是| PT["PlainTextResponse"]
Text --> |否| Bin["字节流响应(可内联)"]
```

**图表来源**
- [artifacts.py:99-203](file://agent-demo/backend/app/gateway/routers/artifacts.py#L99-L203)

**章节来源**
- [artifacts.py:99-203](file://agent-demo/backend/app/gateway/routers/artifacts.py#L99-L203)

### 认证与授权机制
- 全局认证中间件（Fail-Closed）：
  - 非公开路径必须具备有效 access_token Cookie
  - 严格 JWT 校验，失败返回 401，错误码细化
  - 成功后将用户信息写入 request.state.user 与运行时上下文
- CSRF 中间件（Double Submit Cookie）：
  - 仅对 POST/PUT/DELETE/PATCH 生效
  - 认证端点允许同源或显式 CORS 配置来源
  - 认证成功后设置 CSRF Cookie
- 授权装饰器：
  - require_permission(resource, action, owner_check, require_existing)
  - owner_check 基于 ThreadMetaStore.check_access，支持“已删除线程不可重定向”等边界
- 权限集合：
  - threads:read/write/delete
  - runs:create/read/cancel

```mermaid
classDiagram
class AuthMiddleware {
+dispatch(request, call_next)
-_is_public(path)
-内部用户优先
}
class CSRFMiddleware {
+dispatch(request, call_next)
-should_check_csrf()
-is_allowed_auth_origin()
-生成CSRF Cookie
}
class AuthZ {
+require_permission(resource, action, owner_check, require_existing)
+require_auth(func)
+AuthContext
}
class Permissions {
+THREADS_READ
+THREADS_WRITE
+THREADS_DELETE
+RUNS_CREATE
+RUNS_READ
+RUNS_CANCEL
}
AuthMiddleware --> AuthZ : "配合使用"
CSRFMiddleware --> AuthZ : "配合使用"
AuthZ --> Permissions : "权限常量"
```

**图表来源**
- [auth_middleware.py:53-128](file://agent-demo/backend/app/gateway/auth_middleware.py#L53-L128)
- [csrf_middleware.py:174-230](file://agent-demo/backend/app/gateway/csrf_middleware.py#L174-L230)
- [authz.py:48-119](file://agent-demo/backend/app/gateway/authz.py#L48-L119)

**章节来源**
- [auth_middleware.py:53-128](file://agent-demo/backend/app/gateway/auth_middleware.py#L53-L128)
- [csrf_middleware.py:174-230](file://agent-demo/backend/app/gateway/csrf_middleware.py#L174-L230)
- [authz.py:197-302](file://agent-demo/backend/app/gateway/authz.py#L197-L302)

## 依赖关系分析
- 依赖注入：
  - 所有运行时单例（StreamBridge、RunManager、Checkpointer、RunEventStore、RunStore、ThreadStore）通过 app.state 注入，路由层通过 deps.py 提供 getter
  - AppConfig 通过 get_config 每次请求动态解析，支持热重载
- 运行时初始化：
  - lifespan 中初始化数据库引擎、检查点、存储、事件存储、RunManager，并在关闭时进行“在途运行”排空
- 运行生命周期：
  - start_run 统一构建 RunnableConfig、合并上下文、注入用户身份、创建后台任务
  - sse_consumer 与 wait_for_run_completion 共享断开连接语义

```mermaid
graph LR
DEPS["deps.py<br/>依赖注入"] --> SB["StreamBridge"]
DEPS --> RM["RunManager"]
DEPS --> CKPT["Checkpointer"]
DEPS --> RES["RunEventStore"]
DEPS --> RS["RunStore"]
DEPS --> TS["ThreadStore"]
SVC["services.py<br/>start_run/sse_consumer"] --> SB
SVC --> RM
SVC --> CKPT
SVC --> RES
SVC --> RS
SVC --> TS
```

**图表来源**
- [deps.py:244-296](file://agent-demo/backend/app/gateway/deps.py#L244-L296)
- [services.py:288-394](file://agent-demo/backend/app/gateway/services.py#L288-L394)

**章节来源**
- [deps.py:108-237](file://agent-demo/backend/app/gateway/deps.py#L108-L237)
- [services.py:288-476](file://agent-demo/backend/app/gateway/services.py#L288-L476)

## 性能考虑
- SSE 事件流：
  - 使用心跳哨兵确保长轮询场景下的及时唤醒
  - on_disconnect 支持 cancel/continue，避免僵尸任务占用资源
- 检查点与状态：
  - 状态派生基于检查点元数据，避免额外查询
  - 历史读取仅在最新检查点包含消息，减少冗余传输
- 启动与关闭：
  - 在 lifespan 中预热 tiktoken 缓存，避免首次请求阻塞
  - 关闭阶段先排空在途运行，再关闭检查点池，防止连接池提前关闭导致写入失败
- 线程迁移：
  - 首次启动后迁移“无认证”时代的孤儿线程元数据，保证数据一致性

**章节来源**
- [app.py:185-203](file://agent-demo/backend/app/gateway/app.py#L185-L203)
- [services.py:408-476](file://agent-demo/backend/app/gateway/services.py#L408-L476)
- [app.py:146-161](file://agent-demo/backend/app/gateway/app.py#L146-L161)

## 故障排除指南
- 认证相关
  - 401 未认证：缺少 access_token 或 JWT 校验失败
  - 403 CSRF 失败：缺失或不匹配的 X-CSRF-Token
  - 403 权限不足：缺少 resource:action 权限
- 运行相关
  - 409 冲突：并发策略冲突或已有运行
  - 501 不支持：并发策略不受支持
  - 404 线程/运行不存在：owner_check 且线程不存在或不属于当前用户
- 文件访问
  - 400 路径无效：请求路径不是文件或包含路径遍历
  - 404 文件不存在：归档内文件名错误或路径错误
  - 413 报错：.skill 成员超过大小限制
- 健康检查
  - /health 返回 {"status":"healthy","service":"agent-demo-gateway"}

**章节来源**
- [auth_middleware.py:84-116](file://agent-demo/backend/app/gateway/auth_middleware.py#L84-L116)
- [csrf_middleware.py:189-204](file://agent-demo/backend/app/gateway/csrf_middleware.py#L189-L204)
- [authz.py:259-296](file://agent-demo/backend/app/gateway/authz.py#L259-L296)
- [services.py:338-342](file://agent-demo/backend/app/gateway/services.py#L338-L342)
- [artifacts.py:180-202](file://agent-demo/backend/app/gateway/routers/artifacts.py#L180-L202)
- [app.py:412-420](file://agent-demo/backend/app/gateway/app.py#L412-L420)

## 结论
该网关 API 以 FastAPI 为基础，结合严格的认证授权与中间件链，提供了与 LangGraph 平台兼容的运行生命周期接口，并扩展了线程管理、产物访问与令牌用量统计等能力。通过依赖注入与运行时初始化，系统在安全性与可维护性之间取得平衡，适合在生产环境中部署与集成。

## 附录

### API 端点一览（摘要）
- Threads API
  - POST /api/threads
  - POST /api/threads/search
  - GET /api/threads/{thread_id}
  - PATCH /api/threads/{thread_id}
  - DELETE /api/threads/{thread_id}
  - GET /api/threads/{thread_id}/state
  - POST /api/threads/{thread_id}/state
  - POST /api/threads/{thread_id}/history
- Stateless Runs API
  - POST /api/runs/stream
  - POST /api/runs/wait
  - GET /api/runs/{run_id}/messages
  - GET /api/runs/{run_id}/feedback
- Thread Runs API
  - POST /api/threads/{thread_id}/runs
  - POST /api/threads/{thread_id}/runs/stream
  - POST /api/threads/{thread_id}/runs/wait
  - GET /api/threads/{thread_id}/runs
  - GET /api/threads/{thread_id}/runs/{run_id}
  - POST /api/threads/{thread_id}/runs/{run_id}/cancel
  - GET /api/threads/{thread_id}/runs/{run_id}/join
  - GET /api/threads/{thread_id}/runs/{run_id}/stream
  - GET /api/threads/{thread_id}/messages
  - GET /api/threads/{thread_id}/runs/{run_id}/messages
  - GET /api/threads/{thread_id}/runs/{run_id}/events
  - GET /api/threads/{thread_id}/token-usage
  - GET /api/token-usage/runs
- Artifacts API
  - GET /api/threads/{thread_id}/artifacts/{path:path}

**章节来源**
- [threads.py:212-661](file://agent-demo/backend/app/gateway/routers/threads.py#L212-L661)
- [runs.py:35-144](file://agent-demo/backend/app/gateway/routers/runs.py#L35-L144)
- [thread_runs.py:140-487](file://agent-demo/backend/app/gateway/routers/thread_runs.py#L140-L487)
- [artifacts.py:99-203](file://agent-demo/backend/app/gateway/routers/artifacts.py#L99-L203)

### 客户端集成要点与最佳实践
- 认证
  - 登录后保存 access_token Cookie；后续请求自动由 AuthMiddleware 校验
  - CSRF：对 POST/PUT/DELETE/PATCH 请求需携带 X-CSRF-Token，且与 Set-Cookie 中的 CSRF Cookie 匹配
- 运行
  - 使用 /api/threads/{thread_id}/runs/stream 获取实时事件流；使用 Last-Event-ID 支持断点续传
  - on_disconnect 控制断开连接后的行为（cancel/continue）
  - wait 路径用于非流式等待完成，避免代理超时导致的半成品响应
- 线程
  - 若未提供 thread_id，stateless runs 将自动生成临时线程；若提供则复用历史
  - 使用 /api/threads/{thread_id}/state 更新标题等元信息
- 产物
  - 使用 download 参数强制下载；主动内容（HTML/XHTML/SVG）默认下载
  - .skill 归档内的文件可通过 “xxx.skill/文件名” 访问

**章节来源**
- [auth_middleware.py:76-128](file://agent-demo/backend/app/gateway/auth_middleware.py#L76-L128)
- [csrf_middleware.py:180-221](file://agent-demo/backend/app/gateway/csrf_middleware.py#L180-L221)
- [services.py:396-476](file://agent-demo/backend/app/gateway/services.py#L396-L476)
- [artifacts.py:138-203](file://agent-demo/backend/app/gateway/routers/artifacts.py#L138-L203)