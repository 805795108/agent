# 建议API

<cite>
**本文档引用的文件**
- [suggestions.py](file://agent-demo/backend/app/gateway/routers/suggestions.py)
- [test_suggestions_router.py](file://agent-demo/backend/tests/test_suggestions_router.py)
- [app.py](file://agent-demo/backend/app/gateway/app.py)
- [mock-api.ts](file://agent-demo/frontend/tests/e2e/utils/mock-api.ts)
- [suggestion.tsx](file://agent-demo/frontend/src/components/ai-elements/suggestion.tsx)
- [message-list-item.tsx](file://agent-demo/frontend/src/components/workspace/messages/message-list-item.tsx)
- [feedback.ts](file://agent-demo/frontend/src/core/api/feedback.ts)
- [feedback.py](file://agent-demo/backend/app/gateway/routers/feedback.py)
- [test_feedback.py](file://agent-demo/backend/tests/test_feedback.py)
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

## 简介
本文件为智能建议生成系统的完整API文档，涵盖建议生成、采纳与拒绝的全流程。系统基于对话上下文生成后续问题建议，支持前端自动补全与用户反馈收集，形成从建议生成到质量评估的闭环。

## 项目结构
建议系统由后端FastAPI路由、前端组件与反馈模块组成，核心文件分布如下：
- 后端路由：提供建议生成接口与权限控制
- 前端组件：渲染建议按钮与自动补全UI
- 测试文件：覆盖建议生成逻辑与解析流程
- 应用入口：注册建议路由

```mermaid
graph TB
subgraph "后端"
A["app.py<br/>应用入口"]
B["suggestions.py<br/>建议路由"]
C["feedback.py<br/>反馈路由"]
end
subgraph "前端"
D["suggestion.tsx<br/>建议组件"]
E["message-list-item.tsx<br/>消息项与反馈"]
F["mock-api.ts<br/>E2E模拟"]
G["feedback.ts<br/>前端反馈API"]
end
subgraph "测试"
H["test_suggestions_router.py<br/>建议测试"]
I["test_feedback.py<br/>反馈测试"]
end
A --> B
A --> C
D --> B
E --> C
F --> B
G --> C
H --> B
I --> C
```

**图表来源**
- [app.py:379-379](file://agent-demo/backend/app/gateway/app.py#L379-L379)
- [suggestions.py:1-168](file://agent-demo/backend/app/gateway/routers/suggestions.py#L1-L168)
- [feedback.py](file://agent-demo/backend/app/gateway/routers/feedback.py)
- [suggestion.tsx:1-80](file://agent-demo/frontend/src/components/ai-elements/suggestion.tsx#L1-L80)
- [message-list-item.tsx:50-87](file://agent-demo/frontend/src/components/workspace/messages/message-list-item.tsx#L50-L87)
- [mock-api.ts:262-309](file://agent-demo/frontend/tests/e2e/utils/mock-api.ts#L262-L309)
- [feedback.ts](file://agent-demo/frontend/src/core/api/feedback.ts)
- [test_suggestions_router.py:79-132](file://agent-demo/backend/tests/test_suggestions_router.py#L79-L132)
- [test_feedback.py:74-106](file://agent-demo/backend/tests/test_feedback.py#L74-L106)

**章节来源**
- [app.py:379-379](file://agent-demo/backend/app/gateway/app.py#L379-L379)
- [suggestions.py:1-168](file://agent-demo/backend/app/gateway/routers/suggestions.py#L1-L168)

## 核心组件
- 建议生成路由：提供POST /api/threads/{thread_id}/suggestions接口，根据最近对话生成后续问题建议
- 建议数据模型：包含SuggestionMessage、SuggestionsRequest、SuggestionsResponse
- 权限控制：基于线程读取权限的装饰器
- 前端建议组件：渲染建议按钮并支持点击触发
- 反馈系统：支持对消息进行点赞/踩反馈，用于质量评估

**章节来源**
- [suggestions.py:16-32](file://agent-demo/backend/app/gateway/routers/suggestions.py#L16-L32)
- [suggestion.tsx:13-80](file://agent-demo/frontend/src/components/ai-elements/suggestion.tsx#L13-L80)

## 架构概览
建议系统采用前后端分离架构，后端负责AI推理与建议生成，前端负责UI渲染与用户交互，反馈模块贯穿整个生命周期。

```mermaid
sequenceDiagram
participant FE as "前端"
participant API as "建议API"
participant LLM as "大模型"
participant FB as "反馈API"
FE->>API : POST /api/threads/{thread_id}/suggestions
API->>LLM : 传入系统指令与对话上下文
LLM-->>API : 返回JSON数组字符串
API->>API : 解析与清洗建议
API-->>FE : { suggestions : [...] }
FE->>FB : 上报反馈点赞/踩
FB-->>FE : 反馈状态
```

**图表来源**
- [suggestions.py:125-168](file://agent-demo/backend/app/gateway/routers/suggestions.py#L125-L168)
- [feedback.py](file://agent-demo/backend/app/gateway/routers/feedback.py)
- [feedback.ts](file://agent-demo/frontend/src/core/api/feedback.ts)

## 详细组件分析

### 建议生成API
- 接口：POST /api/threads/{thread_id}/suggestions
- 功能：基于最近对话生成N条后续问题建议
- 请求参数：
  - thread_id: 线程标识符（路径参数）
  - messages: 最近对话消息列表（必填）
  - n: 建议数量（1-5，默认3）
  - model_name: 可选模型名称覆盖
- 响应格式：包含suggestions字段的JSON数组
- 错误处理：异常时返回空建议列表并记录日志

```mermaid
flowchart TD
Start(["开始"]) --> CheckMsg["检查messages是否为空"]
CheckMsg --> |为空| EmptyResp["返回空建议列表"]
CheckMsg --> |非空| FormatConv["格式化对话内容"]
FormatConv --> ConvEmpty{"对话内容是否为空"}
ConvEmpty --> |是| EmptyResp
ConvEmpty --> |否| BuildPrompt["构建系统指令与用户提示"]
BuildPrompt --> CallLLM["调用大模型生成建议"]
CallLLM --> ParseResp["提取并解析JSON数组"]
ParseResp --> Clean["清洗与截断建议"]
Clean --> ReturnResp["返回建议列表"]
EmptyResp --> End(["结束"])
ReturnResp --> End
```

**图表来源**
- [suggestions.py:132-168](file://agent-demo/backend/app/gateway/routers/suggestions.py#L132-L168)

**章节来源**
- [suggestions.py:125-168](file://agent-demo/backend/app/gateway/routers/suggestions.py#L125-L168)
- [test_suggestions_router.py:91-132](file://agent-demo/backend/tests/test_suggestions_router.py#L91-L132)

### 建议数据模型
- SuggestionMessage：包含role与content字段
- SuggestionsRequest：包含messages、n、model_name
- SuggestionsResponse：包含suggestions数组

```mermaid
classDiagram
class SuggestionMessage {
+string role
+string content
}
class SuggestionsRequest {
+SuggestionMessage[] messages
+int n
+string model_name
}
class SuggestionsResponse {
+string[] suggestions
}
```

**图表来源**
- [suggestions.py:19-32](file://agent-demo/backend/app/gateway/routers/suggestions.py#L19-L32)

**章节来源**
- [suggestions.py:19-32](file://agent-demo/backend/app/gateway/routers/suggestions.py#L19-L32)

### 前端建议组件
- 组件：Suggestions与Suggestion
- 功能：渲染建议按钮列表，支持图标与点击回调
- 交互：点击建议按钮触发父级回调

```mermaid
classDiagram
class Suggestions {
+className
+children
+其他属性...
}
class Suggestion {
+suggestion
+icon
+onClick()
+其他属性...
}
Suggestions --> Suggestion : "渲染多个建议按钮"
```

**图表来源**
- [suggestion.tsx:13-80](file://agent-demo/frontend/src/components/ai-elements/suggestion.tsx#L13-L80)

**章节来源**
- [suggestion.tsx:13-80](file://agent-demo/frontend/src/components/ai-elements/suggestion.tsx#L13-L80)

### 反馈系统
- 前端反馈：消息项支持点赞/踩，支持删除反馈
- 后端反馈：提供反馈增删查列表能力
- 用途：收集用户对建议与回复的质量反馈，用于质量评估

```mermaid
sequenceDiagram
participant FE as "前端"
participant API as "反馈API"
participant Repo as "反馈存储"
FE->>API : POST/DELETE /api/threads/{thread_id}/runs/{run_id}/feedback
API->>Repo : 创建/删除反馈记录
Repo-->>API : 返回操作结果
API-->>FE : 反馈状态
```

**图表来源**
- [message-list-item.tsx:54-87](file://agent-demo/frontend/src/components/workspace/messages/message-list-item.tsx#L54-L87)
- [feedback.py](file://agent-demo/backend/app/gateway/routers/feedback.py)
- [feedback.ts](file://agent-demo/frontend/src/core/api/feedback.ts)

**章节来源**
- [message-list-item.tsx:54-87](file://agent-demo/frontend/src/components/workspace/messages/message-list-item.tsx#L54-L87)
- [feedback.py](file://agent-demo/backend/app/gateway/routers/feedback.py)
- [feedback.ts](file://agent-demo/frontend/src/core/api/feedback.ts)
- [test_feedback.py:74-106](file://agent-demo/backend/tests/test_feedback.py#L74-L106)

## 依赖关系分析
- 应用入口注册建议路由
- 建议路由依赖权限控制装饰器与配置注入
- 前端通过E2E模拟拦截建议接口，确保测试稳定性
- 反馈模块与建议模块解耦，独立维护

```mermaid
graph LR
APP["app.py"] --> ROUTE["suggestions.py"]
ROUTE --> AUTH["权限装饰器"]
ROUTE --> CFG["配置注入"]
FE["前端组件"] --> API["建议API"]
FE --> FB_API["反馈API"]
TEST["测试文件"] --> ROUTE
```

**图表来源**
- [app.py:379-379](file://agent-demo/backend/app/gateway/app.py#L379-L379)
- [suggestions.py:16-16](file://agent-demo/backend/app/gateway/routers/suggestions.py#L16-L16)
- [mock-api.ts:262-309](file://agent-demo/frontend/tests/e2e/utils/mock-api.ts#L262-L309)

**章节来源**
- [app.py:379-379](file://agent-demo/backend/app/gateway/app.py#L379-L379)
- [suggestions.py:16-16](file://agent-demo/backend/app/gateway/routers/suggestions.py#L16-L16)
- [mock-api.ts:262-309](file://agent-demo/frontend/tests/e2e/utils/mock-api.ts#L262-L309)

## 性能考虑
- 建议数量限制：n默认3，最大5，减少LLM输出长度与解析开销
- 对话上下文清洗：去除空白与换行，缩短输入长度
- 异常降级：生成失败时返回空列表，保证前端可用性
- 缓存与并发：建议生成为轻量请求，建议结合前端缓存策略

## 故障排除指南
- 建议为空：检查messages是否为空或格式化后为空；确认系统指令与模型调用是否正常
- JSON解析失败：确认LLM输出符合要求格式；检查解析函数与正则匹配
- 权限错误：确认线程读取权限；检查装饰器配置
- 前端无响应：检查E2E模拟是否正确拦截；确认网络请求与CORS设置

**章节来源**
- [suggestions.py:138-168](file://agent-demo/backend/app/gateway/routers/suggestions.py#L138-L168)
- [test_suggestions_router.py:91-132](file://agent-demo/backend/tests/test_suggestions_router.py#L91-L132)

## 结论
建议API提供了简洁高效的对话建议生成功能，配合前端组件与反馈系统，形成了从建议生成到质量评估的完整闭环。通过合理的参数控制与异常处理，系统在保证用户体验的同时具备良好的可维护性与扩展性。