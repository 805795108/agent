# 实时通信API

<cite>
**本文引用的文件**
- [services.py](file://agent-demo/backend/app/gateway/services.py)
- [base.py](file://agent-demo/backend/packages/harness/agent_demo/runtime/stream_bridge/base.py)
- [memory.py](file://agent-demo/backend/packages/harness/agent_demo/runtime/stream_bridge/memory.py)
- [redis.py](file://agent-demo/backend/packages/harness/agent_demo/runtime/stream_bridge/redis.py)
- [chat_completions.py](file://agent-demo/backend/app/gateway/routers/chat_completions.py)
- [thread_runs.py](file://agent-demo/backend/app/gateway/routers/thread_runs.py)
- [test_gateway_services.py](file://agent-demo/backend/tests/test_gateway_services.py)
- [test_runtime_lifecycle_e2e.py](file://agent-demo/backend/tests/test_runtime_lifecycle_e2e.py)
- [wecom.py](file://agent-demo/backend/app/channels/wecom.py)
- [weixin.py](file://agent-demo/backend/app/channels/wechat.py)
</cite>

## 目录
1. [简介](#简介)
2. [项目结构](#项目结构)
3. [核心组件](#核心组件)
4. [架构总览](#架构总览)
5. [详细组件分析](#详细组件分析)
6. [依赖分析](#依赖分析)
7. [性能考虑](#性能考虑)
8. [故障排除指南](#故障排除指南)
9. [结论](#结论)
10. [附录](#附录)

## 简介
本文件面向实时通信API，聚焦于Server-Sent Events（SSE）流式传输机制，涵盖连接建立、事件类型、消息格式与断线重连策略；同时记录实时消息传递、流式响应处理与状态更新机制，并提供WebSocket与SSE的具体实现示例，帮助客户端正确处理实时数据流。此外，文档还解释了流式API的错误处理、心跳机制与性能优化策略，并总结最佳实践与故障排除方法。

## 项目结构
实时通信相关代码主要分布在以下模块：
- 网关服务层：负责运行生命周期管理、SSE帧格式化与消费者逻辑
- 流桥接抽象与实现：定义统一的事件桥接协议，并提供内存与Redis两种实现
- 路由器：提供OpenAI兼容的聊天补全流式接口与线程运行SSE端点
- 频道通道：提供WebSocket长连接通道（如企业微信、微信等），用于双向实时消息

```mermaid
graph TB
subgraph "网关服务层"
S["services.py<br/>运行生命周期与SSE格式化"]
TR["thread_runs.py<br/>线程运行SSE端点"]
end
subgraph "流桥接"
B["base.py<br/>StreamBridge 抽象协议"]
M["memory.py<br/>内存桥接实现"]
R["redis.py<br/>Redis桥接实现"]
end
subgraph "路由器"
CC["chat_completions.py<br/>OpenAI兼容流式接口"]
end
subgraph "频道通道"
WC["wecom.py<br/>企业微信WebSocket通道"]
WX["weixin.py<br/>微信通道长轮询"]
end
S --> B
B --> M
B --> R
TR --> S
CC --> S
WC --> S
WX --> S
```

**图表来源**
- [services.py:1-476](file://agent-demo/backend/app/gateway/services.py#L1-L476)
- [base.py:1-73](file://agent-demo/backend/packages/harness/agent_demo/runtime/stream_bridge/base.py#L1-L73)
- [memory.py:1-134](file://agent-demo/backend/packages/harness/agent_demo/runtime/stream_bridge/memory.py#L1-L134)
- [redis.py:1-38](file://agent-demo/backend/packages/harness/agent_demo/runtime/stream_bridge/redis.py#L1-L38)
- [chat_completions.py:1-144](file://agent-demo/backend/app/gateway/routers/chat_completions.py#L1-L144)
- [thread_runs.py:1-200](file://agent-demo/backend/app/gateway/routers/thread_runs.py#L1-L200)
- [wecom.py:1-323](file://agent-demo/backend/app/channels/wecom.py#L1-L323)
- [weixin.py:1-340](file://agent-demo/backend/app/channels/wechat.py#L1-L340)

**章节来源**
- [services.py:1-476](file://agent-demo/backend/app/gateway/services.py#L1-L476)
- [base.py:1-73](file://agent-demo/backend/packages/harness/agent_demo/runtime/stream_bridge/base.py#L1-L73)
- [memory.py:1-134](file://agent-demo/backend/packages/harness/agent_demo/runtime/stream_bridge/memory.py#L1-L134)
- [redis.py:1-38](file://agent-demo/backend/packages/harness/agent_demo/runtime/stream_bridge/redis.py#L1-L38)
- [chat_completions.py:1-144](file://agent-demo/backend/app/gateway/routers/chat_completions.py#L1-L144)
- [thread_runs.py:1-200](file://agent-demo/backend/app/gateway/routers/thread_runs.py#L1-L200)
- [wecom.py:1-323](file://agent-demo/backend/app/channels/wecom.py#L1-L323)
- [weixin.py:1-340](file://agent-demo/backend/app/channels/wechat.py#L1-L340)

## 核心组件
- 运行生命周期与SSE格式化：封装运行创建、SSE帧格式化、消费者循环与断线处理
- 流桥接协议：定义发布/订阅、心跳哨兵与结束哨兵，支持Last-Event-ID重连
- 内存桥接实现：基于内存队列的事件缓冲与条件变量通知
- Redis桥接实现：跨进程/多实例的事件分发
- OpenAI兼容流式接口：提供text/event-stream响应
- 线程运行SSE端点：按线程ID返回SSE流
- 频道WebSocket通道：企业微信等平台的长连接通道

**章节来源**
- [services.py:48-62](file://agent-demo/backend/app/gateway/services.py#L48-L62)
- [services.py:396-428](file://agent-demo/backend/app/gateway/services.py#L396-L428)
- [base.py:16-35](file://agent-demo/backend/packages/harness/agent_demo/runtime/stream_bridge/base.py#L16-L35)
- [memory.py:25-84](file://agent-demo/backend/packages/harness/agent_demo/runtime/stream_bridge/memory.py#L25-L84)
- [redis.py:12-38](file://agent-demo/backend/packages/harness/agent_demo/runtime/stream_bridge/redis.py#L12-L38)
- [chat_completions.py:126-143](file://agent-demo/backend/app/gateway/routers/chat_completions.py#L126-L143)
- [thread_runs.py:1-200](file://agent-demo/backend/app/gateway/routers/thread_runs.py#L1-L200)
- [wecom.py:83-120](file://agent-demo/backend/app/channels/wecom.py#L83-L120)

## 架构总览
下图展示了从请求到事件消费再到客户端接收的完整路径，以及心跳与断线处理的关键节点。

```mermaid
sequenceDiagram
participant C as "客户端"
participant G as "网关路由(thread_runs)"
participant S as "服务层(services)"
participant BR as "流桥接(StreamBridge)"
participant W as "工作协程(run_agent)"
C->>G : "GET /threads/{thread_id}/runs/{run_id}/stream"
G->>S : "启动sse_consumer()"
S->>BR : "subscribe(run_id, Last-Event-ID)"
BR-->>S : "事件/心跳/结束哨兵"
S-->>C : "SSE帧(event/data/id/空行)"
Note over S,C : "客户端断开时触发断线处理"
S->>W : "根据on_disconnect策略取消任务"
```

**图表来源**
- [services.py:396-428](file://agent-demo/backend/app/gateway/services.py#L396-L428)
- [base.py:48-61](file://agent-demo/backend/packages/harness/agent_demo/runtime/stream_bridge/base.py#L48-L61)
- [thread_runs.py:1-200](file://agent-demo/backend/app/gateway/routers/thread_runs.py#L1-L200)

## 详细组件分析

### SSE 消费者与断线重连
- 消费者循环：从桥接订阅事件，遇到心跳哨兵输出心跳帧，遇到结束哨兵终止并返回
- 断线语义：当客户端断开或请求断开时，依据on_disconnect策略决定是否取消后台任务
- Last-Event-ID：支持客户端通过请求头携带上次事件ID进行重连

```mermaid
flowchart TD
Start(["进入sse_consumer"]) --> GetLast["读取Last-Event-ID"]
GetLast --> Subscribe["bridge.subscribe(run_id, last_event_id)"]
Subscribe --> Loop{"循环消费事件"}
Loop --> IsHB{"心跳哨兵?"}
IsHB --> |是| YieldHB["输出心跳帧"] --> Loop
IsHB --> |否| IsEnd{"结束哨兵?"}
IsEnd --> |是| YieldEnd["输出end事件帧"] --> End(["返回"])
IsEnd --> |否| YieldEvt["输出事件帧"] --> Loop
Loop --> Disconnected{"客户端断开?"}
Disconnected --> |是| HandleDisconnect["按on_disconnect策略处理"] --> End
Disconnected --> |否| Loop
```

**图表来源**
- [services.py:396-428](file://agent-demo/backend/app/gateway/services.py#L396-L428)

**章节来源**
- [services.py:396-428](file://agent-demo/backend/app/gateway/services.py#L396-L428)

### SSE 帧格式与事件类型
- 帧格式：event字段、data字段、可选id字段、双换行结尾
- 事件类型：metadata、values、messages、updates、error、end等
- 结束事件：end事件携带null数据，作为流结束信号
- 心跳事件：以特殊心跳帧维持连接活性

```mermaid
classDiagram
class StreamEvent {
+string id
+string event
+any data
}
class HEARTBEAT_SENTINEL
class END_SENTINEL
class StreamBridge {
+publish(run_id, event, data)
+publish_end(run_id)
+subscribe(run_id, last_event_id, heartbeat_interval)
+cleanup(run_id, delay)
+close()
}
StreamBridge --> StreamEvent : "产生/消费"
StreamEvent <.. HEARTBEAT_SENTINEL : "哨兵"
StreamEvent <.. END_SENTINEL : "哨兵"
```

**图表来源**
- [base.py:16-35](file://agent-demo/backend/packages/harness/agent_demo/runtime/stream_bridge/base.py#L16-L35)
- [base.py:37-73](file://agent-demo/backend/packages/harness/agent_demo/runtime/stream_bridge/base.py#L37-L73)

**章节来源**
- [services.py:48-62](file://agent-demo/backend/app/gateway/services.py#L48-L62)
- [base.py:16-35](file://agent-demo/backend/packages/harness/agent_demo/runtime/stream_bridge/base.py#L16-L35)
- [test_gateway_services.py:8-37](file://agent-demo/backend/tests/test_gateway_services.py#L8-L37)

### 内存桥接实现（单机）
- 事件缓冲：每个run_id维护事件列表与条件变量，支持有限大小的环形缓冲
- 重连偏移：根据Last-Event-ID计算起始偏移，未找到则回退到最早保留事件
- 心跳策略：超时未收到事件时发出心跳哨兵，避免连接被代理或中间件中断

```mermaid
flowchart TD
P["publish(run_id, event, data)"] --> Append["追加事件到缓冲"]
Append --> Notify["通知等待的订阅者"]
S["subscribe(run_id, last_event_id)"] --> Resolve["解析起始偏移"]
Resolve --> Wait["等待事件或心跳超时"]
Wait --> HB{"超时?"}
HB --> |是| YieldHB["yield 心跳哨兵"] --> Wait
HB --> |否| YieldEvt["yield 事件"] --> Wait
Wait --> Ended{"已结束?"}
Ended --> |是| YieldEnd["yield 结束哨兵"] --> Done["退出"]
Ended --> |否| Wait
```

**图表来源**
- [memory.py:68-84](file://agent-demo/backend/packages/harness/agent_demo/runtime/stream_bridge/memory.py#L68-L84)
- [memory.py:85-124](file://agent-demo/backend/packages/harness/agent_demo/runtime/stream_bridge/memory.py#L85-L124)

**章节来源**
- [memory.py:17-84](file://agent-demo/backend/packages/harness/agent_demo/runtime/stream_bridge/memory.py#L17-L84)
- [memory.py:85-124](file://agent-demo/backend/packages/harness/agent_demo/runtime/stream_bridge/memory.py#L85-L124)

### Redis 桥接实现（多实例）
- 发布/订阅：将事件序列化为JSON并通过Redis频道广播
- 结束信号：以特定事件名发送结束信号
- 适用场景：多进程或多实例部署下的跨进程SSE分发

**章节来源**
- [redis.py:12-38](file://agent-demo/backend/packages/harness/agent_demo/runtime/stream_bridge/redis.py#L12-L38)

### OpenAI 兼容流式接口
- 接口：POST /v1/chat/completions 支持stream参数
- 响应：text/event-stream，逐块返回delta内容，最后返回[DONE]
- 认证：支持通过环境变量配置的API Key校验

**章节来源**
- [chat_completions.py:132-143](file://agent-demo/backend/app/gateway/routers/chat_completions.py#L132-L143)
- [chat_completions.py:62-73](file://agent-demo/backend/app/gateway/routers/chat_completions.py#L62-L73)

### 线程运行SSE端点
- 路径：/threads/{thread_id}/runs/{run_id}/stream
- 参数：on_disconnect（cancel/continue）、Last-Event-ID
- 行为：启动sse_consumer，按事件类型输出SSE帧，支持断线取消

**章节来源**
- [thread_runs.py:1-200](file://agent-demo/backend/app/gateway/routers/thread_runs.py#L1-L200)
- [services.py:396-428](file://agent-demo/backend/app/gateway/services.py#L396-L428)

### WebSocket 通道（企业微信）
- 连接：通过SDK建立WebSocket长连接，支持媒体上传
- 发送：按会话上下文生成stream_id，多次重试发送
- 停止：清理任务、断开连接、清空缓存

**章节来源**
- [wecom.py:83-120](file://agent-demo/backend/app/channels/wecom.py#L83-L120)
- [wecom.py:296-323](file://agent-demo/backend/app/channels/wecom.py#L296-L323)

## 依赖分析
- 服务层依赖流桥接协议，解耦生产者（后台任务）与消费者（SSE端点）
- 内存与Redis桥接实现遵循同一协议，便于切换后端
- 路由器依赖服务层完成运行创建与SSE输出
- 频道通道独立于SSE，但共享运行生命周期管理

```mermaid
graph LR
CC["chat_completions.py"] --> S["services.py"]
TR["thread_runs.py"] --> S
S --> B["base.py"]
B --> M["memory.py"]
B --> R["redis.py"]
WC["wecom.py"] --> S
```

**图表来源**
- [chat_completions.py:1-144](file://agent-demo/backend/app/gateway/routers/chat_completions.py#L1-L144)
- [thread_runs.py:1-200](file://agent-demo/backend/app/gateway/routers/thread_runs.py#L1-L200)
- [services.py:1-476](file://agent-demo/backend/app/gateway/services.py#L1-L476)
- [base.py:1-73](file://agent-demo/backend/packages/harness/agent_demo/runtime/stream_bridge/base.py#L1-L73)
- [memory.py:1-134](file://agent-demo/backend/packages/harness/agent_demo/runtime/stream_bridge/memory.py#L1-L134)
- [redis.py:1-38](file://agent-demo/backend/packages/harness/agent_demo/runtime/stream_bridge/redis.py#L1-L38)
- [wecom.py:1-323](file://agent-demo/backend/app/channels/wecom.py#L1-L323)

**章节来源**
- [services.py:1-476](file://agent-demo/backend/app/gateway/services.py#L1-L476)
- [base.py:1-73](file://agent-demo/backend/packages/harness/agent_demo/runtime/stream_bridge/base.py#L1-L73)
- [memory.py:1-134](file://agent-demo/backend/packages/harness/agent_demo/runtime/stream_bridge/memory.py#L1-L134)
- [redis.py:1-38](file://agent-demo/backend/packages/harness/agent_demo/runtime/stream_bridge/redis.py#L1-L38)
- [chat_completions.py:1-144](file://agent-demo/backend/app/gateway/routers/chat_completions.py#L1-L144)
- [thread_runs.py:1-200](file://agent-demo/backend/app/gateway/routers/thread_runs.py#L1-L200)
- [wecom.py:1-323](file://agent-demo/backend/app/channels/wecom.py#L1-L323)

## 性能考虑
- 心跳机制：订阅侧在超时未收到事件时发出心跳哨兵，避免代理或NAT超时导致连接中断
- 缓冲窗口：内存桥接对事件进行有限缓冲，Last-Event-ID允许断点续播，减少重复传输
- 资源释放：cleanup延迟清理，给晚到订阅者时间排空缓冲；close释放后端资源
- 多实例扩展：Redis桥接支持跨进程/多实例事件分发，适合水平扩展
- 请求超时与断线：非流式等待端点通过心跳哨兵保证至少一次唤醒，避免误判完成

**章节来源**
- [base.py:48-61](file://agent-demo/backend/packages/harness/agent_demo/runtime/stream_bridge/base.py#L48-L61)
- [memory.py:85-124](file://agent-demo/backend/packages/harness/agent_demo/runtime/stream_bridge/memory.py#L85-L124)
- [services.py:430-476](file://agent-demo/backend/app/gateway/services.py#L430-L476)
- [redis.py:12-38](file://agent-demo/backend/packages/harness/agent_demo/runtime/stream_bridge/redis.py#L12-L38)

## 故障排除指南
- 客户端未收到end事件即关闭
  - 现象：测试断言提示SSE流在未出现event: end的情况下提前结束
  - 排查：确认服务端在消费者循环中正确输出end事件帧；检查客户端是否提前关闭连接
  - 参考
    - [test_runtime_lifecycle_e2e.py:316-340](file://agent-demo/backend/tests/test_runtime_lifecycle_e2e.py#L316-L340)
    - [services.py:418-420](file://agent-demo/backend/app/gateway/services.py#L418-L420)

- Last-Event-ID无效或未找到
  - 现象：日志警告未在保留缓冲中找到指定ID，回退到最早保留事件
  - 排查：确认客户端传入的Last-Event-ID格式与生成规则一致；检查事件ID单调递增
  - 参考
    - [memory.py:51-64](file://agent-demo/backend/packages/harness/agent_demo/runtime/stream_bridge/memory.py#L51-L64)

- 心跳未到达
  - 现象：代理或中间件因长时间无数据而中断连接
  - 排查：确认订阅侧心跳间隔设置合理；确保消费者循环持续轮询
  - 参考
    - [base.py:48-61](file://agent-demo/backend/packages/harness/agent_demo/runtime/stream_bridge/base.py#L48-L61)
    - [services.py:414-416](file://agent-demo/backend/app/gateway/services.py#L414-L416)

- 断线后后台任务仍在运行
  - 现象：客户端断开后任务继续执行，占用资源
  - 排查：确认on_disconnect配置为cancel；检查finally块中的取消逻辑
  - 参考
    - [services.py:424-428](file://agent-demo/backend/app/gateway/services.py#L424-L428)

- WebSocket发送失败
  - 现象：企业微信回复消息多次重试仍失败
  - 排查：检查SDK可用性、网络连通性与权限；确认stream_id生成与上下文一致
  - 参考
    - [wecom.py:296-323](file://agent-demo/backend/app/channels/wecom.py#L296-L323)

**章节来源**
- [test_runtime_lifecycle_e2e.py:316-340](file://agent-demo/backend/tests/test_runtime_lifecycle_e2e.py#L316-L340)
- [memory.py:51-64](file://agent-demo/backend/packages/harness/agent_demo/runtime/stream_bridge/memory.py#L51-L64)
- [services.py:414-428](file://agent-demo/backend/app/gateway/services.py#L414-L428)
- [wecom.py:296-323](file://agent-demo/backend/app/channels/wecom.py#L296-L323)

## 结论
该实时通信API通过统一的流桥接协议实现了SSE与WebSocket的解耦，既能在单机内存桥接上高效运行，也能通过Redis桥接扩展至多实例部署。SSE端点提供标准的事件/数据/ID帧格式与心跳机制，配合Last-Event-ID实现断线重连；非流式等待端点通过心跳哨兵确保断线语义正确。WebSocket通道为外部IM平台提供了稳定的长连接能力。整体设计兼顾了可扩展性、可靠性与易用性。

## 附录

### API参考：SSE端点
- 路径：/threads/{thread_id}/runs/{run_id}/stream
- 方法：GET
- 查询参数：
  - on_disconnect：cancel 或 continue（默认cancel）
  - stream_mode：事件模式列表（如values、messages-tuple等）
  - Last-Event-ID：客户端上次接收的事件ID（用于断线重连）
- 响应：text/event-stream，逐条输出SSE帧
- 事件类型：
  - metadata：元信息
  - values：值流
  - messages：消息流
  - updates：状态更新
  - error：错误
  - end：结束（data为null）

**章节来源**
- [thread_runs.py:1-200](file://agent-demo/backend/app/gateway/routers/thread_runs.py#L1-L200)
- [services.py:48-62](file://agent-demo/backend/app/gateway/services.py#L48-L62)
- [services.py:396-428](file://agent-demo/backend/app/gateway/services.py#L396-L428)

### 客户端处理要点（SSE）
- 解析事件：逐行解析event、data、id字段
- 重连策略：携带Last-Event-ID发起请求；若服务器不支持或ID无效，回退到最新位置
- 心跳处理：忽略心跳帧内容，保持连接活跃
- 结束判断：收到end事件后停止消费

**章节来源**
- [services.py:48-62](file://agent-demo/backend/app/gateway/services.py#L48-L62)
- [memory.py:51-64](file://agent-demo/backend/packages/harness/agent_demo/runtime/stream_bridge/memory.py#L51-L64)

### 客户端处理要点（WebSocket）
- 连接建立：使用SDK初始化并建立长连接
- 发送流程：按会话上下文生成stream_id，多次重试直至成功
- 错误处理：捕获异常并进行指数退避重试，必要时重建连接

**章节来源**
- [wecom.py:83-120](file://agent-demo/backend/app/channels/wecom.py#L83-L120)
- [wecom.py:296-323](file://agent-demo/backend/app/channels/wecom.py#L296-L323)