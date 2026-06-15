# Threads API

<cite>
**本文引用的文件**
- [threads.py](file://agent-demo/backend/app/gateway/routers/threads.py)
- [test_threads_router.py](file://agent-demo/backend/tests/test_threads_router.py)
- [app.py](file://agent-demo/backend/app/gateway/app.py)
- [authz.py](file://agent-demo/backend/app/gateway/authz.py)
- [memory.py](file://agent-demo/backend/packages/harness/agent_demo/persistence/thread_meta/memory.py)
- [hooks.ts](file://agent-demo/frontend/src/core/threads/hooks.ts)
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
10. [附录：完整API参考](#附录完整api参考)

## 简介
本文件为 Threads API 的系统化技术文档，覆盖对话线程的全生命周期管理能力，包括：
- 创建线程（幂等）
- 获取线程详情（含状态推导）
- 更新线程元数据（合并写入）
- 删除线程（清理本地数据、检查点与元数据）
- 查询线程列表（支持元数据过滤）
- 获取线程状态快照
- 更新线程状态（人类介入恢复、标题同步）
- 获取线程检查点历史（消息序列化与去重）

文档同时解释 Thread 对象的数据结构、消息序列化策略、事件驱动的状态更新机制，以及并发控制与数据一致性的保障方式。

## 项目结构
Threads API 位于后端网关层，作为 FastAPI 路由模块提供 REST 接口，并通过依赖注入访问检查点存储与线程元数据存储。前端通过 hooks 构建运行消息 URL 并合并消息流。

```mermaid
graph TB
subgraph "后端网关"
R["threads.py<br/>线程路由与模型"]
A["app.py<br/>应用挂载"]
Z["authz.py<br/>权限校验"]
M["memory.py<br/>内存线程元数据存储"]
end
subgraph "前端"
F["hooks.ts<br/>构建运行消息URL/合并消息"]
end
F --> |"调用 /api/threads/*"| R
R --> |"依赖"| Z
R --> |"读写"| M
A --> |"include_router"| R
```

图表来源
- [threads.py:1-661](file://agent-demo/backend/app/gateway/routers/threads.py#L1-L661)
- [app.py:366-408](file://agent-demo/backend/app/gateway/app.py#L366-L408)
- [authz.py:232](file://agent-demo/backend/app/gateway/authz.py#L232)
- [memory.py:69-102](file://agent-demo/backend/packages/harness/agent_demo/persistence/thread_meta/memory.py#L69-L102)
- [hooks.ts:167-199](file://agent-demo/frontend/src/core/threads/hooks.ts#L167-L199)

章节来源
- [threads.py:31-32](file://agent-demo/backend/app/gateway/routers/threads.py#L31-L32)
- [app.py:366-408](file://agent-demo/backend/app/gateway/app.py#L366-L408)

## 核心组件
- 路由器与前缀
  - 前缀：/api/threads
  - 标签：threads
- 关键依赖
  - 检查点存储（checkpointer）：用于读写线程状态与历史
  - 线程元数据存储（ThreadMetaStore）：用于持久化线程元信息与显示名
  - 权限中间件：基于资源 threads 的 read/write/delete 与拥有者校验
- 数据序列化
  - 通道值序列化：确保 LangChain 消息对象转为 JSON 安全字典
  - 时间戳标准化：统一输出 ISO 8601，兼容旧版 unix 秒值自动修复

章节来源
- [threads.py:31-32](file://agent-demo/backend/app/gateway/routers/threads.py#L31-L32)
- [threads.py:23-29](file://agent-demo/backend/app/gateway/routers/threads.py#L23-L29)
- [threads.py:63-72](file://agent-demo/backend/app/gateway/routers/threads.py#L63-L72)

## 架构总览
Threads API 的核心流程围绕“线程元数据 + 检查点”双存储协同工作：
- 元数据存储负责线程可见性与查询（如 /threads/search），并承载显示名与用户隔离
- 检查点存储负责线程状态快照、历史与中断任务
- 状态推导：优先从检查点派生，回退到元数据记录
- 标题同步：当更新状态时，若包含标题变更，同步写入元数据存储以保证搜索结果即时反映

```mermaid
sequenceDiagram
participant C as "客户端"
participant R as "Threads 路由器"
participant S as "ThreadMetaStore"
participant K as "Checkpointer"
C->>R : POST /api/threads
R->>S : create(thread_id, metadata)
R->>K : aput(empty_checkpoint, metadata)
K-->>R : 新检查点配置
R-->>C : ThreadResponse
C->>R : GET /api/threads/{thread_id}
R->>S : get(thread_id)
R->>K : aget_tuple(config)
K-->>R : checkpoint_tuple
R->>R : _derive_thread_status(checkpoint_tuple)
R-->>C : ThreadResponse(values, status)
C->>R : PATCH /api/threads/{thread_id}
R->>S : update_metadata(thread_id, metadata)
S-->>R : 成功
R-->>C : ThreadResponse(updated)
C->>R : DELETE /api/threads/{thread_id}
R->>R : 清理本地目录
R->>K : adelete_thread(thread_id)
R->>S : delete(thread_id)
R-->>C : ThreadDeleteResponse
```

图表来源
- [threads.py:246-308](file://agent-demo/backend/app/gateway/routers/threads.py#L246-L308)
- [threads.py:377-431](file://agent-demo/backend/app/gateway/routers/threads.py#L377-L431)
- [threads.py:348-374](file://agent-demo/backend/app/gateway/routers/threads.py#L348-L374)
- [threads.py:212-243](file://agent-demo/backend/app/gateway/routers/threads.py#L212-L243)

## 详细组件分析

### 线程对象与数据模型
- ThreadResponse
  - 字段：thread_id、status、created_at、updated_at、metadata、values、interrupts
  - values 中包含序列化后的通道值（如标题、线程数据、消息等）
- ThreadStateResponse
  - 字段：values、next、metadata、checkpoint、checkpoint_id、parent_checkpoint_id、created_at、tasks
- ThreadCreateRequest / ThreadPatchRequest
  - metadata 在模型层即进行服务器保留键剥离，防止客户端反射用户身份等敏感字段
- ThreadSearchRequest
  - 支持 metadata 精确匹配过滤、status 过滤、分页 limit/offset
  - API 边界对 metadata 键与值类型进行严格校验，不合法时返回 422

章节来源
- [threads.py:63-72](file://agent-demo/backend/app/gateway/routers/threads.py#L63-L72)
- [threads.py:116-126](file://agent-demo/backend/app/gateway/routers/threads.py#L116-L126)
- [threads.py:75-82](file://agent-demo/backend/app/gateway/routers/threads.py#L75-L82)
- [threads.py:129-134](file://agent-demo/backend/app/gateway/routers/threads.py#L129-L134)
- [threads.py:85-114](file://agent-demo/backend/app/gateway/routers/threads.py#L85-L114)

### 端点定义与行为

#### 创建线程
- 方法与路径
  - POST /api/threads
- 请求体
  - thread_id（可选，未提供则自动生成）
  - assistant_id（可选）
  - metadata（初始元数据）
- 行为
  - 幂等：若已存在同 thread_id 记录，直接返回现有记录
  - 写入线程元数据，使线程出现在 /threads/search
  - 写入空检查点，保证状态相关接口可用
- 响应
  - ThreadResponse
- 错误
  - 500：写入元数据或检查点失败
- 示例
  - 请求：POST /api/threads，Body: {"metadata": {"env": "dev"}}
  - 响应：ThreadResponse（包含 thread_id、created_at、updated_at、metadata）

章节来源
- [threads.py:246-308](file://agent-demo/backend/app/gateway/routers/threads.py#L246-L308)

#### 获取线程详情
- 方法与路径
  - GET /api/threads/{thread_id}
- 行为
  - 从 ThreadMetaStore 读取元数据
  - 从 Checkpointer 读取最新检查点，推导准确状态（error/interrupted/idle）
  - 若仅存在检查点而无元数据（兼容旧数据），从检查点元数据合成最小记录
- 响应
  - ThreadResponse（values 为序列化后的通道值）
- 错误
  - 404：线程不存在
  - 500：读取检查点失败

章节来源
- [threads.py:377-431](file://agent-demo/backend/app/gateway/routers/threads.py#L377-L431)
- [threads.py:188-204](file://agent-demo/backend/app/gateway/routers/threads.py#L188-L204)

#### 更新线程元数据
- 方法与路径
  - PATCH /api/threads/{thread_id}
- 请求体
  - metadata（将被合并写入）
- 行为
  - 服务器保留键剥离后合并写入
  - 重新读取以返回合并后的元数据与刷新的 updated_at
- 响应
  - ThreadResponse
- 错误
  - 404：线程不存在
  - 500：更新失败

章节来源
- [threads.py:348-374](file://agent-demo/backend/app/gateway/routers/threads.py#L348-L374)

#### 删除线程
- 方法与路径
  - DELETE /api/threads/{thread_id}
- 行为
  - 清理 AgentDemo 管理的线程本地目录
  - 尝试删除检查点（不同后端能力不同）
  - 删除线程元数据行（sqlite 后端需保证 /threads/search 不再出现）
- 响应
  - ThreadDeleteResponse（success、message）
- 错误
  - 422：无效 thread_id（路径安全校验）
  - 500：删除本地数据失败

章节来源
- [threads.py:212-243](file://agent-demo/backend/app/gateway/routers/threads.py#L212-L243)
- [threads.py:169-185](file://agent-demo/backend/app/gateway/routers/threads.py#L169-L185)

#### 查询线程列表
- 方法与路径
  - POST /api/threads/search
- 请求体
  - metadata（精确匹配）、status（可选）、limit、offset
- 行为
  - 委托给 ThreadMetaStore 实现（SQL 或内存）
  - 对 metadata 键与值类型在 API 边界进行校验
- 响应
  - 列表：ThreadResponse[]
- 错误
  - 422：metadata 过滤键/值非法
  - 400：后端抛出 InvalidMetadataFilterError
  - 500：查询失败

章节来源
- [threads.py:311-345](file://agent-demo/backend/app/gateway/routers/threads.py#L311-L345)
- [threads.py:85-114](file://agent-demo/backend/app/gateway/routers/threads.py#L85-L114)
- [memory.py:69-93](file://agent-demo/backend/packages/harness/agent_demo/persistence/thread_meta/memory.py#L69-L93)

#### 获取线程状态
- 方法与路径
  - GET /api/threads/{thread_id}/state
- 行为
  - 读取最新检查点，序列化通道值
  - 返回 values、next（待执行任务名列表）、metadata、checkpoint 信息、tasks
- 响应
  - ThreadStateResponse
- 错误
  - 404：线程不存在
  - 500：读取状态失败

章节来源
- [threads.py:434-484](file://agent-demo/backend/app/gateway/routers/threads.py#L434-L484)

#### 更新线程状态
- 方法与路径
  - POST /api/threads/{thread_id}/state
- 请求体
  - values（可选，将合并进通道值）
  - checkpoint_id（可选，指定分支基点）
  - checkpoint（可选，完整检查点对象）
  - as_node（可选，节点标识，用于记录来源与步骤）
- 行为
  - 读取最新（或指定）检查点，合并 values
  - 生成新的 uuid6 检查点 ID，插入新版本而非替换
  - 若 values 包含标题，同步更新 ThreadMetaStore 显示名
- 响应
  - ThreadStateResponse（包含新 checkpoint_id）
- 错误
  - 404：线程不存在
  - 500：读取或写入状态失败

章节来源
- [threads.py:487-586](file://agent-demo/backend/app/gateway/routers/threads.py#L487-L586)

#### 获取线程历史
- 方法与路径
  - POST /api/threads/{thread_id}/history
- 请求体
  - limit（默认 10，范围 1-100）、before（游标）
- 行为
  - 遍历检查点历史，序列化通道值
  - 仅最新检查点携带 messages，避免重复
  - 提取 next 任务名称与任务详情
  - 过滤掉内部元数据键，保留用户元数据与 step
- 响应
  - 列表：HistoryEntry[]
- 错误
  - 500：读取历史失败

章节来源
- [threads.py:589-660](file://agent-demo/backend/app/gateway/routers/threads.py#L589-L660)

### 权限与安全
- 权限要求
  - 读取：threads.read
  - 写入：threads.write
  - 删除：threads.delete
- 拥有者校验
  - owner_check=True：仅允许线程所属用户操作
- 服务器保留元数据键
  - metadata 中禁止客户端设置 user_id/owner_id 等服务器控制键，模型层自动剥离

章节来源
- [authz.py:232](file://agent-demo/backend/app/gateway/authz.py#L232)
- [threads.py:35-41](file://agent-demo/backend/app/gateway/routers/threads.py#L35-L41)
- [threads.py:82](file://agent-demo/backend/app/gateway/routers/threads.py#L82)
- [threads.py:134](file://agent-demo/backend/app/gateway/routers/threads.py#L134)

### 线程状态推导与消息序列化
- 状态推导
  - 依据检查点 pending_writes 是否包含错误标记判定 error
  - 依据 tasks 是否为空判定 interrupted
  - 默认 idle
- 消息序列化
  - 使用 serialize_channel_values 将 LangChain 消息对象转换为 JSON 安全结构
  - 历史中仅最新检查点包含 messages，避免重复
- 时间戳标准化
  - created_at/updated_at 统一为 ISO 8601；旧版 unix 秒值通过 coerce_iso 自动修复

章节来源
- [threads.py:188-204](file://agent-demo/backend/app/gateway/routers/threads.py#L188-L204)
- [threads.py:594-596](file://agent-demo/backend/app/gateway/routers/threads.py#L594-L596)
- [threads.py:335-338](file://agent-demo/backend/app/gateway/routers/threads.py#L335-L338)

### 并发控制与一致性
- 单例与并发
  - 检查点与存储加载在并发场景下通过单例工厂保证只创建一次实例
  - 测试覆盖了并发获取检查点/存储的线程安全
- 写入一致性
  - 更新状态时强制生成新的 uuid6 检查点 ID，确保每次调用插入新版本，避免覆盖
  - 历史按时间有序（uuid6 字典序递增）
- 标题同步
  - 当更新状态包含标题时，同步写入 ThreadMetaStore，保证 /threads/search 即时可见

章节来源
- [threads.py:544-553](file://agent-demo/backend/app/gateway/routers/threads.py#L544-L553)
- [threads.py:570-578](file://agent-demo/backend/app/gateway/routers/threads.py#L570-L578)
- [test_threads_router.py:493-536](file://agent-demo/backend/tests/test_threads_router.py#L493-L536)

## 依赖关系分析

```mermaid
classDiagram
class ThreadResponse {
+string thread_id
+string status
+string created_at
+string updated_at
+dict metadata
+dict values
+dict interrupts
}
class ThreadStateResponse {
+dict values
+list next
+dict metadata
+dict checkpoint
+string checkpoint_id
+string parent_checkpoint_id
+string created_at
+list tasks
}
class ThreadCreateRequest {
+string thread_id
+string assistant_id
+dict metadata
}
class ThreadPatchRequest {
+dict metadata
}
class ThreadSearchRequest {
+dict metadata
+int limit
+int offset
+string status
}
class ThreadStateUpdateRequest {
+dict values
+string checkpoint_id
+dict checkpoint
+string as_node
}
class HistoryEntry {
+string checkpoint_id
+string parent_checkpoint_id
+dict metadata
+dict values
+string created_at
+list next
}
ThreadCreateRequest --> ThreadResponse : "创建后返回"
ThreadPatchRequest --> ThreadResponse : "更新后返回"
ThreadSearchRequest --> ThreadResponse : "查询返回列表"
ThreadStateUpdateRequest --> ThreadStateResponse : "更新后返回"
```

图表来源
- [threads.py:63-72](file://agent-demo/backend/app/gateway/routers/threads.py#L63-L72)
- [threads.py:116-126](file://agent-demo/backend/app/gateway/routers/threads.py#L116-L126)
- [threads.py:75-82](file://agent-demo/backend/app/gateway/routers/threads.py#L75-L82)
- [threads.py:129-134](file://agent-demo/backend/app/gateway/routers/threads.py#L129-L134)
- [threads.py:85-114](file://agent-demo/backend/app/gateway/routers/threads.py#L85-L114)
- [threads.py:137-144](file://agent-demo/backend/app/gateway/routers/threads.py#L137-L144)
- [threads.py:146-155](file://agent-demo/backend/app/gateway/routers/threads.py#L146-L155)

## 性能考量
- 检查点历史遍历
  - 历史接口限制最大条目数（1-100），并支持 before 游标分页
- 序列化成本
  - 仅最新检查点包含 messages，减少序列化开销
- 并发写入
  - uuid6 检查点 ID 保证插入顺序与去重，避免覆盖导致历史停滞
- 时间戳处理
  - ISO 8601 统一格式，避免解析差异带来的额外处理

[本节为通用指导，无需特定文件来源]

## 故障排查指南
- 常见错误码
  - 404：线程不存在（读取、状态、历史、更新状态）
  - 422：请求参数非法（如 thread_id 非法字符）
  - 500：内部服务错误（写入元数据/检查点、读取状态/历史）
- 典型问题定位
  - 删除线程返回 422：确认 thread_id 符合路径安全规则
  - 查询返回 422：检查 metadata 键是否符合 [A-Za-z0-9_-]+，值类型是否为 None/bool/int/float/str
  - 更新状态无历史增长：确认是否使用 uuid6 新 ID 插入（测试已覆盖）
- 日志与可观测性
  - 删除本地数据异常会记录日志，但对外屏蔽敏感路径信息

章节来源
- [threads.py:174-182](file://agent-demo/backend/app/gateway/routers/threads.py#L174-L182)
- [threads.py:449-450](file://agent-demo/backend/app/gateway/routers/threads.py#L449-L450)
- [threads.py:657](file://agent-demo/backend/app/gateway/routers/threads.py#L657)
- [test_threads_router.py:128-152](file://agent-demo/backend/tests/test_threads_router.py#L128-L152)
- [test_threads_router.py:440-477](file://agent-demo/backend/tests/test_threads_router.py#L440-L477)

## 结论
Threads API 通过“线程元数据 + 检查点”的双存储设计，提供了完整的线程生命周期管理能力。其特性包括：
- 幂等创建、安全的元数据合并、严格的权限与拥有者校验
- 基于检查点的状态推导与历史维护
- 消息序列化与时间戳标准化，确保前后端一致
- 并发安全与一致性保障（uuid6 检查点 ID、单例加载、标题同步）

这些设计使得线程状态管理与消息历史维护具备高可靠性与可扩展性。

[本节为总结，无需特定文件来源]

## 附录：完整API参考

- 基础信息
  - 前缀：/api/threads
  - 标签：threads
  - 权限：threads.read / threads.write / threads.delete
  - 拥有者校验：owner_check=True（除读取外均要求）

- 端点一览

  - 创建线程
    - 方法：POST
    - 路径：/api/threads
    - 请求体：ThreadCreateRequest
    - 响应：ThreadResponse
    - 错误：500（创建失败）

  - 获取线程详情
    - 方法：GET
    - 路径：/api/threads/{thread_id}
    - 响应：ThreadResponse
    - 错误：404、500

  - 更新线程元数据
    - 方法：PATCH
    - 路径：/api/threads/{thread_id}
    - 请求体：ThreadPatchRequest
    - 响应：ThreadResponse
    - 错误：404、500

  - 删除线程
    - 方法：DELETE
    - 路径：/api/threads/{thread_id}
    - 响应：ThreadDeleteResponse
    - 错误：422、500

  - 查询线程列表
    - 方法：POST
    - 路径：/api/threads/search
    - 请求体：ThreadSearchRequest
    - 响应：ThreadResponse[]
    - 错误：422、400、500

  - 获取线程状态
    - 方法：GET
    - 路径：/api/threads/{thread_id}/state
    - 响应：ThreadStateResponse
    - 错误：404、500

  - 更新线程状态
    - 方法：POST
    - 路径：/api/threads/{thread_id}/state
    - 请求体：ThreadStateUpdateRequest
    - 响应：ThreadStateResponse
    - 错误：404、500

  - 获取线程历史
    - 方法：POST
    - 路径：/api/threads/{thread_id}/history
    - 请求体：ThreadHistoryRequest
    - 响应：HistoryEntry[]
    - 错误：500

- 数据模型要点
  - ThreadResponse.values：序列化后的通道值（标题、线程数据、消息等）
  - ThreadStateResponse.next：待执行任务名列表
  - ThreadStateResponse.tasks：任务详情（id/name）
  - ThreadSearchRequest.metadata：键需满足 [A-Za-z0-9_-]+，值类型为 None/bool/int/float/str

- 前端集成提示
  - 构建运行消息 URL：hooks.ts 提供工具函数，支持 before_seq 分页参数

章节来源
- [threads.py:311-345](file://agent-demo/backend/app/gateway/routers/threads.py#L311-L345)
- [threads.py:434-484](file://agent-demo/backend/app/gateway/routers/threads.py#L434-L484)
- [threads.py:487-586](file://agent-demo/backend/app/gateway/routers/threads.py#L487-L586)
- [threads.py:589-660](file://agent-demo/backend/app/gateway/routers/threads.py#L589-L660)
- [hooks.ts:167-199](file://agent-demo/frontend/src/core/threads/hooks.ts#L167-L199)