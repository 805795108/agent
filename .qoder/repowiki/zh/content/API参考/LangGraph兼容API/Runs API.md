# Runs API

<cite>
**本文引用的文件**
- [runs.py](file://agent-demo/backend/app/gateway/routers/runs.py)
- [thread_runs.py](file://agent-demo/backend/app/gateway/routers/thread_runs.py)
- [services.py](file://agent-demo/backend/app/gateway/services.py)
- [stream_bridge_config.py](file://agent-demo/backend/packages/harness/agent_demo/config/stream_bridge_config.py)
- [test_cancel_run_idempotent.py](file://agent-demo/backend/tests/test_cancel_run_idempotent.py)
- [test_runtime_lifecycle_e2e.py](file://agent-demo/backend/tests/test_runtime_lifecycle_e2e.py)
- [test_openapi_operation_ids.py](file://agent-demo/backend/tests/test_openapi_operation_ids.py)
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
本文件为 Runs API 的完整技术文档，覆盖代理运行（Run）的生命周期管理与事件流式传输机制。内容包括：
- 全部端点的 HTTP 方法、URL 路径、请求参数、响应格式与错误码
- Run 对象状态流转与事件序列化规范
- SSE 流式传输协议与断连处理策略
- 客户端 SDK 使用建议与错误处理策略
- 生命周期示例与端到端时序图

## 项目结构
Runs API 的实现由三层组成：
- 路由层：定义 HTTP 接口与权限校验
- 服务层：封装运行创建、SSE 格式化、等待完成等业务逻辑
- 配置层：流桥接（StreamBridge）类型与缓冲大小等配置

```mermaid
graph TB
subgraph "路由层"
R1["/api/runs/*<br/>无状态运行接口"]
R2["/api/threads/{thread_id}/runs/*<br/>有线程运行接口"]
end
subgraph "服务层"
S1["start_run<br/>创建并启动后台任务"]
S2["sse_consumer<br/>SSE 事件生成器"]
S3["wait_for_run_completion<br/>等待完成并处理断连"]
end
subgraph "配置层"
C1["StreamBridgeConfig<br/>内存/Redis 桥接配置"]
end
R1 --> S1
R2 --> S1
S1 --> S2
S1 --> S3
S2 --> C1
S3 --> C1
```

图表来源
- [runs.py:1-144](file://agent-demo/backend/app/gateway/routers/runs.py#L1-L144)
- [thread_runs.py:1-487](file://agent-demo/backend/app/gateway/routers/thread_runs.py#L1-L487)
- [services.py:1-476](file://agent-demo/backend/app/gateway/services.py#L1-L476)
- [stream_bridge_config.py:1-50](file://agent-demo/backend/packages/harness/agent_demo/config/stream_bridge_config.py#L1-L50)

章节来源
- [runs.py:1-144](file://agent-demo/backend/app/gateway/routers/runs.py#L1-L144)
- [thread_runs.py:1-487](file://agent-demo/backend/app/gateway/routers/thread_runs.py#L1-L487)
- [services.py:1-476](file://agent-demo/backend/app/gateway/services.py#L1-L476)
- [stream_bridge_config.py:1-50](file://agent-demo/backend/packages/harness/agent_demo/config/stream_bridge_config.py#L1-L50)

## 核心组件
- 运行创建与启动：统一入口在服务层，负责参数归一化、上下文注入、并发策略、模型白名单校验与后台任务调度。
- SSE 事件生成：将内部事件桥接为标准 SSE 文本帧，支持心跳与结束标记。
- 断连处理：根据 on_disconnect 策略决定是否取消后台任务或继续执行。
- 等待完成：非流式等待直到终端事件，同时遵循断连语义。

章节来源
- [services.py:288-394](file://agent-demo/backend/app/gateway/services.py#L288-L394)
- [services.py:396-476](file://agent-demo/backend/app/gateway/services.py#L396-L476)

## 架构总览
Runs API 的关键交互如下：

```mermaid
sequenceDiagram
participant Client as "客户端"
participant Router as "路由层"
participant Service as "服务层"
participant Bridge as "事件桥接"
participant Worker as "运行管理器"
Client->>Router : "POST /api/threads/{thread_id}/runs/stream"
Router->>Service : "start_run(...)"
Service->>Worker : "创建并启动后台任务"
Worker-->>Bridge : "发布事件"
Router->>Client : "200 text/event-stream"
loop "SSE 订阅"
Client->>Router : "GET /api/threads/{thread_id}/runs/{run_id}/join"
Router->>Service : "sse_consumer(...)"
Service->>Bridge : "subscribe(run_id)"
Bridge-->>Service : "事件/心跳/结束"
Service-->>Client : "SSE 帧"
end
Client->>Router : "POST /api/threads/{thread_id}/runs/{run_id}/cancel"
Router->>Worker : "cancel(run_id, action)"
Worker-->>Client : "202 或 204"
```

图表来源
- [thread_runs.py:140-173](file://agent-demo/backend/app/gateway/routers/thread_runs.py#L140-L173)
- [thread_runs.py:225-257](file://agent-demo/backend/app/gateway/routers/thread_runs.py#L225-L257)
- [thread_runs.py:260-280](file://agent-demo/backend/app/gateway/routers/thread_runs.py#L260-L280)
- [services.py:396-428](file://agent-demo/backend/app/gateway/services.py#L396-L428)

## 详细组件分析

### 无状态运行接口（/api/runs）
- 创建并流式输出
  - 方法与路径：POST /api/runs/stream
  - 请求体：RunCreateRequest（见“请求参数”小节）
  - 响应：text/event-stream；包含 Content-Location 头指向对应 /api/threads/{thread_id}/runs/{run_id}
  - 权限：runs:create
  - 行为：若请求体未提供 thread_id，则自动生成临时线程；否则复用已有线程以保留历史
- 等待完成
  - 方法与路径：POST /api/runs/wait
  - 行为：创建运行后阻塞直至完成，返回最终状态或错误信息
  - 返回：最终通道值（序列化）或 {status, error}

章节来源
- [runs.py:35-57](file://agent-demo/backend/app/gateway/routers/runs.py#L35-L57)
- [runs.py:60-89](file://agent-demo/backend/app/gateway/routers/runs.py#L60-L89)

### 有线程运行接口（/api/threads/{thread_id}/runs）
- 创建运行
  - 方法与路径：POST /api/threads/{thread_id}/runs
  - 请求体：RunCreateRequest
  - 响应：RunResponse（包含 run_id、thread_id、状态、计数等）
  - 权限：runs:create（owner_check）
- 流式输出
  - 方法与路径：POST /api/threads/{thread_id}/runs/stream
  - 响应：text/event-stream；Content-Location 指向资源 URL
- 等待完成
  - 方法与路径：POST /api/threads/{thread_id}/runs/wait
  - 行为：阻塞至完成，返回最终通道值或状态/错误
- 列表与详情
  - GET /api/threads/{thread_id}/runs → 返回该线程下所有运行列表
  - GET /api/threads/{thread_id}/runs/{run_id} → 返回指定运行详情
- 取消运行
  - POST /api/threads/{thread_id}/runs/{run_id}/cancel
  - 查询参数：
    - action: interrupt（中断并保留当前检查点）或 rollback（回滚到预运行状态）
    - wait: true/false（取消后是否阻塞等待完成）
  - 响应：202（立即返回）或 204（等待完成后返回）
- 加入现有运行流
  - GET /api/threads/{thread_id}/runs/{run_id}/join → 直接加入现有运行的 SSE 流
  - POST /api/threads/{thread_id}/runs/{run_id}/stream → 可选先取消再流式（action/interrupt/rollback；wait 控制是否等待）
- 消息与事件
  - GET /api/threads/{thread_id}/runs/{run_id}/messages → 分页消息列表
  - GET /api/threads/{thread_id}/runs/{run_id}/events → 审计/调试用事件列表

章节来源
- [thread_runs.py:140-222](file://agent-demo/backend/app/gateway/routers/thread_runs.py#L140-L222)
- [thread_runs.py:225-257](file://agent-demo/backend/app/gateway/routers/thread_runs.py#L225-L257)
- [thread_runs.py:260-332](file://agent-demo/backend/app/gateway/routers/thread_runs.py#L260-L332)
- [thread_runs.py:385-423](file://agent-demo/backend/app/gateway/routers/thread_runs.py#L385-L423)

### 请求参数与模型
- RunCreateRequest（通用字段）
  - assistant_id: 代理标识（可选）
  - input: 图输入（如 {messages: [...] }）
  - command: LangGraph 命令（可选）
  - metadata: 运行元数据（可选）
  - config: RunnableConfig 覆盖（可选）
  - context: 上下文覆盖（如 model_name、thinking_enabled 等）
  - webhook: 完成回调 URL（可选）
  - checkpoint_id/checkpoint: 从检查点恢复（可选）
  - interrupt_before/interrupt_after: 在节点前/后中断（可选）
  - stream_mode: 流模式（字符串或数组，默认 values）
  - stream_subgraphs: 是否包含子图事件（布尔）
  - stream_resumable: SSE 可恢复模式（可选）
  - on_disconnect: 断连行为 cancel/continue（默认 cancel）
  - on_completion: 完成后删除临时线程 delete/keep（默认 keep）
  - multitask_strategy: 并发策略 reject/rollback/interrupt/enqueue（默认 reject）
  - after_seconds: 延迟执行（秒）
  - if_not_exists: 线程不存在时策略 reject/create（默认 create）
  - feedback_keys: LangSmith 反馈键（可选）

- RunResponse（运行响应）
  - 包含 run_id、thread_id、assistant_id、status、metadata、kwargs、计数统计等

章节来源
- [thread_runs.py:38-79](file://agent-demo/backend/app/gateway/routers/thread_runs.py#L38-L79)
- [thread_runs.py:113-132](file://agent-demo/backend/app/gateway/routers/thread_runs.py#L113-L132)

### 响应格式与错误码
- SSE 帧格式
  - 字段顺序：event、data、id（可选），末尾两个换行
  - 事件类型：values、logs、steps、tasks、end 等（由运行过程产生）
  - 心跳：当无事件时发送冒号行作为心跳
  - 结束：END_SENTINEL 对应 event=end 的帧
- 取消运行
  - 成功：202 Accepted（立即返回）
  - 等待完成：204 No Content（仅 wait=true 且存在后台任务时）
  - 冲突：409 Conflict（运行非活跃或不可取消）
  - 未找到：404 Not Found（run_id 不存在或不属于该线程）
- 加入流
  - 非活动运行：409 Conflict（store_only 且未请求 action）
  - 未找到：404 Not Found
- 等待完成
  - 若因断连退出：不返回最终状态，避免误判半成品
  - 若观察到 END_SENTINEL：返回最终状态或错误信息

章节来源
- [services.py:48-61](file://agent-demo/backend/app/gateway/services.py#L48-L61)
- [services.py:396-428](file://agent-demo/backend/app/gateway/services.py#L396-L428)
- [thread_runs.py:225-257](file://agent-demo/backend/app/gateway/routers/thread_runs.py#L225-L257)
- [thread_runs.py:260-280](file://agent-demo/backend/app/gateway/routers/thread_runs.py#L260-L280)
- [thread_runs.py:283-332](file://agent-demo/backend/app/gateway/routers/thread_runs.py#L283-L332)

### Run 对象状态流转
- 状态枚举（典型）：pending → running → success/error/interrupted/failed
- 触发条件：
  - pending：创建成功但尚未开始执行
  - running：后台任务已启动
  - success：正常完成（END_SENTINEL）
  - interrupted：被取消（action=interrupt）
  - failed：异常终止（END_SENTINEL 伴随错误）
- 并发策略：
  - reject：拒绝新运行
  - rollback：回滚旧运行再启动
  - interrupt：中断旧运行再启动
  - enqueue：排队等待

```mermaid
stateDiagram-v2
[*] --> 待定
待定 --> 运行中 : "开始执行"
运行中 --> 成功 : "END_SENTINEL"
运行中 --> 已中断 : "action=interrupt"
运行中 --> 失败 : "异常/错误"
已中断 --> 运行中 : "从检查点恢复"
成功 --> [*]
失败 --> [*]
```

图表来源
- [services.py:430-476](file://agent-demo/backend/app/gateway/services.py#L430-L476)
- [thread_runs.py:33-58](file://agent-demo/backend/app/gateway/routers/thread_runs.py#L33-L58)

### SSE 流式传输机制
- 事件桥接
  - 内存桥接：单进程队列，最大缓冲由 queue_maxsize 控制
  - Redis 桥接：预留扩展（当前未实现）
- 断连处理
  - on_disconnect=cancel：检测到断连时取消后台任务
  - on_disconnect=continue：忽略断连，继续运行（事件丢弃）
- 心跳与结束
  - 心跳：HEARTBEAT_SENTINEL → 发送冒号行
  - 结束：END_SENTINEL → 发送 event=end 的帧并终止

```mermaid
flowchart TD
Start(["进入 sse_consumer"]) --> Subscribe["订阅 run_id 事件"]
Subscribe --> IsDiscon{"客户端断开?"}
IsDiscon --> |是| HandleDiscon["按 on_disconnect 处理"]
HandleDiscon --> End
IsDiscon --> |否| NextEntry["接收事件"]
NextEntry --> IsHeartbeat{"心跳?"}
IsHeartbeat --> |是| YieldHB["发送心跳帧"] --> Subscribe
IsHeartbeat --> |否| IsEnd{"END_SENTINEL?"}
IsEnd --> |是| YieldEnd["发送 end 事件帧"] --> End
IsEnd --> |否| YieldEvent["发送事件帧"] --> Subscribe
End(["结束"])
```

图表来源
- [services.py:396-428](file://agent-demo/backend/app/gateway/services.py#L396-L428)
- [stream_bridge_config.py:10-24](file://agent-demo/backend/packages/harness/agent_demo/config/stream_bridge_config.py#L10-L24)

### 取消运行的幂等性与一致性
- 已成功完成的运行不可取消，返回 409
- 对于已中断/已取消的运行再次取消，POST /.../join 带 action 不应返回 409（幂等取消）
- 断连场景：若 on_disconnect=cancel，断连即取消后台任务

章节来源
- [test_cancel_run_idempotent.py:109-142](file://agent-demo/backend/tests/test_cancel_run_idempotent.py#L109-L142)
- [test_runtime_lifecycle_e2e.py:590-629](file://agent-demo/backend/tests/test_runtime_lifecycle_e2e.py#L590-L629)

### OpenAPI 与操作 ID
- GET/POST /.../stream 显式注册为不同路由，确保 operationId 唯一，避免 OpenAPI 重复警告

章节来源
- [thread_runs.py:283-287](file://agent-demo/backend/app/gateway/routers/thread_runs.py#L283-L287)
- [test_openapi_operation_ids.py:63-64](file://agent-demo/backend/tests/test_openapi_operation_ids.py#L63-L64)

## 依赖关系分析
- 路由层依赖服务层进行运行创建与事件消费
- 服务层依赖运行管理器与事件桥接
- 事件桥接类型由配置层决定（内存/Redis）

```mermaid
graph LR
Router["路由层"] --> Service["服务层"]
Service --> RunMgr["运行管理器"]
Service --> Bridge["事件桥接"]
Bridge --> Config["StreamBridgeConfig"]
```

图表来源
- [thread_runs.py:19-27](file://agent-demo/backend/app/gateway/routers/thread_runs.py#L19-L27)
- [services.py:21-37](file://agent-demo/backend/app/gateway/services.py#L21-L37)
- [stream_bridge_config.py:10-24](file://agent-demo/backend/packages/harness/agent_demo/config/stream_bridge_config.py#L10-L24)

章节来源
- [thread_runs.py:19-27](file://agent-demo/backend/app/gateway/routers/thread_runs.py#L19-L27)
- [services.py:21-37](file://agent-demo/backend/app/gateway/services.py#L21-L37)
- [stream_bridge_config.py:10-24](file://agent-demo/backend/packages/harness/agent_demo/config/stream_bridge_config.py#L10-L24)

## 性能考量
- 流缓冲：内存桥接的 queue_maxsize 应结合并发与事件速率合理设置，避免积压导致延迟
- 心跳频率：心跳用于保持连接活性，建议与上游代理周期匹配
- 断连策略：生产环境推荐 on_disconnect=cancel，避免僵尸任务占用资源
- 等待完成：非流式等待应配合心跳轮询，避免长连接超时

## 故障排查指南
- 409 取消冲突
  - 检查运行状态是否仍为 pending/running
  - 对已完成运行尝试取消会返回 409
- 409 无法流式
  - store_only 运行需明确 action 参数或改用 GET /join
- 202 vs 204
  - 202：立即返回；204：wait=true 且后台任务存在时等待完成
- 断连导致任务未完成
  - 确认 on_disconnect 设置
  - 检查中间代理是否提前关闭长连接
- SSE 未收到事件
  - 检查 Last-Event-ID 是否正确传递
  - 确认 run_id 与 thread_id 正确且仍在运行

章节来源
- [thread_runs.py:107-110](file://agent-demo/backend/app/gateway/routers/thread_runs.py#L107-L110)
- [thread_runs.py:268-269](file://agent-demo/backend/app/gateway/routers/thread_runs.py#L268-L269)
- [services.py:424-428](file://agent-demo/backend/app/gateway/services.py#L424-L428)

## 结论
Runs API 提供了完整的运行生命周期管理能力，涵盖创建、流式传输、等待完成、取消与审计查询。通过 SSE 协议与断连语义，客户端可获得一致的实时体验；通过并发策略与检查点机制，系统具备良好的容错与恢复能力。建议在生产环境中启用断连取消、合理设置缓冲与心跳，并使用幂等取消与 Join/Stream 组合满足不同客户端需求。

## 附录

### 端点一览与示例（请求/响应要点）
- POST /api/runs/stream
  - 请求体：RunCreateRequest（可携带 thread_id）
  - 响应：text/event-stream；Content-Location 指向 /api/threads/{thread_id}/runs/{run_id}
- POST /api/runs/wait
  - 请求体：RunCreateRequest
  - 响应：最终通道值或 {status, error}
- POST /api/threads/{thread_id}/runs
  - 响应：RunResponse
- POST /api/threads/{thread_id}/runs/stream
  - 响应：text/event-stream；Content-Location 指向资源 URL
- POST /api/threads/{thread_id}/runs/wait
  - 响应：最终通道值或 {status, error}
- GET /api/threads/{thread_id}/runs
  - 响应：运行列表
- GET /api/threads/{thread_id}/runs/{run_id}
  - 响应：运行详情
- POST /api/threads/{thread_id}/runs/{run_id}/cancel
  - 查询：action（interrupt/rollback）、wait（true/false）
  - 响应：202 或 204
- GET /api/threads/{thread_id}/runs/{run_id}/join
  - 响应：text/event-stream
- POST /api/threads/{thread_id}/runs/{run_id}/stream
  - 查询：action（interrupt/rollback）、wait（0/1）
  - 响应：text/event-stream（可先取消再流式）

章节来源
- [runs.py:35-89](file://agent-demo/backend/app/gateway/routers/runs.py#L35-L89)
- [thread_runs.py:140-222](file://agent-demo/backend/app/gateway/routers/thread_runs.py#L140-L222)
- [thread_runs.py:225-257](file://agent-demo/backend/app/gateway/routers/thread_runs.py#L225-L257)
- [thread_runs.py:260-332](file://agent-demo/backend/app/gateway/routers/thread_runs.py#L260-L332)

### 客户端 SDK 使用建议
- 使用 LangGraph SDK 的 useStream 或 joinStream 时：
  - GET /.../join 用于直接接入现有运行
  - POST /.../stream 搭配 action=rollback/interrupt 实现“停止按钮”
- 断连处理：
  - 设置 on_disconnect=cancel，确保断连即取消
  - 使用 Last-Event-ID 支持断点续播（取决于前端 SDK 支持）
- 错误处理：
  - 409：根据状态与 action 重试或提示用户
  - 404：检查 run_id/thread_id 是否匹配
  - 204：等待完成后再读取最终状态

### 关键流程时序（端到端）
```mermaid
sequenceDiagram
participant Client as "客户端"
participant Router as "路由层"
participant Service as "服务层"
participant Worker as "运行管理器"
Client->>Router : "POST /api/threads/{thread_id}/runs/stream"
Router->>Service : "start_run(...)"
Service->>Worker : "创建并启动后台任务"
Worker-->>Client : "SSE 事件流"
Client->>Router : "POST /api/threads/{thread_id}/runs/{run_id}/cancel"
Router->>Worker : "cancel(run_id, action)"
Worker-->>Client : "202/204"
Client->>Router : "GET /api/threads/{thread_id}/runs/{run_id}/join"
Router->>Client : "SSE 事件流可带 action"
```

图表来源
- [thread_runs.py:140-173](file://agent-demo/backend/app/gateway/routers/thread_runs.py#L140-L173)
- [thread_runs.py:225-257](file://agent-demo/backend/app/gateway/routers/thread_runs.py#L225-L257)
- [thread_runs.py:260-332](file://agent-demo/backend/app/gateway/routers/thread_runs.py#L260-L332)