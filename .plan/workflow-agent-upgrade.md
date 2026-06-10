# Agent 创建 & 工作流编辑器升级方案（对标 FastGPT）

## Context

当前 agent-demo 的 Agent 创建页面只有简单的 toggle 按钮选择类型，工作流编辑器仅有 8 个硬编码节点且无配置面板。用户希望完全参考 FastGPT 的 UI 和功能，实现：
1. **卡片式创建页面** — 区分"对话 Agent"（保持现有流程）和"工作流 Agent"
2. **全功能工作流编辑器** — 30+ 节点类型、分类节点面板、节点配置面板、系统配置面板
3. **前后端同步改造** — 数据模型、API、编译器、前端 UI 全面升级

---

## Task 1: 后端数据模型升级

**文件**: `backend/packages/harness/agent_demo/config/agents_config.py`

### 1.1 新增枚举类型
```python
class FlowNodeTypeEnum(StrEnum):
    # 系统
    SYSTEM_CONFIG = "systemConfig"
    WORKFLOW_START = "workflowStart"
    # AI 能力
    AI_CHAT = "aiChat"
    DATASET_SEARCH = "datasetSearch"
    CLASSIFY_QUESTION = "classifyQuestion"
    CONTENT_EXTRACT = "contentExtract"
    TOOL_CALL = "toolCall"
    # 交互
    USER_SELECT = "userSelect"
    FORM_INPUT = "formInput"
    # 工具
    TEXT_EDITOR = "textEditor"
    ANSWER = "answer"
    HTTP_REQUEST = "httpRequest"
    IF_ELSE = "ifElse"
    VARIABLE_UPDATE = "variableUpdate"
    CODE = "code"
    PARALLEL_RUN = "parallelRun"
    LOOP_RUN = "loopRun"
    READ_FILES = "readFiles"

class WorkflowIOValueTypeEnum(StrEnum):
    STRING = "string"
    NUMBER = "number"
    BOOLEAN = "boolean"
    OBJECT = "object"
    ARRAY_STRING = "arrayString"
    ANY = "any"
    CHAT_HISTORY = "chatHistory"
    DATASET_QUOTE = "datasetQuote"

class FlowNodeInputTypeEnum(StrEnum):
    REFERENCE = "reference"
    INPUT = "input"
    TEXTAREA = "textarea"
    NUMBER_INPUT = "numberInput"
    SWITCH = "switch"
    SELECT = "select"
    JSON_EDITOR = "jsonEditor"
    SELECT_LLM_MODEL = "selectLLMModel"
    SELECT_DATASET = "selectDataset"
    HIDDEN = "hidden"

class FlowNodeOutputTypeEnum(StrEnum):
    SOURCE = "source"
    STATIC = "static"
    DYNAMIC = "dynamic"
```

### 1.2 重写 FlowNode / FlowEdge / FlowDefinition
```python
class FlowNodeInput(BaseModel):
    key: str
    label: str
    render_type_list: list[FlowNodeInputTypeEnum]
    value_type: WorkflowIOValueTypeEnum = WorkflowIOValueTypeEnum.ANY
    required: bool = False
    value: Any = None
    description: str = ""
    placeholder: str = ""
    default_value: Any = None
    selected_type_index: int = 0
    can_edit: bool = False
    list: list[dict] | None = None

class FlowNodeOutput(BaseModel):
    id: str
    key: str
    label: str
    type: FlowNodeOutputTypeEnum = FlowNodeOutputTypeEnum.SOURCE
    value_type: WorkflowIOValueTypeEnum = WorkflowIOValueTypeEnum.ANY
    value: Any = None
    description: str = ""

class FlowNode(BaseModel):
    id: str
    flow_node_type: FlowNodeTypeEnum
    name: str
    position: dict[str, float] = {"x": 0, "y": 0}
    avatar: str = ""
    intro: str = ""
    inputs: list[FlowNodeInput] = []
    outputs: list[FlowNodeOutput] = []
    show_status: bool = False
    children_node_ids: list[str] = []

class FlowEdge(BaseModel):
    source: str
    source_handle: str
    target: str
    target_handle: str

class ChatConfig(BaseModel):
    welcome_text: str = ""
    variables: list[dict] = []
    file_select_config: dict = {}
    tts_config: dict = {}
    question_guide: dict = {}
    chat_input_guide: dict = {}
    instruction: str = ""
    auto_execute: dict = {}

class FlowDefinition(BaseModel):
    version: int = 2
    nodes: list[FlowNode]
    edges: list[FlowEdge] = []
    chat_config: ChatConfig = ChatConfig()
```

### 1.3 v1 → v2 自动迁移
在 `load_agent_flow()` 中检测 version 字段，v1 格式自动转换：
- `type: "start"` → `flow_node_type: "workflowStart"`
- `type: "answer"` → `flow_node_type: "answer"`
- `type: "condition"` → `flow_node_type: "ifElse"`
- `type: "llm"` → `flow_node_type: "aiChat"`
- 其他类型映射同理
- edge 的 `source_handle/target_handle` 默认为 `"default"`

### 1.4 AgentConfig 扩展
新增 `avatar: str = ""` 字段。

---

## Task 2: 后端 API 改造

**文件**: `backend/app/gateway/routers/agents.py`

### 2.1 更新 Request/Response Schema
- `AgentCreateRequest` 新增: `avatar`, `chat_config`, `template_id`
- `AgentUpdateRequest` 新增: `avatar`, `chat_config`
- `AgentResponse` 新增: `avatar`, `chat_config`

### 2.2 新增节点模板 API
新建 `backend/app/gateway/routers/workflow.py`:
- `GET /api/workflow/node-templates` — 返回所有可用节点类型及其默认 inputs/outputs（按分类组织）
- `GET /api/agents/templates` — 返回工作流模板列表（可选）

### 2.3 更新创建/更新逻辑
- 创建 flow 类型 Agent 时，自动生成 systemConfig + workflowStart 两个初始节点
- 保存时同步更新 config.yaml 和 flow.json

---

## Task 3: 后端 Flow 编译器重构

**文件**: `backend/packages/harness/agent_demo/agents/flow_agent/compiler.py`

### 3.1 重构为注册式架构
```python
_NODE_HANDLERS: dict[FlowNodeTypeEnum, Callable] = {}

def register_handler(node_type):
    def decorator(fn):
        _NODE_HANDLERS[node_type] = fn
        return fn
    return decorator
```

### 3.2 扩展 FlowState
```python
class FlowState(TypedDict, total=False):
    messages: Annotated[list[AnyMessage], add_messages]
    variables: dict[str, Any]
    node_outputs: dict[str, dict[str, Any]]  # 节点输出缓存
    files: list[dict]
```

### 3.3 变量引用解析
实现 `resolve_reference()` 函数，支持 `[nodeId, outputKey]` 格式的节点间数据传递。

### 3.4 节点处理器实现优先级

| 优先级 | 节点 | 实现方式 |
|--------|------|----------|
| P0 | workflowStart | 映射到 LangGraph START |
| P0 | systemConfig | 跳过，配置提取 |
| P0 | answer | 返回 AIMessage |
| P0 | aiChat | 调用 ChatOpenAI |
| P0 | ifElse | add_conditional_edges |
| P1 | textEditor | 字符串模板渲染 |
| P1 | variableUpdate | 更新 state["variables"] |
| P1 | httpRequest | httpx.AsyncClient |
| P1 | code | sandbox 执行 |
| P1 | datasetSearch | 调用 KB service |
| P2 | classifyQuestion | LLM + conditional_edges |
| P2 | contentExtract | LLM structured output |
| P2 | toolCall | LangChain tools |
| P2 | userSelect | interrupt/resume |
| P2 | loopRun/parallelRun | subgraph / asyncio.gather |
| P3 | readFiles | 文件解析 service |
| P3 | formInput | interrupt/resume |

---

## Task 4: 前端类型定义升级

**文件**: `frontend/src/core/agents/types.ts`

完全重写，新增：
- `FlowNodeTypeEnum` 枚举（18 种节点类型）
- `WorkflowIOValueTypeEnum` 枚举
- `FlowNodeInputTypeEnum` 枚举
- `FlowNodeOutputTypeEnum` 枚举
- `FlowNodeInput` / `FlowNodeOutput` 接口
- `FlowNode` 接口（含 flow_node_type, position, inputs, outputs）
- `FlowEdge` 接口（source_handle/target_handle 改为必填）
- `ChatConfig` 接口
- `FlowDefinition` v2（含 chat_config）
- `Agent` / `CreateAgentRequest` 新增 avatar, chat_config

---

## Task 5: 创建页面改造

**文件**: `frontend/src/app/workspace/agents/new/page.tsx`

### 5.1 新 UI 流程
```
Step 1: 卡片式类型选择
  ┌──────────────┐  ┌──────────────┐
  │ 🤖 对话 Agent │  │ ⚡ 工作流     │
  │ 通过对话描述   │  │ 可视化拖拽编排 │
  │ 创建 Agent   │  │ 精确控制逻辑   │
  └──────────────┘  └──────────────┘

Step 2a (对话 Agent): 保持现有 chat 创建流程（不变）
Step 2b (工作流): 输入名称 → 直接跳转到 /workspace/flows?agent={name}
```

### 5.2 新增组件
- `frontend/src/components/workspace/agents/create/type-selection-step.tsx` — 卡片式类型选择
- `frontend/src/components/workspace/agents/create/agent-type-card.tsx` — 类型卡片

### 5.3 Agent 卡片区分类型
**文件**: `frontend/src/components/workspace/agents/agent-card.tsx`
- flow 类型: 显示 WorkflowIcon，"编辑"按钮跳转到 `/workspace/flows?agent={name}`
- agent 类型: 保持现有 BotIcon + "对话"按钮

---

## Task 6: 工作流编辑器全面重构

**文件**: `frontend/src/components/workspace/flows/flow-editor-workspace.tsx`（重写）

### 6.1 新文件结构
```
flows/
  flow-editor-workspace.tsx          # 主容器
  layout/
    top-bar.tsx                      # 顶部 Tab 栏（应用配置/发布渠道/对话日志 + 运行/保存）
    node-panel.tsx                   # 左侧分类节点面板
  canvas/
    flow-canvas.tsx                  # ReactFlow 画布
    custom-node.tsx                  # 自定义节点渲染（图标+名称+输入输出桩）
    custom-edge.tsx                  # 自定义边
  config-panel/
    index.tsx                        # 右侧配置面板容器
    node-config-form.tsx             # 节点配置表单（根据 renderType 渲染不同输入组件）
    system-config-form.tsx           # 系统配置表单
    input-renderers/                 # 输入组件
      reference-input.tsx            # 引用其他节点输出
      text-input.tsx
      textarea-input.tsx
      number-input.tsx
      switch-input.tsx
      select-input.tsx
      llm-model-select.tsx
      dataset-select.tsx
  hooks/
    use-flow-editor.ts               # 核心逻辑
    use-flow-save.ts                 # 保存逻辑
    use-flow-validate.ts             # 验证逻辑
  store/
    flow-store.ts                    # Zustand store
  templates/
    node-defaults.ts                 # 各节点类型的默认 inputs/outputs 定义
```

### 6.2 左侧节点面板（分类 Tab）
```
Tab: [基础功能] [AI能力] [交互] [工具] [系统]

基础功能: 开始, AI对话, 指定回复, 文本拼接
AI能力: 知识库搜索, 问题分类, 内容提取, 工具调用
交互: 用户选择, 表单输入
工具: HTTP请求, 代码运行, 判断器, 变量更新, 循环, 并行执行, 文档解析
系统: 系统配置
```

交互: 点击节点 → 添加到画布中央；支持拖拽添加。

### 6.3 自定义节点渲染
画布中的节点卡片结构:
```
┌──────────────────────┐
│ 🤖 AI 对话       ⋮  │  ← Header
├──────────────────────┤
│ ● 模型    [select ▼] │  ← Input handles（左侧连接桩）
│ ● 系统提示 [textarea]│
│ ● 用户输入 [reference]│
├──────────────────────┤
│ ○ AI 回复            │  ← Output handles（右侧连接桩）
──────────────────────┘
```

### 6.4 右侧配置面板
点击节点 → 展示该节点的 inputs/outputs 编辑表单。根据 `input.render_type_list[selected_type_index]` 动态渲染对应输入组件。

### 6.5 系统配置面板
点击 systemConfig 节点或顶部"应用配置"Tab 时展开，包含:
- 对话开场白
- 全局变量（可动态添加/删除）
- 文件上传配置
- 语音播报/输入
- 猜你想问
- 定时执行
- 自动执行
- 输入引导

### 6.6 Zustand Store
```typescript
interface FlowEditorState {
  nodes: FlowNode[];
  edges: FlowEdge[];
  selectedNodeId: string | null;
  chatConfig: ChatConfig;
  isDirty: boolean;
  activeTab: "config" | "publish" | "logs";
  addNode, updateNode, deleteNode, selectNode,
  addEdge, deleteEdge,
  updateChatConfig, save, validate
}
```

---

## Task 7: 节点模板定义

**文件**: `frontend/src/components/workspace/flows/templates/node-defaults.ts`

为每种节点类型定义默认的 inputs 和 outputs（参考 FastGPT 的 template 定义）:

```typescript
// 示例: AI 对话节点
const aiChatDefaults = {
  flow_node_type: "aiChat",
  name: "AI 对话",
  inputs: [
    { key: "model", label: "AI 模型", render_type_list: ["selectLLMModel"], value: "gpt-4", required: true },
    { key: "systemPrompt", label: "系统提示词", render_type_list: ["textarea"], value: "" },
    { key: "history", label: "历史消息", render_type_list: ["reference"], value_type: "chatHistory" },
    { key: "userChatInput", label: "用户输入", render_type_list: ["reference"], value_type: "string", required: true },
  ],
  outputs: [
    { id: "answerText", key: "answerText", label: "AI 回复", type: "source", value_type: "string" },
  ],
};
```

---

## Task 8: 验证与测试

### 8.1 后端测试
- `backend/tests/test_agents_config_v2.py` — 数据模型 v2 序列化/反序列化 + v1 迁移
- `backend/tests/test_flow_compiler_v2.py` — 编译器各节点类型

### 8.2 前端验证
- 创建对话 Agent → 走原有 chat 流程 → 确认无 regression
- 创建工作流 Agent → 输入名称 → 跳转编辑器 → 添加节点 → 连线 → 配置 → 保存
- 保存后在 Agent 列表看到 flow 类型卡片 → 点击编辑回到编辑器
- 运行工作流 → 验证各节点执行正确

---

## 实现顺序

```
Task 1 (后端数据模型) ────→ Task 4 (前端类型) ──┬──→ Task 5 (创建页面)
                        │                        └──→ Task 6 (编辑器) + Task 7 (节点模板)
                        │
                        └──→ Task 2 (API) + Task 3 (编译器)
```

- Task 1 和 Task 4 可并行（前后端类型定义独立）
- Task 5/6/7 和 Task 2/3 可并行（前端编辑器和后端编译器独立）
- Task 8 在所有 Task 完成后执行

---

## 关键文件清单

| 类别 | 文件路径 |
|------|----------|
| **后端数据模型** | `backend/packages/harness/agent_demo/config/agents_config.py` |
| **后端编译器** | `backend/packages/harness/agent_demo/agents/flow_agent/compiler.py` |
| **后端 API** | `backend/app/gateway/routers/agents.py` |
| **后端新路由** | `backend/app/gateway/routers/workflow.py` (新建) |
| **前端类型** | `frontend/src/core/agents/types.ts` |
| **前端 API** | `frontend/src/core/agents/api.ts` |
| **前端创建页** | `frontend/src/app/workspace/agents/new/page.tsx` |
| **前端 Agent 卡片** | `frontend/src/components/workspace/agents/agent-card.tsx` |
| **前端编辑器** | `frontend/src/components/workspace/flows/flow-editor-workspace.tsx` |
| **FastGPT 参考** | `FastGPT-main/packages/global/core/workflow/` |
