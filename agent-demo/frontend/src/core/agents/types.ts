// ─ Enumerations (FastGPT-compatible) ─────────────────────────────────────

export enum FlowNodeTypeEnum {
  // System
  SYSTEM_CONFIG = "systemConfig",
  WORKFLOW_START = "workflowStart",
  // AI capabilities
  AI_CHAT = "aiChat",
  DATASET_SEARCH = "datasetSearch",
  CLASSIFY_QUESTION = "classifyQuestion",
  CONTENT_EXTRACT = "contentExtract",
  TOOL_CALL = "toolCall",
  // Interactive
  USER_SELECT = "userSelect",
  FORM_INPUT = "formInput",
  // Tools
  TEXT_EDITOR = "textEditor",
  ANSWER = "answer",
  HTTP_REQUEST = "httpRequest",
  IF_ELSE = "ifElse",
  VARIABLE_UPDATE = "variableUpdate",
  CODE = "code",
  PARALLEL_RUN = "parallelRun",
  LOOP_RUN = "loopRun",
  READ_FILES = "readFiles",
  // System Tools (FastGPT-compatible)
  WEB_SCRAPER = "webScraper",
  GET_TIME = "getTime",
  HOT_TOPICS = "hotTopics",
  DATABASE_OP = "databaseOp",
  MARKDOWN_CONVERT = "markdownConvert",
  BASE64_PARSE = "base64Parse",
  DALLE3 = "dalle3",
  DOC2X = "doc2x",
  PERPLEXITY = "perplexity",
  ALIYUN_BAILIAN = "aliyunBailian",
  YOUTUBE = "youtube",
  ARXIV = "arxiv",
  METAX_SEARCH = "metaxSearch",
  WECOM_AUTH = "wecomAuth",
  WECOM_SMART_TABLE = "wecomSmartTable",
  DINGTALK_WEBHOOK = "dingtalkWebhook",
  WECOM_WEBHOOK = "wecomWebhook",
}

export enum WorkflowIOValueTypeEnum {
  STRING = "string",
  NUMBER = "number",
  BOOLEAN = "boolean",
  OBJECT = "object",
  ARRAY_STRING = "arrayString",
  ARRAY_NUMBER = "arrayNumber",
  ARRAY_BOOLEAN = "arrayBoolean",
  ARRAY_OBJECT = "arrayObject",
  ARRAY_ANY = "arrayAny",
  ANY = "any",
  CHAT_HISTORY = "chatHistory",
  DATASET_QUOTE = "datasetQuote",
}

export enum FlowNodeInputTypeEnum {
  REFERENCE = "reference",
  INPUT = "input",
  TEXTAREA = "textarea",
  NUMBER_INPUT = "numberInput",
  SWITCH = "switch",
  SELECT = "select",
  JSON_EDITOR = "jsonEditor",
  SELECT_LLM_MODEL = "selectLLMModel",
  SELECT_DATASET = "selectDataset",
  HIDDEN = "hidden",
}

export enum FlowNodeOutputTypeEnum {
  SOURCE = "source",
  STATIC = "static",
  DYNAMIC = "dynamic",
}

// ── Node I/O Models ────────────────────────────────────────────────────────

export interface FlowNodeInput {
  key: string;
  label: string;
  render_type_list: FlowNodeInputTypeEnum[];
  value_type?: WorkflowIOValueTypeEnum;
  required?: boolean;
  value?: unknown;
  description?: string;
  placeholder?: string;
  default_value?: unknown;
  selected_type_index?: number;
  can_edit?: boolean;
  list?: Array<{ label: string; value: string }>;
  reference_placeholder?: string;
}

export interface FlowNodeOutput {
  id: string;
  key: string;
  label: string;
  type?: FlowNodeOutputTypeEnum;
  value_type?: WorkflowIOValueTypeEnum;
  value?: unknown;
  description?: string;
  required?: boolean;
}

// ── Workflow Models ────────────────────────────────────────────────────────

export interface FlowNode {
  id: string;
  flow_node_type: FlowNodeTypeEnum;
  name: string;
  position: { x: number; y: number };
  avatar?: string;
  intro?: string;
  tool_id?: string;
  inputs: FlowNodeInput[];
  outputs: FlowNodeOutput[];
  show_status?: boolean;
  children_node_ids?: string[];
  version?: string;
}

export interface FlowEdge {
  source: string;
  source_handle: string;
  target: string;
  target_handle: string;
}

export interface ChatConfigVariable {
  key: string;
  label: string;
  type: "input" | "textarea" | "select" | "numberInput" | "switch";
  required?: boolean;
  default_value?: unknown;
  list?: Array<{ label: string; value: string }>;
}

export interface ChatConfig {
  welcome_text?: string;
  variables?: ChatConfigVariable[];
  file_select_config?: {
    can_select_file?: boolean;
    can_select_img?: boolean;
    can_select_video?: boolean;
    can_select_audio?: boolean;
    max_files?: number;
  };
  tts_config?: {
    type: "none" | "web" | "model";
    model?: string;
    voice?: string;
    speed?: number;
  };
  voice_input?: boolean;
  question_guide?: { open: boolean; model?: string; custom_prompt?: string };
  chat_input_guide?: { open: boolean; custom_url?: string };
  scheduled_execute?: { open: boolean; cron?: string };
  auto_execute?: { open: boolean; default_prompt?: string };
  instruction?: string;
}

export interface FlowDefinition {
  version: number;
  nodes: FlowNode[];
  edges: FlowEdge[];
  chat_config?: ChatConfig;
}

// ── Agent Models ───────────────────────────────────────────────────────────

export interface Agent {
  name: string;
  type: "agent" | "flow";
  description: string;
  avatar?: string;
  model: string | null;
  tool_groups: string[] | null;
  skills: string[] | null;
  soul?: string | null;
  flow?: FlowDefinition | null;
  chat_config?: ChatConfig | null;
}

export interface CreateAgentRequest {
  name: string;
  type: "agent" | "flow";
  description?: string;
  avatar?: string;
  model?: string | null;
  tool_groups?: string[] | null;
  skills?: string[] | null;
  soul?: string;
  flow?: FlowDefinition | null;
  chat_config?: ChatConfig | null;
  template_id?: string | null;
}

export interface UpdateAgentRequest {
  description?: string | null;
  avatar?: string | null;
  model?: string | null;
  tool_groups?: string[] | null;
  skills?: string[] | null;
  soul?: string | null;
  flow?: FlowDefinition | null;
  chat_config?: ChatConfig | null;
}

// ── Node Template Types ────────────────────────────────────────────────────

export interface NodeTemplateCategory {
  type: string;
  label: string;
  list: NodeTemplate[];
}

export interface NodeTemplate {
  id: string;
  flow_node_type: FlowNodeTypeEnum;
  name: string;
  intro: string;
  avatar: string;
  color: string;
  inputs: FlowNodeInput[];
  outputs: FlowNodeOutput[];
}
