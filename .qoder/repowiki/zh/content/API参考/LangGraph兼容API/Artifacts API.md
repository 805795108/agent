# 工件 API

<cite>
**本文引用的文件**
- [artifacts.py](file://agent-demo/backend/app/gateway/routers/artifacts.py)
- [path_utils.py](file://agent-demo/backend/app/gateway/path_utils.py)
- [uploads.py](file://agent-demo/backend/app/gateway/routers/uploads.py)
- [uploads/manager.py](file://agent-demo/backend/packages/harness/agent_demo/uploads/manager.py)
- [test_artifacts_router.py](file://agent-demo/backend/tests/test_artifacts_router.py)
- [test_client.py](file://agent-demo/backend/tests/test_client.py)
- [API.md](file://agent-demo/backend/docs/API.md)
- [FILE_UPLOAD.md](file://agent-demo/backend/docs/FILE_UPLOAD.md)
- [PATH_EXAMPLES.md](file://agent-demo/backend/docs/PATH_EXAMPLES.md)
- [present_file_tool.py](file://agent-demo/backend/packages/harness/agent_demo/tools/builtins/present_file_tool.py)
- [tools.py](file://agent-demo/backend/packages/harness/agent_demo/sandbox/tools.py)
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
本文件为工件（Artifacts）API的权威技术文档，覆盖以下内容：
- 工件管理的全部端点：获取工件、上传工件列表、删除工件等
- 每个端点的HTTP方法、URL路径、请求参数、响应格式与错误码
- 请求/响应示例，展示从生成、存储到检索的完整流程
- Artifact 对象的元数据结构、文件存储策略与访问权限控制
- 工件版本管理与批量操作的最佳实践

## 项目结构
工件相关能力由后端网关路由与上传管理器共同实现，并通过虚拟路径解析与沙箱工具保障安全与一致性。

```mermaid
graph TB
subgraph "网关路由"
ART["artifacts.py<br/>GET /api/threads/{thread_id}/artifacts/{path}"]
UPL["uploads.py<br/>POST/GET/DELETE /api/threads/{thread_id}/uploads/*"]
end
subgraph "路径解析与权限"
PATH["path_utils.py<br/>resolve_thread_virtual_path(...)"]
SANDBOX["tools.py<br/>路径映射/权限校验"]
end
subgraph "上传管理"
UPMGR["uploads/manager.py<br/>文件枚举/删除/URL 构建"]
end
subgraph "测试与文档"
T1["test_artifacts_router.py"]
DOC1["API.md / FILE_UPLOAD.md / PATH_EXAMPLES.md"]
end
ART --> PATH
ART --> SANDBOX
UPL --> UPMGR
UPL --> PATH
T1 --> ART
DOC1 --> ART
```

图表来源
- [artifacts.py:99-203](file://agent-demo/backend/app/gateway/routers/artifacts.py#L99-L203)
- [uploads.py:34-396](file://agent-demo/backend/app/gateway/routers/uploads.py#L34-L396)
- [path_utils.py:11-30](file://agent-demo/backend/app/gateway/path_utils.py#L11-L30)
- [uploads/manager.py:220-291](file://agent-demo/backend/packages/harness/agent_demo/uploads/manager.py#L220-L291)
- [tools.py:504-535](file://agent-demo/backend/packages/harness/agent_demo/sandbox/tools.py#L504-L535)

章节来源
- [artifacts.py:1-203](file://agent-demo/backend/app/gateway/routers/artifacts.py#L1-L203)
- [uploads.py:1-396](file://agent-demo/backend/app/gateway/routers/uploads.py#L1-L396)
- [path_utils.py:1-30](file://agent-demo/backend/app/gateway/path_utils.py#L1-L30)
- [uploads/manager.py:220-291](file://agent-demo/backend/packages/harness/agent_demo/uploads/manager.py#L220-L291)

## 核心组件
- 工件获取路由：负责根据线程ID与虚拟路径返回文件内容或作为附件下载，自动识别文本/二进制/活动内容类型并强制安全策略。
- 路径解析工具：将沙箱内虚拟路径解析为宿主机实际路径，执行前缀校验与路径穿越检测。
- 上传路由与管理器：提供上传、列出、删除接口，生成工件URL，支持文档自动转换与配套Markdown。
- 权限与沙箱工具：限制写入、只读访问与自定义挂载，确保工件目录隔离与安全。

章节来源
- [artifacts.py:99-203](file://agent-demo/backend/app/gateway/routers/artifacts.py#L99-L203)
- [path_utils.py:11-30](file://agent-demo/backend/app/gateway/path_utils.py#L11-L30)
- [uploads.py:213-396](file://agent-demo/backend/app/gateway/routers/uploads.py#L213-L396)
- [uploads/manager.py:220-291](file://agent-demo/backend/packages/harness/agent_demo/uploads/manager.py#L220-L291)
- [tools.py:654-690](file://agent-demo/backend/packages/harness/agent_demo/sandbox/tools.py#L654-L690)

## 架构总览
下图展示了“生成工件 → 存储于线程工作区 → 通过虚拟路径访问”的整体流程。

```mermaid
sequenceDiagram
participant Agent as "AI代理"
participant GW as "网关路由"
participant FS as "宿主机文件系统"
participant VR as "虚拟路径解析"
participant CL as "客户端"
Agent->>GW : "写入输出文件到线程输出目录"
GW->>FS : "持久化文件"
CL->>GW : "GET /api/threads/{thread_id}/artifacts{虚拟路径}"
GW->>VR : "resolve_thread_virtual_path(thread_id, path)"
VR-->>GW : "返回宿主机实际路径"
GW->>FS : "读取文件内容/二进制"
FS-->>GW : "返回内容"
GW-->>CL : "Inline/Download 响应"
```

图表来源
- [artifacts.py:104-203](file://agent-demo/backend/app/gateway/routers/artifacts.py#L104-L203)
- [path_utils.py:11-30](file://agent-demo/backend/app/gateway/path_utils.py#L11-L30)
- [present_file_tool.py:44-80](file://agent-demo/backend/packages/harness/agent_demo/tools/builtins/present_file_tool.py#L44-L80)

## 详细组件分析

### 工件获取端点
- 端点：GET /api/threads/{thread_id}/artifacts/{path}
- 功能：按虚拟路径返回工件文件；对活动内容（HTML/XHTML/SVG）强制下载；文本文件默认以纯文本显示；二进制文件可内联或下载。
- 查询参数：
  - download: 是否强制以附件下载（布尔）。对于活动内容类型，无论该参数如何均强制下载。
- 响应：
  - 文本文件：text/plain 或对应 MIME 类型
  - 二进制文件：application/octet-stream 或对应 MIME 类型
  - 活动内容：强制附件下载（Content-Disposition: attachment）
- 错误码：
  - 400：路径无效、不是文件、非法前缀
  - 403：路径穿越检测失败
  - 404：文件不存在
  - 413：.skill 归档成员过大（超过阈值）
- 示例：
  - 内联查看文本：/api/threads/{thread_id}/artifacts/mnt/user-data/outputs/notes.txt
  - 下载 CSV：/api/threads/{thread_id}/artifacts/mnt/user-data/outputs/data.csv?download=true
  - 活动内容强制下载：/api/threads/{thread_id}/artifacts/mnt/user-data/outputs/report.html?download=false 仍会作为附件返回

章节来源
- [artifacts.py:99-203](file://agent-demo/backend/app/gateway/routers/artifacts.py#L99-L203)
- [test_artifacts_router.py:46-106](file://agent-demo/backend/tests/test_artifacts_router.py#L46-L106)

### 工件列表与删除端点
- 上传与列表
  - POST /api/threads/{thread_id}/uploads：多文件上传，支持单文件大小、总大小与文件数量限制
  - GET /api/threads/{thread_id}/uploads/list：列出当前线程上传目录文件
  - GET /api/threads/{thread_id}/uploads/limits：返回当前应用级上传限制
- 删除
  - DELETE /api/threads/{thread_id}/uploads/{filename}：删除指定文件，支持与可转换文档配套的 .md 清理
- 元数据模型（UploadedFileInfo）关键字段：
  - filename、size、path、virtual_path、artifact_url、extension、modified、original_filename、markdown_file、markdown_path、markdown_virtual_path、markdown_artifact_url
- 错误码：
  - 400：无文件、路径无效、非法前缀
  - 404：文件不存在
  - 413：单文件超限、总大小超限
  - 500：内部错误

章节来源
- [uploads.py:213-396](file://agent-demo/backend/app/gateway/routers/uploads.py#L213-L396)
- [uploads/manager.py:220-291](file://agent-demo/backend/packages/harness/agent_demo/uploads/manager.py#L220-L291)

### 虚拟路径与访问控制
- 虚拟路径前缀：/mnt/user-data/outputs、/mnt/user-data/uploads、/mnt/user-data/workspace 等
- 解析规则：
  - 将虚拟路径映射到线程专属用户数据根目录
  - 严格前缀匹配，拒绝跨段前缀（如 mnt/user-data-evil）
  - 防止路径穿越，仅允许在允许的 per-thread 根目录内访问
- 权限与只读：
  - 技能与 ACP 工作区路径为只读
  - 自定义挂载遵循只读配置
- 示例路径与 URL
  - 前端访问 URL：/api/threads/{thread_id}/artifacts/mnt/user-data/uploads/document.pdf
  - Markdown 工件 URL：/api/threads/{thread_id}/artifacts/mnt/user-data/uploads/document.md

章节来源
- [path_utils.py:11-30](file://agent-demo/backend/app/gateway/path_utils.py#L11-L30)
- [tools.py:504-535](file://agent-demo/backend/packages/harness/agent_demo/sandbox/tools.py#L504-L535)
- [tools.py:654-690](file://agent-demo/backend/packages/harness/agent_demo/sandbox/tools.py#L654-L690)
- [present_file_tool.py:44-80](file://agent-demo/backend/packages/harness/agent_demo/tools/builtins/present_file_tool.py#L44-L80)
- [PATH_EXAMPLES.md:49-107](file://agent-demo/backend/docs/PATH_EXAMPLES.md#L49-L107)
- [FILE_UPLOAD.md:36-40](file://agent-demo/backend/docs/FILE_UPLOAD.md#L36-L40)

### 工件对象元数据结构
- 字段说明（UploadedFileInfo）：
  - filename：文件名
  - size：字节大小
  - path：网关侧沙箱相对路径
  - virtual_path：虚拟路径（供工件访问）
  - artifact_url：工件访问 URL
  - extension：扩展名
  - modified：修改时间戳
  - original_filename：原始文件名（当标准化后不同）
  - markdown_file / markdown_path / markdown_virtual_path / markdown_artifact_url：可选的配套 Markdown 文件信息（当启用自动转换时）

章节来源
- [uploads.py:42-57](file://agent-demo/backend/app/gateway/routers/uploads.py#L42-L57)
- [uploads/manager.py:220-291](file://agent-demo/backend/packages/harness/agent_demo/uploads/manager.py#L220-L291)

### 文件存储策略与访问权限
- 存储位置：
  - 输出目录：/mnt/user-data/outputs（用于代理生成的工件）
  - 上传目录：/mnt/user-data/uploads（用于用户上传与转换后的 Markdown）
- 访问控制：
  - 仅允许线程所有者访问其工件
  - 路径解析与权限检查贯穿请求生命周期
  - 活动内容（HTML/XHTML/SVG）一律强制下载，避免脚本注入风险
- 安全加固：
  - 路径穿越检测
  - .skill 归档成员大小上限（预解压阶段即拒绝过大成员）
  - 只读策略与自定义挂载只读配置

章节来源
- [artifacts.py:17-25](file://agent-demo/backend/app/gateway/routers/artifacts.py#L17-L25)
- [artifacts.py:138-175](file://agent-demo/backend/app/gateway/routers/artifacts.py#L138-L175)
- [path_utils.py:25-30](file://agent-demo/backend/app/gateway/path_utils.py#L25-L30)
- [tools.py:654-690](file://agent-demo/backend/packages/harness/agent_demo/sandbox/tools.py#L654-L690)
- [test_client.py:3007-3148](file://agent-demo/backend/tests/test_client.py#L3007-L3148)

### 版本管理与批量操作最佳实践
- 版本管理建议：
  - 使用带时间戳或序号的文件名（如 report_v1.2.pdf），避免覆盖
  - 通过虚拟路径区分不同版本（例如在 outputs 下按子目录组织）
- 批量操作建议：
  - 优先使用上传接口一次提交多个文件，减少往返
  - 使用列表接口批量确认文件存在性
  - 删除时注意清理配套 Markdown（若已生成）

章节来源
- [uploads.py:213-396](file://agent-demo/backend/app/gateway/routers/uploads.py#L213-L396)
- [uploads/manager.py:252-283](file://agent-demo/backend/packages/harness/agent_demo/uploads/manager.py#L252-L283)

## 依赖关系分析

```mermaid
graph LR
A["artifacts.py:get_artifact"] --> B["path_utils.py:resolve_thread_virtual_path"]
A --> C["tools.py:路径映射/权限校验"]
D["uploads.py:upload_files"] --> E["uploads/manager.py:list/delete/url"]
D --> B
F["test_artifacts_router.py"] --> A
G["API.md / FILE_UPLOAD.md / PATH_EXAMPLES.md"] --> A
```

图表来源
- [artifacts.py:99-203](file://agent-demo/backend/app/gateway/routers/artifacts.py#L99-L203)
- [path_utils.py:11-30](file://agent-demo/backend/app/gateway/path_utils.py#L11-L30)
- [uploads.py:213-396](file://agent-demo/backend/app/gateway/routers/uploads.py#L213-L396)
- [uploads/manager.py:220-291](file://agent-demo/backend/packages/harness/agent_demo/uploads/manager.py#L220-L291)
- [test_artifacts_router.py:1-120](file://agent-demo/backend/tests/test_artifacts_router.py#L1-L120)
- [API.md:514-519](file://agent-demo/backend/docs/API.md#L514-L519)
- [FILE_UPLOAD.md:36-40](file://agent-demo/backend/docs/FILE_UPLOAD.md#L36-L40)
- [PATH_EXAMPLES.md:49-68](file://agent-demo/backend/docs/PATH_EXAMPLES.md#L49-L68)

章节来源
- [artifacts.py:99-203](file://agent-demo/backend/app/gateway/routers/artifacts.py#L99-L203)
- [uploads.py:213-396](file://agent-demo/backend/app/gateway/routers/uploads.py#L213-L396)
- [path_utils.py:11-30](file://agent-demo/backend/app/gateway/path_utils.py#L11-L30)
- [uploads/manager.py:220-291](file://agent-demo/backend/packages/harness/agent_demo/uploads/manager.py#L220-L291)

## 性能考量
- 文本文件内联：对小文本直接读取并返回，适合快速预览
- 二进制文件：采用流式响应，避免一次性加载大文件至内存
- .skill 归档预览：为避免重复解压，设置缓存头（私有缓存，5分钟）
- 上传写入：分块写入，实时校验单文件与总大小限制，失败时清理临时文件

章节来源
- [artifacts.py:161-163](file://agent-demo/backend/app/gateway/routers/artifacts.py#L161-L163)
- [uploads.py:166-195](file://agent-demo/backend/app/gateway/routers/uploads.py#L166-L195)

## 故障排查指南
- 400/403/404：检查虚拟路径是否以正确前缀开头、是否存在目录穿越、目标是否为文件
- 413：确认单文件大小与总大小未超过限制；.skill 成员过大时需拆分或压缩
- 下载行为异常：活动内容（HTML/XHTML/SVG）会强制下载，这是安全策略
- 上传失败：检查文件名是否安全、目标目录权限、是否超出配额

章节来源
- [path_utils.py:25-30](file://agent-demo/backend/app/gateway/path_utils.py#L25-L30)
- [artifacts.py:180-184](file://agent-demo/backend/app/gateway/routers/artifacts.py#L180-L184)
- [uploads.py:181-184](file://agent-demo/backend/app/gateway/routers/uploads.py#L181-L184)
- [test_artifacts_router.py:46-106](file://agent-demo/backend/tests/test_artifacts_router.py#L46-L106)
- [test_client.py:3007-3148](file://agent-demo/backend/tests/test_client.py#L3007-L3148)

## 结论
工件 API 提供了安全、可控且高效的工件访问与管理能力。通过严格的虚拟路径解析与权限控制、对活动内容的强制下载策略以及完善的上传/列表/删除接口，能够满足从生成到检索的全链路需求。建议在生产环境中结合版本命名与批量操作策略，进一步提升可维护性与用户体验。

## 附录

### 端点一览与示例

- 获取工件
  - 方法：GET
  - 路径：/api/threads/{thread_id}/artifacts/{path}
  - 查询参数：download（布尔）
  - 示例：
    - 内联查看：/api/threads/{thread_id}/artifacts/mnt/user-data/outputs/notes.txt
    - 强制下载：/api/threads/{thread_id}/artifacts/mnt/user-data/outputs/data.csv?download=true
- 上传工件
  - 方法：POST
  - 路径：/api/threads/{thread_id}/uploads
  - 表单字段：files（多文件）
  - 返回：UploadResponse（包含 UploadedFileInfo 列表）
- 列出工件
  - 方法：GET
  - 路径：/api/threads/{thread_id}/uploads/list
  - 返回：UploadListResponse（files、count）
- 上传限制
  - 方法：GET
  - 路径：/api/threads/{thread_id}/uploads/limits
  - 返回：UploadLimits（max_files、max_file_size、max_total_size）
- 删除工件
  - 方法：DELETE
  - 路径：/api/threads/{thread_id}/uploads/{filename}
  - 返回：删除成功消息（含 success 与 message）

章节来源
- [uploads.py:213-396](file://agent-demo/backend/app/gateway/routers/uploads.py#L213-L396)
- [API.md:514-519](file://agent-demo/backend/docs/API.md#L514-L519)
- [PATH_EXAMPLES.md:49-68](file://agent-demo/backend/docs/PATH_EXAMPLES.md#L49-L68)