# LangGraph兼容API

<cite>
**本文引用的文件**
- [runs.py](file://agent-demo/backend/app/gateway/routers/runs.py)
- [threads.py](file://agent-demo/backend/app/gateway/routers/threads.py)
- [artifacts.py](file://agent-demo/backend/app/gateway/routers/artifacts.py)
- [suggestions.py](file://agent-demo/backend/app/gateway/routers/suggestions.py)
- [thread_runs.py](file://agent-demo/backend/app/gateway/routers/thread_runs.py)
- [app.py](file://agent-demo/backend/app/gateway/app.py)
- [mock-api.ts](file://agent-demo/frontend/tests/e2e/utils/mock-api.ts)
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
本文件为 LangGraph 兼容 API 的完整技术文档，覆盖 Runs API、Threads API、Artifacts API 和 Suggestions API 的所有端点。文档详细说明每个 API 的 HTTP 方法、URL 路径、请求参数、响应格式与错误码，并结合仓库中的真实路由实现进行说明。同时解释 LangGraph 协议的兼容性实现（消息序列化、状态管理、SSE 流式响应），并提供客户端集成指南与最佳实践建议。

## 项目结构
LangGraph 兼容 API 由后端 FastAPI 路由模块提供，统一挂载在网关应用中，分别对应以下模块：
- Runs API：无上下文线程的运行（自动创建临时线程）或等待完成
- Threads API：线程的创建、查询、状态读取与历史回溯
- Thread Runs API：基于已有线程的运行创建、流式输出、取消等
- Artifacts API：按线程访问生成的工件文件
- Suggestions API：基于对话上下文生成后续问题建议

```mermaid
graph TB
subgraph "网关应用"
A["/api/runs<br/>Runs API"]
B["/api/threads<br/>Threads API"]
C["/api/threads/{thread_id}/runs<br/>Thread Runs API"]
D["/api/threads/{thread_id}/artifacts/{path}<br/>Artifacts API"]
E["/api/threads/{thread_id}/suggestions<br/>Suggestions API"]
end
A --> C
B --> C
B --> D
B --> E
```

图表来源
- [app.py:367-409](file://agent-demo/backend/app/gateway/app.py#L367-L409)
- [runs.py](file://agent-demo/backend/app/gateway/routers/runs.py#L24)
- [threads.py](file://agent-demo/backend/app/gateway/routers/threads.py#L32)
- [thread_runs.py](file://agent-demo/backend/app/gateway/routers/thread_runs.py#L30)
- [artifacts.py](file://agent-demo/backend/app/gateway/routers/artifacts.py#L15)
- [suggestions.py](file://agent-demo/backend/app/gateway/routers/suggestions.py#L16)

章节来源
- [app.py:367-409](file://agent-demo/backend/app/gateway/app.py#L367-L409)

## 核心组件
- Runs API：提供无上下文的运行创建与等待，支持 SSE 流式返回；可选地复用或创建线程以保留历史
- Threads API：提供线程生命周期管理、状态读取、历史回溯、元数据更新与删除
- Thread Runs API：在指定线程上创建运行、流式输出事件、等待完成、取消运行、加入现有运行流
- Artifacts API：按线程访问生成的工件文件，支持下载与内联显示，含 .skill 归档文件提取
- Suggestions API：根据最近对话生成后续问题建议，解析模型输出并清洗

章节来源
- [runs.py:27-144](file://agent-demo/backend/app/gateway/routers/runs.py#L27-L144)
- [threads.py:246-661](file://agent-demo/backend/app/gateway/routers/threads.py#L246-L661)
- [thread_runs.py:140-487](file://agent-demo/backend/app/gateway/routers/thread_runs.py#L140-L487)
- [artifacts.py:99-203](file://agent-demo/backend/app/gateway/routers/artifacts.py#L99-L203)
- [suggestions.py:125-169](file://agent-demo/backend/app/gateway/routers/suggestions.py#L125-L169)

## 架构总览
LangGraph 兼容 API 基于 FastAPI 路由，通过依赖注入获取运行管理器、事件存储、检查点器等服务，确保与 LangGraph 平台协议一致的 SSE 事件格式与资源定位头。前端可通过 SDK 的 useStream 钩子直接消费流式事件。

```mermaid
sequenceDiagram
participant 客户端 as "客户端"
participant 网关 as "FastAPI 路由"
participant 运行管理 as "RunManager"
participant 桥接 as "StreamBridge"
participant 检查点 as "Checkpointer"
客户端->>网关 : POST /api/threads/{thread_id}/runs/stream
网关->>运行管理 : start_run(...)
运行管理-->>网关 : 返回 RunRecord
网关->>桥接 : sse_consumer(bridge, record, request, run_mgr)
桥接-->>客户端 : text/event-streamSSE
note over 客户端,网关 : Content-Location 头指向 /api/threads/{thread_id}/runs/{run_id}
客户端->>网关 : GET /api/threads/{thread_id}/runs/{run_id}/join
网关->>桥接 : sse_consumer(...) 继续流
客户端->>网关 : POST /api/threads/{thread_id}/runs/{run_id}/cancel
网关->>运行管理 : cancel(run_id, action)
运行管理-->>网关 : 取消结果
网关-->>客户端 : 202 或 204
```

图表来源
- [thread_runs.py:148-280](file://agent-demo/backend/app/gateway/routers/thread_runs.py#L148-L280)

## 详细组件分析

### Runs API
- 前缀：/api/runs
- 作用：无上下文运行（自动创建临时线程）或等待完成；也可复用传入的 thread_id 以保留历史
- 关键端点
  - POST /api/runs/stream
    - 请求体：RunCreateRequest（见下表）
    - 响应：SSE 流，媒体类型 text/event-stream，包含 Content-Location 头
    - 错误：403/404/500（权限不足、未找到、内部错误）
  - POST /api/runs/wait
    - 请求体：RunCreateRequest
    - 响应：最终状态对象（序列化后的通道值）或状态+错误信息
    - 错误：403/404/500
  - GET /api/runs/{run_id}/messages
    - 查询：limit、before_seq、after_seq
    - 响应：{ data: [...], has_more: bool }
    - 错误：404（未找到）
  - GET /api/runs/{run_id}/feedback
    - 响应：反馈列表
    - 错误：404（未找到）

请求体 RunCreateRequest（部分字段）
- assistant_id: 字符串（可选）
- input: 对象（可选）
- command: 对象（可选）
- metadata: 对象（可选）
- config: 对象（可选）
- context: 对象（可选）
- webhook: 字符串（可选）
- stream_mode: 字符串或数组（可选）
- stream_subgraphs: 布尔（默认 false）
- stream_resumable: 布尔（可选）
- on_disconnect: "cancel"|"continue"（默认 "cancel"）
- on_completion: "delete"|"keep"（默认 "keep"）
- multitask_strategy: "reject"|"rollback"|"interrupt"|"enqueue"（默认 "reject"）
- after_seconds: 数字（可选）
- if_not_exists: "reject"|"create"（默认 "create"）
- feedback_keys: 字符串数组（可选）

响应 RunResponse（部分字段）
- run_id: 字符串
- thread_id: 字符串
- status: 字符串
- metadata: 对象
- kwargs: 对象
- multitask_strategy: 字符串
- created_at/updated_at: ISO 时间字符串
- token 使用统计：多个整数字段

章节来源
- [runs.py:27-144](file://agent-demo/backend/app/gateway/routers/runs.py#L27-L144)

### Threads API
- 前缀：/api/threads
- 作用：线程生命周期管理、状态读取、历史回溯、元数据更新与删除
- 关键端点
  - POST /api/threads
    - 请求体：ThreadCreateRequest
    - 响应：ThreadResponse
    - 错误：500（创建失败）、400（非法元数据过滤）
  - POST /api/threads/search
    - 请求体：ThreadSearchRequest
    - 响应：ThreadResponse 数组
    - 错误：400（非法元数据过滤）
  - PATCH /api/threads/{thread_id}
    - 请求体：ThreadPatchRequest
    - 响应：ThreadResponse
    - 错误：404/500
  - DELETE /api/threads/{thread_id}
    - 响应：ThreadDeleteResponse
    - 错误：422/500
  - GET /api/threads/{thread_id}
    - 响应：ThreadResponse（状态由检查点推导）
    - 错误：404/500
  - GET /api/threads/{thread_id}/state
    - 响应：ThreadStateResponse（values 已序列化）
    - 错误：404/500
  - POST /api/threads/{thread_id}/state
    - 请求体：ThreadStateUpdateRequest
    - 响应：ThreadStateResponse
    - 错误：404/500
  - POST /api/threads/{thread_id}/history
    - 请求体：ThreadHistoryRequest
    - 响应：HistoryEntry 数组
    - 错误：500

请求体 ThreadCreateRequest
- thread_id: 字符串（可选，自动生成）
- assistant_id: 字符串（可选）
- metadata: 对象（可选）

请求体 ThreadSearchRequest
- metadata: 对象（精确匹配过滤）
- limit: 整数（1..1000，默认 100）
- offset: 整数（>=0，默认 0）
- status: 字符串（可选）

请求体 ThreadPatchRequest
- metadata: 对象（合并写入）

请求体 ThreadStateUpdateRequest
- values: 对象（可选，合并到通道值）
- checkpoint_id: 字符串（可选，从指定检查点分支）
- checkpoint: 对象（可选，完整检查点）
- as_node: 字符串（可选，作为节点身份更新）

响应 ThreadResponse
- thread_id: 字符串
- status: 字符串（idle/busy/interrupted/error）
- created_at/updated_at: ISO 时间字符串
- metadata: 对象
- values: 对象（当前通道值，已序列化）
- interrupts: 对象

响应 ThreadStateResponse
- values: 对象（当前通道值，已序列化）
- next: 字符串数组（待执行任务名）
- metadata: 对象
- checkpoint: 对象（含 id/ts）
- checkpoint_id/parent_checkpoint_id: 字符串
- created_at: 字符串
- tasks: 任务详情数组

响应 HistoryEntry
- checkpoint_id: 字符串
- parent_checkpoint_id: 字符串
- metadata: 对象
- values: 对象（标题/线程数据等）
- created_at: 字符串
- next: 字符串数组

章节来源
- [threads.py:246-661](file://agent-demo/backend/app/gateway/routers/threads.py#L246-L661)

### Thread Runs API
- 前缀：/api/threads/{thread_id}/runs
- 作用：在线程上创建运行、流式输出、等待完成、取消、加入现有运行流
- 关键端点
  - POST /api/threads/{thread_id}/runs
    - 请求体：RunCreateRequest
    - 响应：RunResponse
    - 错误：403/404/500
  - POST /api/threads/{thread_id}/runs/stream
    - 响应：SSE 流，包含 Content-Location 头
    - 错误：403/404/500
  - POST /api/threads/{thread_id}/runs/wait
    - 响应：最终状态对象或状态+错误
    - 错误：403/404/500
  - GET /api/threads/{thread_id}/runs
    - 响应：RunResponse 数组
    - 错误：403/404/500
  - GET /api/threads/{thread_id}/runs/{run_id}
    - 响应：RunResponse
    - 错误：404
  - POST /api/threads/{thread_id}/runs/{run_id}/cancel
    - 查询：action（interrupt|rollback，默认 interrupt），wait（0|1，默认 0）
    - 响应：202 或 204
    - 错误：404/409
  - GET /api/threads/{thread_id}/runs/{run_id}/join
    - 响应：SSE 流
    - 错误：404/409
  - GET|POST /api/threads/{thread_id}/runs/{run_id}/stream
    - GET：加入现有运行流
    - POST：取消后再流（action/interrupt/rollback；wait 控制是否阻塞）
    - 响应：SSE 流或 204
    - 错误：404/409

消息与事件
- GET /api/threads/{thread_id}/messages
  - 响应：消息数组（带每轮最后一条 AI 消息的反馈）
  - 错误：403/404/500
- GET /api/threads/{thread_id}/runs/{run_id}/messages
  - 查询：limit、before_seq、after_seq
  - 响应：{ data: [...], has_more: bool }
  - 错误：403/404/500
- GET /api/threads/{thread_id}/runs/{run_id}/events
  - 查询：event_types（逗号分隔）、limit
  - 响应：事件数组
  - 错误：403/404/500

令牌用量
- GET /api/threads/{thread_id}/token-usage
  - 查询：include_active（是否包含运行中快照）
  - 响应：ThreadTokenUsageResponse
  - 错误：403/404/500
- GET /api/token-usage/runs
  - 查询：start_date、end_date、offset、limit
  - 响应：RunTokenUsageListResponse
  - 错误：403/404/500

请求体 RunCreateRequest（部分字段）
- assistant_id: 字符串（可选）
- input: 对象（可选）
- command: 对象（可选）
- metadata: 对象（可选）
- config: 对象（可选）
- context: 对象（可选）
- webhook: 字符串（可选）
- checkpoint_id: 字符串（可选）
- checkpoint: 对象（可选）
- interrupt_before/interrupt_after: 字符串数组或 "*"（可选）
- stream_mode: 字符串或数组（可选）
- stream_subgraphs: 布尔（默认 false）
- stream_resumable: 布尔（可选）
- on_disconnect: "cancel"|"continue"（默认 "cancel"）
- on_completion: "delete"|"keep"（默认 "keep"）
- multitask_strategy: "reject"|"rollback"|"interrupt"|"enqueue"（默认 "reject"）
- after_seconds: 数字（可选）
- if_not_exists: "create"|"reject"（默认 "create"）
- feedback_keys: 字符串数组（可选）

响应 RunResponse（部分字段）
- run_id/thread_id/status: 字符串
- metadata/kwargs: 对象
- multitask_strategy: 字符串
- created_at/updated_at: ISO 时间字符串
- token 使用统计：多个整数字段

章节来源
- [thread_runs.py:140-487](file://agent-demo/backend/app/gateway/routers/thread_runs.py#L140-L487)

### Artifacts API
- 前缀：/api/threads/{thread_id}/artifacts
- 作用：按线程访问生成的工件文件，支持下载与内联显示，含 .skill 归档文件提取
- 关键端点
  - GET /api/threads/{thread_id}/artifacts/{path}
    - 查询：download（布尔，强制下载）
    - 响应：FileResponse 或 PlainTextResponse 或 Response（根据内容类型）
    - 错误：400（路径无效/非文件）、403（路径穿越）、404（未找到）、500（内部错误）
- 行为要点
  - 自动识别 MIME 类型，对文本文件内联显示，二进制文件可选择下载
  - 对于 active 内容（HTML/XHTML/SVG）强制下载
  - 支持 .skill 归档内的文件提取，限制单成员最大大小
  - 缓存策略：.skill 成员提取结果缓存 5 分钟

章节来源
- [artifacts.py:99-203](file://agent-demo/backend/app/gateway/routers/artifacts.py#L99-L203)

### Suggestions API
- 前缀：/api/threads/{thread_id}/suggestions
- 作用：基于最近对话生成后续问题建议
- 关键端点
  - POST /api/threads/{thread_id}/suggestions
    - 请求体：SuggestionsRequest
    - 响应：SuggestionsResponse
    - 错误：403/404/500
- 行为要点
  - 将消息格式化为纯文本对话串
  - 使用系统指令要求模型输出 JSON 数组字符串
  - 清洗思考块<think>与 Markdown 代码围栏，解析 JSON 列表
  - 输出截断至 n 条建议（1..5）

请求体 SuggestionsRequest
- messages: 消息数组（role/content）
- n: 整数（1..5，默认 3）
- model_name: 字符串（可选）

响应 SuggestionsResponse
- suggestions: 字符串数组

章节来源
- [suggestions.py:125-169](file://agent-demo/backend/app/gateway/routers/suggestions.py#L125-L169)

## 依赖关系分析
- 路由注册：网关应用将各路由挂载到统一前缀下，形成清晰的命名空间隔离
- 依赖注入：各端点通过依赖注入获取运行管理器、事件存储、检查点器、流桥接等服务
- 协议兼容：SSE 事件格式与 Content-Location 头遵循 LangGraph 平台协议，保证 SDK 兼容

```mermaid
graph LR
R["runs.py"] --> TR["thread_runs.py"]
T["threads.py"] --> TR
T --> AR["artifacts.py"]
T --> SG["suggestions.py"]
APP["app.py"] --> R
APP --> T
APP --> TR
APP --> AR
APP --> SG
```

图表来源
- [app.py:367-409](file://agent-demo/backend/app/gateway/app.py#L367-L409)
- [runs.py](file://agent-demo/backend/app/gateway/routers/runs.py#L24)
- [threads.py](file://agent-demo/backend/app/gateway/routers/threads.py#L32)
- [thread_runs.py](file://agent-demo/backend/app/gateway/routers/thread_runs.py#L30)
- [artifacts.py](file://agent-demo/backend/app/gateway/routers/artifacts.py#L15)
- [suggestions.py](file://agent-demo/backend/app/gateway/routers/suggestions.py#L16)

章节来源
- [app.py:367-409](file://agent-demo/backend/app/gateway/app.py#L367-L409)

## 性能考量
- SSE 流式输出：使用 StreamingResponse，设置合适的缓存控制与连接保持头，避免 Nginx/反向代理缓冲
- 状态序列化：通道值在返回前进行序列化，确保消息对象转为 JSON 安全结构，减少前端解析成本
- 历史回溯：历史接口仅在最新检查点携带消息，避免重复传输，降低带宽占用
- .skill 归档：成员读取带大小上限与分块读取，防止内存膨胀与超时
- 令牌用量聚合：支持按线程汇总与按运行列表分页查询，便于监控与审计

## 故障排查指南
- 403 权限不足
  - 确认用户对线程/运行有相应权限（读/写/取消）
- 404 未找到
  - 线程、运行或工件路径不存在；检查 thread_id/run_id/path 是否正确
- 409 冲突
  - 取消运行时，若运行不在当前工作器或状态不可取消，会返回 409
- 413 资源过大
  - .skill 成员超过大小限制；请压缩或拆分归档
- 500 内部错误
  - 检查检查点器、事件存储、文件系统权限与路径解析逻辑

章节来源
- [thread_runs.py:225-257](file://agent-demo/backend/app/gateway/routers/thread_runs.py#L225-L257)
- [artifacts.py:50-63](file://agent-demo/backend/app/gateway/routers/artifacts.py#L50-L63)

## 结论
LangGraph 兼容 API 在后端实现了与 LangGraph 平台一致的协议与资源模型，覆盖了运行、线程、工件与建议的核心能力。通过标准化的 SSE 流与序列化机制，前端 SDK 可无缝对接。建议在生产环境中关注权限控制、流式连接配置与 .skill 归档的大小限制。

## 附录

### 客户端集成指南与最佳实践
- 使用 SDK 的 useStream 钩子订阅 /api/threads/{thread_id}/runs/stream 或 /api/threads/{thread_id}/runs/{run_id}/join
- 订阅前先调用 POST /api/threads/{thread_id}/runs 创建运行，再开启流
- 取消运行时优先使用 POST /api/threads/{thread_id}/runs/{run_id}/cancel，必要时配合 action=rollback
- 访问工件时注意 active 内容强制下载，避免脚本执行风险
- 生成建议时提供最近对话 messages，n 控制建议数量，避免过长 JSON 解析失败

章节来源
- [mock-api.ts:92-183](file://agent-demo/frontend/tests/e2e/utils/mock-api.ts#L92-L183)