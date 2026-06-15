# 文件上传API

<cite>
**本文引用的文件**
- [文件上传功能](file://agent-demo/backend/docs/FILE_UPLOAD.md)
- [上传API接口定义](file://agent-demo/frontend/src/core/uploads/api.ts)
- [上传路由实现](file://agent-demo/backend/app/gateway/routers/uploads.py)
- [上传中间件逻辑](file://agent-demo/backend/packages/harness/agent_demo/agents/middlewares/uploads_middleware.py)
- [文件转换工具](file://agent-demo/backend/packages/harness/agent_demo/utils/file_conversion.py)
- [上传测试用例](file://agent-demo/backend/tests/test_uploads_router.py)
- [上传中间件核心逻辑测试](file://agent-demo/backend/tests/test_uploads_middleware_core_logic.py)
- [路径示例与前端调用](file://agent-demo/backend/docs/PATH_EXAMPLES.md)
</cite>

## 目录
1. [简介](#简介)
2. [项目结构](#项目结构)
3. [核心组件](#核心组件)
4. [架构概览](#架构概览)
5. [详细组件分析](#详细组件分析)
6. [依赖关系分析](#依赖关系分析)
7. [性能考虑](#性能考虑)
8. [故障排除指南](#故障排除指南)
9. [结论](#结论)
10. [附录](#附录)

## 简介
本文件上传API为AgentDemo后端提供完整的文件上传、下载、删除与文件信息查询能力。系统支持多文件同时上传，可选地将Office文档与PDF转换为Markdown格式，文件按线程隔离存储，Agent可自动感知已上传文件。API具备默认上传规模限制与安全校验机制，前端通过统一的上传接口进行交互。

## 项目结构
文件上传相关的核心模块分布于以下位置：
- 后端网关路由：app/gateway/routers/uploads.py
- 上传中间件：packages/harness/agent_demo/agents/middlewares/uploads_middleware.py
- 文件转换工具：packages/harness/agent_demo/utils/file_conversion.py
- 前端上传API封装：frontend/src/core/uploads/api.ts
- 文档与示例：backend/docs/FILE_UPLOAD.md、backend/docs/PATH_EXAMPLES.md
- 测试用例：backend/tests/test_uploads_router.py、backend/tests/test_uploads_middleware_core_logic.py

```mermaid
graph TB
subgraph "前端"
FE_API["前端上传API<br/>frontend/src/core/uploads/api.ts"]
end
subgraph "后端网关"
GW_ROUTER["上传路由<br/>app/gateway/routers/uploads.py"]
end
subgraph "业务逻辑"
MW_UPLOADS["上传中间件<br/>packages/harness/agent_demo/agents/middlewares/uploads_middleware.py"]
UTIL_CONVERT["文件转换工具<br/>packages/harness/agent_demo/utils/file_conversion.py"]
end
subgraph "文档与测试"
DOC_UPLOAD["上传功能文档<br/>backend/docs/FILE_UPLOAD.md"]
TEST_ROUTER["上传路由测试<br/>backend/tests/test_uploads_router.py"]
TEST_MW["上传中间件测试<br/>backend/tests/test_uploads_middleware_core_logic.py"]
DOC_PATH["路径示例文档<br/>backend/docs/PATH_EXAMPLES.md"]
end
FE_API --> GW_ROUTER
GW_ROUTER --> MW_UPLOADS
MW_UPLOADS --> UTIL_CONVERT
DOC_UPLOAD --> FE_API
DOC_UPLOAD --> GW_ROUTER
DOC_PATH --> FE_API
TEST_ROUTER --> GW_ROUTER
TEST_MW --> MW_UPLOADS
```

**图表来源**
- [上传API接口定义:1-68](file://agent-demo/frontend/src/core/uploads/api.ts#L1-L68)
- [上传路由实现](file://agent-demo/backend/app/gateway/routers/uploads.py)
- [上传中间件逻辑](file://agent-demo/backend/packages/harness/agent_demo/agents/middlewares/uploads_middleware.py)
- [文件转换工具](file://agent-demo/backend/packages/harness/agent_demo/utils/file_conversion.py)
- [文件上传功能:1-46](file://agent-demo/backend/docs/FILE_UPLOAD.md#L1-L46)
- [路径示例与前端调用:161-192](file://agent-demo/backend/docs/PATH_EXAMPLES.md#L161-L192)
- [上传测试用例](file://agent-demo/backend/tests/test_uploads_router.py)
- [上传中间件核心逻辑测试:77-98](file://agent-demo/backend/tests/test_uploads_middleware_core_logic.py#L77-L98)

**章节来源**
- [文件上传功能:1-46](file://agent-demo/backend/docs/FILE_UPLOAD.md#L1-L46)
- [路径示例与前端调用:161-192](file://agent-demo/backend/docs/PATH_EXAMPLES.md#L161-L192)

## 核心组件
- 上传路由：负责接收multipart/form-data请求，执行上传限制校验与文件落盘，返回标准化的上传结果。
- 上传中间件：解析消息中的文件字段，确保路径为虚拟路径规范，过滤无效条目，供Agent感知已上传文件。
- 文件转换工具：在需要时将Office/PDF等文档转换为Markdown，便于后续索引与检索。
- 前端上传API：封装FormData上传流程，统一错误处理与响应解析。

**章节来源**
- [上传路由实现](file://agent-demo/backend/app/gateway/routers/uploads.py)
- [上传中间件逻辑](file://agent-demo/backend/packages/harness/agent_demo/agents/middlewares/uploads_middleware.py)
- [文件转换工具](file://agent-demo/backend/packages/harness/agent_demo/utils/file_conversion.py)
- [上传API接口定义:1-68](file://agent-demo/frontend/src/core/uploads/api.ts#L1-L68)

## 架构概览
文件上传从浏览器到后端的典型流程如下：

```mermaid
sequenceDiagram
participant Browser as "浏览器"
participant Frontend as "前端上传API<br/>frontend/src/core/uploads/api.ts"
participant Gateway as "上传路由<br/>app/gateway/routers/uploads.py"
participant Middleware as "上传中间件<br/>packages/harness/agent_demo/agents/middlewares/uploads_middleware.py"
participant Converter as "文件转换工具<br/>packages/harness/agent_demo/utils/file_conversion.py"
Browser->>Frontend : "选择文件并触发上传"
Frontend->>Gateway : "POST /api/threads/{thread_id}/uploads<br/>multipart/form-data"
Gateway->>Gateway : "校验上传规模限制"
Gateway->>Middleware : "解析文件字段并规范化路径"
Middleware-->>Gateway : "返回规范化文件列表"
Gateway->>Converter : "按需转换为Markdown"
Converter-->>Gateway : "返回转换后的Markdown信息"
Gateway-->>Frontend : "标准化上传响应"
Frontend-->>Browser : "展示上传结果与文件信息"
```

**图表来源**
- [上传API接口定义:45-68](file://agent-demo/frontend/src/core/uploads/api.ts#L45-L68)
- [上传路由实现](file://agent-demo/backend/app/gateway/routers/uploads.py)
- [上传中间件逻辑](file://agent-demo/backend/packages/harness/agent_demo/agents/middlewares/uploads_middleware.py)
- [文件转换工具](file://agent-demo/backend/packages/harness/agent_demo/utils/file_conversion.py)

## 详细组件分析

### 上传路由（/api/threads/{thread_id}/uploads）
- 请求方法：POST
- 内容类型：multipart/form-data
- 请求体字段：
  - files：一个或多个文件（支持多文件同时上传）
- 上传限制（默认）：
  - 最大文件数量：10个
  - 单文件最大大小：50 MiB
  - 单次请求总大小：100 MiB
- 响应字段：
  - success：布尔值，表示上传是否成功
  - files：数组，包含每个文件的详细信息
  - message：字符串，描述本次操作的结果
  - skipped_files：数组，被跳过的文件名列表（如有）

上传响应示例字段说明：
- filename：原始文件名
- size：文件大小（字节）
- path：后端存储路径
- virtual_path：虚拟路径（对外暴露的标准路径）
- artifact_url：用于下载/预览的访问地址
- markdown_file：转换后的Markdown文件名（如适用）
- markdown_path：Markdown文件的后端存储路径
- markdown_virtual_path：Markdown文件的虚拟路径
- markdown_artifact_url：Markdown文件的访问地址

注意：当启用文档转Markdown功能时，系统会为PDF、PPT、Excel、Word等文档生成对应的Markdown版本，便于后续索引与检索。

**章节来源**
- [文件上传功能:15-46](file://agent-demo/backend/docs/FILE_UPLOAD.md#L15-L46)
- [上传API接口定义:22-27](file://agent-demo/frontend/src/core/uploads/api.ts#L22-L27)

### 上传中间件（文件字段解析与校验）
- 规范化路径：强制将文件路径统一为虚拟路径（/mnt/user-data/uploads/...），屏蔽前端传入的任意路径。
- 过滤规则：
  - 忽略空文件名条目
  - 若文件不存在于磁盘上，则跳过该条目
- 作用：确保Agent仅感知有效且规范化的文件路径，提升安全性与一致性。

```mermaid
flowchart TD
Start(["进入中间件"]) --> Parse["解析消息中的文件字段"]
Parse --> ValidateName{"文件名为空？"}
ValidateName --> |是| SkipEmpty["跳过该条目"]
ValidateName --> |否| Normalize["规范化为虚拟路径"]
Normalize --> Exists{"文件存在于磁盘？"}
Exists --> |否| SkipMissing["跳过该条目"]
Exists --> |是| Keep["保留该文件条目"]
SkipEmpty --> Next["继续下一个条目"]
SkipMissing --> Next
Keep --> Next
Next --> End(["返回规范化文件列表"])
```

**图表来源**
- [上传中间件核心逻辑测试:77-98](file://agent-demo/backend/tests/test_uploads_middleware_core_logic.py#L77-L98)

**章节来源**
- [上传中间件核心逻辑测试:77-98](file://agent-demo/backend/tests/test_uploads_middleware_core_logic.py#L77-L98)

### 文件转换工具（可选的文档转Markdown）
- 支持格式：PDF、PPT、Excel、Word等Office文档与PDF
- 转换目标：生成对应Markdown文件，便于后续索引与检索
- 触发条件：根据配置与业务需求决定是否执行转换

**章节来源**
- [文件转换工具](file://agent-demo/backend/packages/harness/agent_demo/utils/file_conversion.py)

### 前端上传API封装
- 接口名称：uploadFiles(threadId, files)
- 行为：
  - 将多个File对象组装为FormData
  - 发送POST请求至后端上传端点
  - 对非2xx响应抛出错误，错误信息来自响应体的detail字段
- 返回值：UploadResponse对象，包含success、files、message与skipped_files字段

**章节来源**
- [上传API接口定义:45-68](file://agent-demo/frontend/src/core/uploads/api.ts#L45-L68)

### 下载与文件信息查询（辅助能力）
- 列出文件：GET /api/threads/{thread_id}/uploads/list
- 删除文件：DELETE /api/threads/{thread_id}/uploads/{filename}
- 访问方式：通过artifact_url进行下载与预览；若存在Markdown版本，也可通过markdown_artifact_url访问

前端示例参考：
- 列出文件并生成下载/预览链接
- 删除指定文件

**章节来源**
- [路径示例与前端调用:161-192](file://agent-demo/backend/docs/PATH_EXAMPLES.md#L161-L192)

## 依赖关系分析
- 前端上传API依赖后端上传路由提供的端点
- 上传路由依赖上传中间件进行文件字段解析与校验
- 上传路由可选地调用文件转换工具生成Markdown
- 文档与测试用例覆盖上传路由与中间件的核心行为

```mermaid
graph LR
FE["前端上传API"] --> ROUTER["上传路由"]
ROUTER --> MW["上传中间件"]
ROUTER --> CONVERT["文件转换工具"]
DOC["上传功能文档"] --> FE
DOC --> ROUTER
TEST_R["上传路由测试"] --> ROUTER
TEST_MW["上传中间件测试"] --> MW
```

**图表来源**
- [上传API接口定义:1-68](file://agent-demo/frontend/src/core/uploads/api.ts#L1-L68)
- [上传路由实现](file://agent-demo/backend/app/gateway/routers/uploads.py)
- [上传中间件逻辑](file://agent-demo/backend/packages/harness/agent_demo/agents/middlewares/uploads_middleware.py)
- [文件转换工具](file://agent-demo/backend/packages/harness/agent_demo/utils/file_conversion.py)
- [文件上传功能:1-46](file://agent-demo/backend/docs/FILE_UPLOAD.md#L1-L46)
- [上传测试用例](file://agent-demo/backend/tests/test_uploads_router.py)
- [上传中间件核心逻辑测试:77-98](file://agent-demo/backend/tests/test_uploads_middleware_core_logic.py#L77-L98)

**章节来源**
- [上传测试用例](file://agent-demo/backend/tests/test_uploads_router.py)
- [上传中间件核心逻辑测试:77-98](file://agent-demo/backend/tests/test_uploads_middleware_core_logic.py#L77-L98)

## 性能考虑
- 多文件上传：建议控制单次上传文件数量与总大小，避免超出默认限制导致请求失败
- 文档转换：转Markdown可能消耗较多时间与资源，建议在必要时开启，并合理安排并发
- 存储策略：文件按线程隔离存储，避免跨线程冲突，但需关注磁盘空间占用

## 故障排除指南
- 413 Payload Too Large：超过默认上传限制（文件数/单文件/总大小）。可通过配置调整或减少上传文件数量与体积
- 上传失败：检查前端错误信息（detail字段），确认文件是否存在、路径是否正确
- 文件未出现在Agent中：确认上传中间件是否将文件路径规范化为虚拟路径，且文件确实在磁盘上存在

**章节来源**
- [文件上传功能:25-25](file://agent-demo/backend/docs/FILE_UPLOAD.md#L25-L25)
- [上传中间件核心逻辑测试:82-91](file://agent-demo/backend/tests/test_uploads_middleware_core_logic.py#L82-L91)

## 结论
文件上传API提供了完整的多文件上传、可选文档转换、线程隔离存储与Agent感知能力。通过默认的上传限制与中间件校验，系统在易用性与安全性之间取得平衡。配合前端统一的上传接口与文档示例，开发者可以快速集成并扩展上传功能。

## 附录

### API端点一览
- 上传文件
  - 方法：POST
  - 路径：/api/threads/{thread_id}/uploads
  - 内容类型：multipart/form-data
  - 请求体字段：files（一个或多个文件）
  - 响应字段：success、files、message、skipped_files
- 列出文件
  - 方法：GET
  - 路径：/api/threads/{thread_id}/uploads/list
- 删除文件
  - 方法：DELETE
  - 路径：/api/threads/{thread_id}/uploads/{filename}

**章节来源**
- [文件上传功能:15-46](file://agent-demo/backend/docs/FILE_UPLOAD.md#L15-L46)
- [路径示例与前端调用:161-192](file://agent-demo/backend/docs/PATH_EXAMPLES.md#L161-L192)