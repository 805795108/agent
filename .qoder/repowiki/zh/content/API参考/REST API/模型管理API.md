# 模型管理API

<cite>
**本文引用的文件**
- [models.py](file://agent-demo/backend/app/gateway/routers/models.py)
- [app.py](file://agent-demo/backend/app/gateway/app.py)
- [nginx.conf](file://agent-demo/agent-demo/docker/nginx/nginx.conf)
- [CONFIGURATION.md](file://agent-demo/agent-demo/backend/docs/CONFIGURATION.md)
- [ARCHITECTURE.md](file://agent-demo/agent-demo/backend/docs/ARCHITECTURE.md)
- [factory.py](file://agent-demo/agent-demo/backend/packages/harness/agent_demo/models/factory.py)
- [app_config.py](file://agent-demo/agent-demo/backend/packages/harness/agent_demo/config/app_config.py)
- [test_model_factory.py](file://agent-demo/agent-demo/backend/tests/test_model_factory.py)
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
本文件为模型管理API的权威技术文档，覆盖以下能力：
- 模型列表查询：获取系统中已配置的所有模型及其元数据
- 模型配置管理：新增、更新、删除模型配置
- 供应商切换：通过配置项选择不同模型供应商（如OpenAI、Claude等）
- 模型参数设置：支持推理模式、思考模式、视觉能力、自定义基础地址等
- 运行时测试：验证模型配置可解析性（不进行付费调用）

文档同时说明支持的模型提供商类型、请求/响应格式、错误处理策略，并提供实际的调用示例路径。

## 项目结构
模型管理API位于后端网关层，通过FastAPI路由暴露，挂载在统一的网关应用中并通过Nginx代理转发到后端服务。

```mermaid
graph TB
subgraph "前端"
FE["浏览器/客户端"]
end
subgraph "网关(Nginx)"
NGINX["location /api/*<br/>反向代理到网关"]
end
subgraph "后端网关"
APP["FastAPI 应用<br/>include_router(models.router)"]
MODELS["/api/models 路由组"]
end
FE --> NGINX --> APP --> MODELS
```

图表来源
- [app.py:355-356](file://agent-demo/backend/app/gateway/app.py#L355-L356)
- [nginx.conf:76-109](file://agent-demo/agent-demo/docker/nginx/nginx.conf#L76-L109)

章节来源
- [app.py:355-356](file://agent-demo/backend/app/gateway/app.py#L355-L356)
- [nginx.conf:76-109](file://agent-demo/agent-demo/docker/nginx/nginx.conf#L76-L109)

## 核心组件
- 路由器：/api/models，标签为“models”
- 数据模型：
  - 列表响应：ModelsListResponse
  - 单个模型响应：ModelResponse
  - 配置请求体：ModelConfigRequest
- 关键函数：
  - 列出模型：list_models
  - 获取单个模型：get_model
  - 新增/更新模型：upsert_model
  - 更新模型：update_model
  - 删除模型：delete_model
  - 测试模型连通性：test_model

章节来源
- [models.py:11-11](file://agent-demo/backend/app/gateway/routers/models.py#L11-L11)
- [models.py:25-67](file://agent-demo/backend/app/gateway/routers/models.py#L25-L67)
- [models.py:139-143](file://agent-demo/backend/app/gateway/routers/models.py#L139-L143)
- [models.py:146-204](file://agent-demo/backend/app/gateway/routers/models.py#L146-L204)
- [models.py:207-248](file://agent-demo/backend/app/gateway/routers/models.py#L207-L248)
- [models.py:251-284](file://agent-demo/backend/app/gateway/routers/models.py#L251-L284)

## 架构总览
模型管理API通过网关应用注册并挂载，Nginx将/api前缀的请求转发至网关。模型配置存储于YAML文件，运行时由AppConfig加载；工厂模块负责按配置实例化具体供应商模型。

```mermaid
graph TB
CLIENT["客户端"] --> Nginx["Nginx 反向代理"]
Nginx --> Gateway["FastAPI 网关应用"]
Gateway --> Router["/api/models 路由"]
Router --> ConfigFile["config.yaml(YAML)"]
Router --> AppConfig["AppConfig 加载配置"]
AppConfig --> Factory["模型工厂 create_chat_model()"]
Factory --> Provider["供应商实现(LangChain/自定义)"]
```

图表来源
- [app.py:355-356](file://agent-demo/backend/app/gateway/app.py#L355-L356)
- [nginx.conf:76-109](file://agent-demo/agent-demo/docker/nginx/nginx.conf#L76-L109)
- [factory.py:101-132](file://agent-demo/agent-demo/backend/packages/harness/agent_demo/models/factory.py#L101-L132)
- [app_config.py:336-345](file://agent-demo/agent-demo/backend/packages/harness/agent_demo/config/app_config.py#L336-L345)

## 详细组件分析

### 模型列表查询
- 端点：GET /api/models
- 功能：返回所有已配置模型的只读信息，包含名称、显示名、描述、是否支持思考/推理、基础地址、是否配置了密钥等
- 响应：ModelsListResponse，包含模型数组与token_usage显示开关
- 错误：无（未找到时返回空数组）

```mermaid
sequenceDiagram
participant C as "客户端"
participant G as "网关"
participant R as "models 路由"
participant CFG as "AppConfig"
participant RESP as "ModelsListResponse"
C->>G : GET /api/models
G->>R : 调用 list_models()
R->>CFG : 读取 config.models
CFG-->>R : 返回模型列表
R->>RESP : 组装响应(过滤敏感字段)
RESP-->>C : 200 {models[], token_usage}
```

图表来源
- [models.py:146-204](file://agent-demo/backend/app/gateway/routers/models.py#L146-L204)
- [app_config.py:336-345](file://agent-demo/agent-demo/backend/packages/harness/agent_demo/config/app_config.py#L336-L345)

章节来源
- [models.py:146-204](file://agent-demo/backend/app/gateway/routers/models.py#L146-L204)

### 获取单个模型详情
- 端点：GET /api/models/{model_name}
- 功能：按名称返回指定模型的详细信息
- 错误：404 未找到

```mermaid
sequenceDiagram
participant C as "客户端"
participant G as "网关"
participant R as "models 路由"
participant CFG as "AppConfig"
participant RESP as "ModelResponse"
C->>G : GET /api/models/{model_name}
G->>R : 调用 get_model()
R->>CFG : get_model_config(name)
alt 找到
CFG-->>R : 返回模型配置
R->>RESP : 组装响应
RESP-->>C : 200 {model details}
else 未找到
CFG-->>R : None
R-->>C : 404
end
```

图表来源
- [models.py:207-248](file://agent-demo/backend/app/gateway/routers/models.py#L207-L248)
- [app_config.py:336-345](file://agent-demo/agent-demo/backend/packages/harness/agent_demo/config/app_config.py#L336-L345)

章节来源
- [models.py:207-248](file://agent-demo/backend/app/gateway/routers/models.py#L207-L248)

### 创建或更新模型配置
- 端点：POST /api/models
- 功能：新增或更新模型配置；若请求体包含name且与路径中的model_name不一致，会触发400错误
- 请求体：ModelConfigRequest
- 响应：{"status": "ok", "model": {...}}

```mermaid
flowchart TD
Start(["进入 upsert_model"]) --> Read["读取 config.yaml"]
Read --> Build["request.to_config_dict()"]
Build --> Filter["移除同名旧项并追加新项"]
Filter --> Write["写回 config.yaml 并重置AppConfig缓存"]
Write --> Return["返回 {status, model}"]
```

图表来源
- [models.py:105-112](file://agent-demo/backend/app/gateway/routers/models.py#L105-L112)
- [models.py:69-88](file://agent-demo/backend/app/gateway/routers/models.py#L69-L88)

章节来源
- [models.py:251-254](file://agent-demo/backend/app/gateway/routers/models.py#L251-L254)

### 更新模型配置
- 端点：PUT /api/models/{model_name}
- 功能：按名称更新模型配置；要求请求体的name与路径一致
- 错误：400 不一致；404 未找到

章节来源
- [models.py:257-262](file://agent-demo/backend/app/gateway/routers/models.py#L257-L262)

### 删除模型配置
- 端点：DELETE /api/models/{model_name}
- 功能：按名称删除模型配置
- 错误：404 未找到

章节来源
- [models.py:265-269](file://agent-demo/backend/app/gateway/routers/models.py#L265-L269)

### 测试模型连通性
- 端点：POST /api/models/{model_name}/test
- 功能：验证配置可被模型工厂解析（不进行付费调用），返回模型名与供应商类路径
- 错误：404 未找到

章节来源
- [models.py:272-284](file://agent-demo/backend/app/gateway/routers/models.py#L272-L284)

### 支持的模型提供商与参数
- 供应商类路径示例：
  - OpenAI：langchain_openai:ChatOpenAI
  - Claude：agent_demo.models.claude_provider:ClaudeChatModel
  - 自定义CLI：agent_demo.models.openai_codex_provider:CodexChatModel
- 关键配置字段：
  - name/display_name/description：标识与展示
  - use：供应商类路径
  - model：实际供应商模型ID
  - api_key/base_url：认证与自定义基础地址
  - supports_thinking/supports_reasoning_effort/supports_vision：能力开关
  - extra：扩展字段
- 运行时行为：
  - 工厂按配置解析类路径并实例化模型
  - 思考模式/推理努力映射由工厂根据配置合并策略处理

章节来源
- [CONFIGURATION.md:44-80](file://agent-demo/agent-demo/backend/docs/CONFIGURATION.md#L44-L80)
- [ARCHITECTURE.md:220-259](file://agent-demo/agent-demo/backend/docs/ARCHITECTURE.md#L220-L259)
- [factory.py:101-132](file://agent-demo/agent-demo/backend/packages/harness/agent_demo/models/factory.py#L101-L132)
- [models.py:38-88](file://agent-demo/backend/app/gateway/routers/models.py#L38-L88)

## 依赖分析
- 网关应用注册模型路由
- Nginx将/api前缀转发到网关
- 模型配置持久化在YAML文件，运行时由AppConfig加载
- 工厂模块负责将配置映射到具体供应商实现

```mermaid
graph LR
APP["app.py<br/>include_router(models)"] --> MODELS["models.py<br/>/api/models"]
NGINX["nginx.conf<br/>location /api/*"] --> APP
MODELS --> YAML["config.yaml"]
MODELS --> APPCFG["app_config.py<br/>AppConfig"]
APPCFG --> FACTORY["factory.py<br/>create_chat_model()"]
```

图表来源
- [app.py:355-356](file://agent-demo/backend/app/gateway/app.py#L355-L356)
- [nginx.conf:76-109](file://agent-demo/agent-demo/docker/nginx/nginx.conf#L76-L109)
- [models.py:126-130](file://agent-demo/backend/app/gateway/routers/models.py#L126-L130)
- [app_config.py:336-345](file://agent-demo/agent-demo/backend/packages/harness/agent_demo/config/app_config.py#L336-L345)
- [factory.py:101-132](file://agent-demo/agent-demo/backend/packages/harness/agent_demo/models/factory.py#L101-L132)

章节来源
- [app.py:355-356](file://agent-demo/backend/app/gateway/app.py#L355-L356)
- [nginx.conf:76-109](file://agent-demo/agent-demo/docker/nginx/nginx.conf#L76-L109)
- [models.py:126-130](file://agent-demo/backend/app/gateway/routers/models.py#L126-L130)
- [app_config.py:336-345](file://agent-demo/agent-demo/backend/packages/harness/agent_demo/config/app_config.py#L336-L345)
- [factory.py:101-132](file://agent-demo/agent-demo/backend/packages/harness/agent_demo/models/factory.py#L101-L132)

## 性能考虑
- 配置读写：每次新增/更新/删除都会读取、修改并写回YAML文件，随后重置AppConfig缓存以确保运行时一致性
- 列表查询：直接从内存中的AppConfig模型集合构造响应，避免重复IO
- 连接测试：仅验证配置可解析，不发起外部调用，避免额外延迟与费用

## 故障排除指南
- 400 路径与请求体不一致：当PUT /api/models/{model_name}时，请求体的name必须与路径一致
- 404 未找到：访问不存在的模型名（查询、删除、测试）
- 配置文件异常：YAML根需为映射类型；文件不存在或内容非字典将触发404/400
- 供应商解析失败：use字段的类路径无法解析或实例化，将在运行时工厂阶段抛错

章节来源
- [models.py:259-260](file://agent-demo/backend/app/gateway/routers/models.py#L259-L260)
- [models.py:91-97](file://agent-demo/backend/app/gateway/routers/models.py#L91-L97)
- [models.py:275-276](file://agent-demo/backend/app/gateway/routers/models.py#L275-L276)

## 结论
模型管理API提供了对模型配置的全生命周期管理能力，支持多供应商、灵活参数与安全的运行时测试。通过清晰的请求/响应模型与严格的错误处理，便于前端与自动化工具集成。

## 附录

### API定义与示例路径
- 列出模型
  - 方法：GET
  - 路径：/api/models
  - 示例：[示例响应:161-186](file://agent-demo/backend/app/gateway/routers/models.py#L161-L186)
- 获取单个模型
  - 方法：GET
  - 路径：/api/models/{model_name}
  - 示例：[示例响应:225-233](file://agent-demo/backend/app/gateway/routers/models.py#L225-L233)
- 创建模型
  - 方法：POST
  - 路径：/api/models
  - 请求体：ModelConfigRequest
  - 示例：[示例请求体:38-57](file://agent-demo/backend/app/gateway/routers/models.py#L38-L57)
- 更新模型
  - 方法：PUT
  - 路径：/api/models/{model_name}
  - 请求体：ModelConfigRequest
- 删除模型
  - 方法：DELETE
  - 路径：/api/models/{model_name}
- 测试模型
  - 方法：POST
  - 路径：/api/models/{model_name}/test

章节来源
- [models.py:146-284](file://agent-demo/backend/app/gateway/routers/models.py#L146-L284)

### 供应商与配置要点
- 供应商类路径示例
  - OpenAI：langchain_openai:ChatOpenAI
  - Claude：agent_demo.models.claude_provider:ClaudeChatModel
  - Codex CLI：agent_demo.models.openai_codex_provider:CodexChatModel
- 关键配置字段
  - name/display_name/description/use/model/api_key/base_url/supports_thinking/supports_reasoning_effort/supports_vision/extra
- 运行时行为
  - 工厂按配置解析类路径并实例化模型
  - 思考模式/推理努力映射由工厂根据配置合并策略处理

章节来源
- [CONFIGURATION.md:44-80](file://agent-demo/agent-demo/backend/docs/CONFIGURATION.md#L44-L80)
- [ARCHITECTURE.md:220-259](file://agent-demo/agent-demo/backend/docs/ARCHITECTURE.md#L220-L259)
- [factory.py:101-132](file://agent-demo/agent-demo/backend/packages/harness/agent_demo/models/factory.py#L101-L132)
- [models.py:38-88](file://agent-demo/backend/app/gateway/routers/models.py#L38-L88)