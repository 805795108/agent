/**
 * Default inputs/outputs for each workflow node type.
 * Used when the user adds a new node to the canvas.
 * Mirrors the backend node-templates API response structure.
 */

import {
  FlowNodeInputTypeEnum,
  FlowNodeOutputTypeEnum,
  FlowNodeTypeEnum,
  WorkflowIOValueTypeEnum,
} from "@/core/agents/types";
import type { FlowNodeInput, FlowNodeOutput } from "@/core/agents/types";

// ── Helpers ────────────────────────────────────────────────────────────────

function inp(
  key: string,
  label: string,
  renderTypeList: FlowNodeInputTypeEnum[],
  valueType: WorkflowIOValueTypeEnum = WorkflowIOValueTypeEnum.ANY,
  required = false,
  value: unknown = undefined,
  description = "",
): FlowNodeInput {
  return { key, label, render_type_list: renderTypeList, value_type: valueType, required, value, description };
}

function out(
  id: string,
  key: string,
  label: string,
  type: FlowNodeOutputTypeEnum = FlowNodeOutputTypeEnum.SOURCE,
  valueType: WorkflowIOValueTypeEnum = WorkflowIOValueTypeEnum.ANY,
): FlowNodeOutput {
  return { id, key, label, type, value_type: valueType };
}

// ── Node Defaults Map ──────────────────────────────────────────────────────

export interface NodeDefault {
  flow_node_type: FlowNodeTypeEnum;
  name: string;
  avatar: string;
  color: string;
  intro: string;
  inputs: FlowNodeInput[];
  outputs: FlowNodeOutput[];
}

export const NODE_DEFAULTS: Record<string, NodeDefault> = {
  [FlowNodeTypeEnum.WORKFLOW_START]: {
    flow_node_type: FlowNodeTypeEnum.WORKFLOW_START,
    name: "开始",
    avatar: "workflow-start",
    color: "blue",
    intro: "工作流的起始节点",
    inputs: [],
    outputs: [out("userChatInput", "userChatInput", "用户问题", FlowNodeOutputTypeEnum.SOURCE, WorkflowIOValueTypeEnum.STRING)],
  },

  [FlowNodeTypeEnum.SYSTEM_CONFIG]: {
    flow_node_type: FlowNodeTypeEnum.SYSTEM_CONFIG,
    name: "系统配置",
    avatar: "system-config",
    color: "pink",
    intro: "配置应用的系统参数",
    inputs: [],
    outputs: [],
  },

  [FlowNodeTypeEnum.AI_CHAT]: {
    flow_node_type: FlowNodeTypeEnum.AI_CHAT,
    name: "AI 对话",
    avatar: "ai-chat",
    color: "blue",
    intro: "调用大语言模型进行对话",
    inputs: [
      inp("model", "AI 模型", [FlowNodeInputTypeEnum.SELECT_LLM_MODEL], WorkflowIOValueTypeEnum.STRING, true, undefined, "选择使用的 LLM 模型"),
      inp("systemPrompt", "系统提示词", [FlowNodeInputTypeEnum.TEXTAREA], WorkflowIOValueTypeEnum.STRING, false, undefined, "设定 AI 的角色和行为"),
      inp("history", "历史消息", [FlowNodeInputTypeEnum.REFERENCE], WorkflowIOValueTypeEnum.CHAT_HISTORY, false, undefined, "对话历史记录"),
      inp("userChatInput", "用户输入", [FlowNodeInputTypeEnum.REFERENCE], WorkflowIOValueTypeEnum.STRING, true, undefined, "当前用户输入"),
    ],
    outputs: [out("answerText", "answerText", "AI 回复", FlowNodeOutputTypeEnum.SOURCE, WorkflowIOValueTypeEnum.STRING)],
  },

  [FlowNodeTypeEnum.ANSWER]: {
    flow_node_type: FlowNodeTypeEnum.ANSWER,
    name: "指定回复",
    avatar: "answer",
    color: "green",
    intro: "直接返回预设的文本内容",
    inputs: [inp("text", "回复内容", [FlowNodeInputTypeEnum.TEXTAREA], WorkflowIOValueTypeEnum.STRING, true)],
    outputs: [out("text", "text", "回复文本", FlowNodeOutputTypeEnum.SOURCE, WorkflowIOValueTypeEnum.STRING)],
  },

  [FlowNodeTypeEnum.TEXT_EDITOR]: {
    flow_node_type: FlowNodeTypeEnum.TEXT_EDITOR,
    name: "文本拼接",
    avatar: "text-editor",
    color: "orange",
    intro: "将多个变量和文本拼接为一段内容",
    inputs: [inp("text", "模板文本", [FlowNodeInputTypeEnum.TEXTAREA], WorkflowIOValueTypeEnum.STRING, true, undefined, "使用 {变量名} 引用其他节点的输出")],
    outputs: [out("text", "text", "拼接结果", FlowNodeOutputTypeEnum.SOURCE, WorkflowIOValueTypeEnum.STRING)],
  },

  [FlowNodeTypeEnum.DATASET_SEARCH]: {
    flow_node_type: FlowNodeTypeEnum.DATASET_SEARCH,
    name: "知识库搜索",
    avatar: "dataset-search",
    color: "teal",
    intro: "从知识库中检索与用户问题相关的内容",
    inputs: [
      inp("datasetIds", "知识库", [FlowNodeInputTypeEnum.SELECT_DATASET], WorkflowIOValueTypeEnum.ARRAY_STRING, true),
      inp("query", "搜索词", [FlowNodeInputTypeEnum.REFERENCE], WorkflowIOValueTypeEnum.STRING, true),
      inp("limit", "返回数量", [FlowNodeInputTypeEnum.NUMBER_INPUT], WorkflowIOValueTypeEnum.NUMBER, false, 5),
    ],
    outputs: [
      out("results", "results", "搜索结果", FlowNodeOutputTypeEnum.SOURCE, WorkflowIOValueTypeEnum.ARRAY_OBJECT),
      out("text", "text", "引用文本", FlowNodeOutputTypeEnum.SOURCE, WorkflowIOValueTypeEnum.STRING),
    ],
  },

  [FlowNodeTypeEnum.CLASSIFY_QUESTION]: {
    flow_node_type: FlowNodeTypeEnum.CLASSIFY_QUESTION,
    name: "问题分类",
    avatar: "classify",
    color: "purple",
    intro: "根据预设类别对用户问题进行分类",
    inputs: [
      inp("model", "AI 模型", [FlowNodeInputTypeEnum.SELECT_LLM_MODEL], WorkflowIOValueTypeEnum.STRING, true),
      inp("userChatInput", "用户输入", [FlowNodeInputTypeEnum.REFERENCE], WorkflowIOValueTypeEnum.STRING, true),
      inp("classes", "分类列表", [FlowNodeInputTypeEnum.TEXTAREA], WorkflowIOValueTypeEnum.STRING, true, undefined, "每行一个分类"),
    ],
    outputs: [out("result", "result", "分类结果", FlowNodeOutputTypeEnum.SOURCE, WorkflowIOValueTypeEnum.STRING)],
  },

  [FlowNodeTypeEnum.CONTENT_EXTRACT]: {
    flow_node_type: FlowNodeTypeEnum.CONTENT_EXTRACT,
    name: "文本内容提取",
    avatar: "content-extract",
    color: "indigo",
    intro: "从文本中提取结构化信息",
    inputs: [
      inp("model", "AI 模型", [FlowNodeInputTypeEnum.SELECT_LLM_MODEL], WorkflowIOValueTypeEnum.STRING, true),
      inp("text", "待提取文本", [FlowNodeInputTypeEnum.REFERENCE], WorkflowIOValueTypeEnum.STRING, true),
      inp("extractKeys", "提取字段", [FlowNodeInputTypeEnum.TEXTAREA], WorkflowIOValueTypeEnum.STRING, true, undefined, "每行一个字段名"),
    ],
    outputs: [out("fields", "fields", "提取结果", FlowNodeOutputTypeEnum.SOURCE, WorkflowIOValueTypeEnum.OBJECT)],
  },

  [FlowNodeTypeEnum.TOOL_CALL]: {
    flow_node_type: FlowNodeTypeEnum.TOOL_CALL,
    name: "工具调用",
    avatar: "tool-call",
    color: "coral",
    intro: "让 AI 自主选择并调用工具",
    inputs: [
      inp("model", "AI 模型", [FlowNodeInputTypeEnum.SELECT_LLM_MODEL], WorkflowIOValueTypeEnum.STRING, true),
      inp("systemPrompt", "系统提示词", [FlowNodeInputTypeEnum.TEXTAREA], WorkflowIOValueTypeEnum.STRING),
      inp("userChatInput", "用户输入", [FlowNodeInputTypeEnum.REFERENCE], WorkflowIOValueTypeEnum.STRING, true),
    ],
    outputs: [out("answerText", "answerText", "AI 回复", FlowNodeOutputTypeEnum.SOURCE, WorkflowIOValueTypeEnum.STRING)],
  },

  [FlowNodeTypeEnum.USER_SELECT]: {
    flow_node_type: FlowNodeTypeEnum.USER_SELECT,
    name: "用户选择",
    avatar: "user-select",
    color: "green",
    intro: "提供选项让用户选择",
    inputs: [
      inp("description", "描述", [FlowNodeInputTypeEnum.TEXTAREA], WorkflowIOValueTypeEnum.STRING),
      inp("options", "选项列表", [FlowNodeInputTypeEnum.TEXTAREA], WorkflowIOValueTypeEnum.STRING, true, undefined, "每行一个选项"),
    ],
    outputs: [out("result", "result", "用户选择", FlowNodeOutputTypeEnum.SOURCE, WorkflowIOValueTypeEnum.STRING)],
  },

  [FlowNodeTypeEnum.FORM_INPUT]: {
    flow_node_type: FlowNodeTypeEnum.FORM_INPUT,
    name: "表单输入",
    avatar: "form-input",
    color: "violet",
    intro: "收集用户填写的表单数据",
    inputs: [inp("fields", "表单字段", [FlowNodeInputTypeEnum.TEXTAREA], WorkflowIOValueTypeEnum.STRING, true, undefined, "每行一个字段: 字段名|类型")],
    outputs: [out("formData", "formData", "表单数据", FlowNodeOutputTypeEnum.SOURCE, WorkflowIOValueTypeEnum.OBJECT)],
  },

  [FlowNodeTypeEnum.HTTP_REQUEST]: {
    flow_node_type: FlowNodeTypeEnum.HTTP_REQUEST,
    name: "HTTP 请求",
    avatar: "http",
    color: "skyBlue",
    intro: "发送 HTTP 请求调用外部 API",
    inputs: [
      inp("url", "请求 URL", [FlowNodeInputTypeEnum.INPUT], WorkflowIOValueTypeEnum.STRING, true),
      inp("method", "请求方法", [FlowNodeInputTypeEnum.SELECT], WorkflowIOValueTypeEnum.STRING, false, "GET"),
      inp("headers", "请求头", [FlowNodeInputTypeEnum.JSON_EDITOR], WorkflowIOValueTypeEnum.OBJECT),
      inp("body", "请求体", [FlowNodeInputTypeEnum.JSON_EDITOR, FlowNodeInputTypeEnum.TEXTAREA], WorkflowIOValueTypeEnum.ANY),
    ],
    outputs: [
      out("statusCode", "statusCode", "状态码", FlowNodeOutputTypeEnum.SOURCE, WorkflowIOValueTypeEnum.NUMBER),
      out("body", "body", "响应体", FlowNodeOutputTypeEnum.SOURCE, WorkflowIOValueTypeEnum.ANY),
      out("respHeaders", "respHeaders", "响应头", FlowNodeOutputTypeEnum.SOURCE, WorkflowIOValueTypeEnum.OBJECT),
    ],
  },

  [FlowNodeTypeEnum.CODE]: {
    flow_node_type: FlowNodeTypeEnum.CODE,
    name: "代码运行",
    avatar: "code",
    color: "gray",
    intro: "执行自定义代码",
    inputs: [
      inp("code", "代码", [FlowNodeInputTypeEnum.TEXTAREA], WorkflowIOValueTypeEnum.STRING, true),
      inp("language", "语言", [FlowNodeInputTypeEnum.SELECT], WorkflowIOValueTypeEnum.STRING, false, "python"),
    ],
    outputs: [out("result", "result", "运行结果", FlowNodeOutputTypeEnum.SOURCE, WorkflowIOValueTypeEnum.ANY)],
  },

  [FlowNodeTypeEnum.IF_ELSE]: {
    flow_node_type: FlowNodeTypeEnum.IF_ELSE,
    name: "判断器",
    avatar: "if-else",
    color: "green",
    intro: "根据条件分支路由到不同节点",
    inputs: [inp("condition", "条件表达式", [FlowNodeInputTypeEnum.INPUT], WorkflowIOValueTypeEnum.STRING, true, undefined, "引用变量进行条件判断")],
    outputs: [
      out("true", "true", "是", FlowNodeOutputTypeEnum.SOURCE, WorkflowIOValueTypeEnum.BOOLEAN),
      out("false", "false", "否", FlowNodeOutputTypeEnum.SOURCE, WorkflowIOValueTypeEnum.BOOLEAN),
    ],
  },

  [FlowNodeTypeEnum.VARIABLE_UPDATE]: {
    flow_node_type: FlowNodeTypeEnum.VARIABLE_UPDATE,
    name: "变量更新",
    avatar: "variable-update",
    color: "orange",
    intro: "更新全局变量的值",
    inputs: [
      inp("variableName", "变量名", [FlowNodeInputTypeEnum.INPUT], WorkflowIOValueTypeEnum.STRING, true),
      inp("value", "新值", [FlowNodeInputTypeEnum.REFERENCE, FlowNodeInputTypeEnum.INPUT], WorkflowIOValueTypeEnum.ANY, true),
    ],
    outputs: [out("value", "value", "更新后的值", FlowNodeOutputTypeEnum.SOURCE, WorkflowIOValueTypeEnum.ANY)],
  },

  [FlowNodeTypeEnum.PARALLEL_RUN]: {
    flow_node_type: FlowNodeTypeEnum.PARALLEL_RUN,
    name: "并行执行",
    avatar: "parallel",
    color: "blueLight",
    intro: "同时执行多个分支并合并结果",
    inputs: [],
    outputs: [out("results", "results", "合并结果", FlowNodeOutputTypeEnum.SOURCE, WorkflowIOValueTypeEnum.ARRAY_ANY)],
  },

  [FlowNodeTypeEnum.LOOP_RUN]: {
    flow_node_type: FlowNodeTypeEnum.LOOP_RUN,
    name: "循环执行",
    avatar: "loop",
    color: "loopRun",
    intro: "循环执行子流程直到满足退出条件",
    inputs: [
      inp("loopInput", "循环输入", [FlowNodeInputTypeEnum.REFERENCE], WorkflowIOValueTypeEnum.ARRAY_ANY, true),
      inp("breakCondition", "退出条件", [FlowNodeInputTypeEnum.INPUT], WorkflowIOValueTypeEnum.STRING),
    ],
    outputs: [out("loopOutput", "loopOutput", "循环输出", FlowNodeOutputTypeEnum.SOURCE, WorkflowIOValueTypeEnum.ARRAY_ANY)],
  },

  [FlowNodeTypeEnum.READ_FILES]: {
    flow_node_type: FlowNodeTypeEnum.READ_FILES,
    name: "文档解析",
    avatar: "read-files",
    color: "emerald",
    intro: "解析用户上传的文档内容",
    inputs: [inp("files", "文件列表", [FlowNodeInputTypeEnum.REFERENCE], WorkflowIOValueTypeEnum.ARRAY_STRING, true)],
    outputs: [out("text", "text", "解析文本", FlowNodeOutputTypeEnum.SOURCE, WorkflowIOValueTypeEnum.STRING)],
  },

  // ── System Tools ──────────────────────────────────────────────────────

  [FlowNodeTypeEnum.WEB_SCRAPER]: {
    flow_node_type: FlowNodeTypeEnum.WEB_SCRAPER,
    name: "网页内容抓取",
    avatar: "web-scraper",
    color: "skyBlue",
    intro: "抓取指定网页的文本内容",
    inputs: [inp("url", "网页 URL", [FlowNodeInputTypeEnum.INPUT], WorkflowIOValueTypeEnum.STRING, true), inp("selector", "CSS 选择器", [FlowNodeInputTypeEnum.INPUT], WorkflowIOValueTypeEnum.STRING, false, undefined, "可选，指定要提取的元素")],
    outputs: [out("content", "content", "网页内容", FlowNodeOutputTypeEnum.SOURCE, WorkflowIOValueTypeEnum.STRING)],
  },

  [FlowNodeTypeEnum.GET_TIME]: {
    flow_node_type: FlowNodeTypeEnum.GET_TIME,
    name: "获取当前时间",
    avatar: "clock",
    color: "orange",
    intro: "获取服务器当前时间",
    inputs: [inp("format", "时间格式", [FlowNodeInputTypeEnum.SELECT], WorkflowIOValueTypeEnum.STRING, false, "YYYY-MM-DD HH:mm:ss", "支持 dayjs 格式")],
    outputs: [out("time", "time", "当前时间", FlowNodeOutputTypeEnum.SOURCE, WorkflowIOValueTypeEnum.STRING)],
  },

  [FlowNodeTypeEnum.HOT_TOPICS]: {
    flow_node_type: FlowNodeTypeEnum.HOT_TOPICS,
    name: "热榜工具",
    avatar: "trending",
    color: "coral",
    intro: "获取各平台热榜数据",
    inputs: [inp("platform", "平台", [FlowNodeInputTypeEnum.SELECT], WorkflowIOValueTypeEnum.STRING, true, undefined, "选择热榜平台"), inp("limit", "数量", [FlowNodeInputTypeEnum.NUMBER_INPUT], WorkflowIOValueTypeEnum.NUMBER, false, 10)],
    outputs: [out("topics", "topics", "热榜列表", FlowNodeOutputTypeEnum.SOURCE, WorkflowIOValueTypeEnum.ARRAY_OBJECT)],
  },

  [FlowNodeTypeEnum.DATABASE_OP]: {
    flow_node_type: FlowNodeTypeEnum.DATABASE_OP,
    name: "数据库操作",
    avatar: "database",
    color: "teal",
    intro: "执行数据库查询或写入操作",
    inputs: [inp("sql", "SQL 语句", [FlowNodeInputTypeEnum.TEXTAREA], WorkflowIOValueTypeEnum.STRING, true), inp("params", "参数", [FlowNodeInputTypeEnum.JSON_EDITOR], WorkflowIOValueTypeEnum.OBJECT, false)],
    outputs: [out("result", "result", "查询结果", FlowNodeOutputTypeEnum.SOURCE, WorkflowIOValueTypeEnum.ARRAY_OBJECT), out("affected", "affected", "影响行数", FlowNodeOutputTypeEnum.SOURCE, WorkflowIOValueTypeEnum.NUMBER)],
  },

  [FlowNodeTypeEnum.MARKDOWN_CONVERT]: {
    flow_node_type: FlowNodeTypeEnum.MARKDOWN_CONVERT,
    name: "Markdown 转文件",
    avatar: "markdown",
    color: "indigo",
    intro: "将 Markdown 内容转换为文件",
    inputs: [inp("content", "Markdown 内容", [FlowNodeInputTypeEnum.TEXTAREA], WorkflowIOValueTypeEnum.STRING, true), inp("format", "输出格式", [FlowNodeInputTypeEnum.SELECT], WorkflowIOValueTypeEnum.STRING, false, "pdf", "支持 pdf/docx/html")],
    outputs: [out("fileUrl", "fileUrl", "文件链接", FlowNodeOutputTypeEnum.SOURCE, WorkflowIOValueTypeEnum.STRING)],
  },

  [FlowNodeTypeEnum.BASE64_PARSE]: {
    flow_node_type: FlowNodeTypeEnum.BASE64_PARSE,
    name: "Base64 解析",
    avatar: "base64",
    color: "gray",
    intro: "Base64 编码与解码",
    inputs: [inp("input", "输入内容", [FlowNodeInputTypeEnum.TEXTAREA], WorkflowIOValueTypeEnum.STRING, true), inp("mode", "模式", [FlowNodeInputTypeEnum.SELECT], WorkflowIOValueTypeEnum.STRING, false, "decode", "encode/decode")],
    outputs: [out("output", "output", "解析结果", FlowNodeOutputTypeEnum.SOURCE, WorkflowIOValueTypeEnum.STRING)],
  },

  [FlowNodeTypeEnum.DALLE3]: {
    flow_node_type: FlowNodeTypeEnum.DALLE3,
    name: "Dalle3 绘图",
    avatar: "dalle3",
    color: "purple",
    intro: "使用 DALL-E 3 生成图片",
    inputs: [inp("prompt", "提示词", [FlowNodeInputTypeEnum.TEXTAREA], WorkflowIOValueTypeEnum.STRING, true), inp("size", "图片尺寸", [FlowNodeInputTypeEnum.SELECT], WorkflowIOValueTypeEnum.STRING, false, "1024x1024"), inp("quality", "质量", [FlowNodeInputTypeEnum.SELECT], WorkflowIOValueTypeEnum.STRING, false, "standard", "standard/hd")],
    outputs: [out("imageUrl", "imageUrl", "图片链接", FlowNodeOutputTypeEnum.SOURCE, WorkflowIOValueTypeEnum.STRING)],
  },

  [FlowNodeTypeEnum.DOC2X]: {
    flow_node_type: FlowNodeTypeEnum.DOC2X,
    name: "Doc2X 服务",
    avatar: "doc2x",
    color: "violet",
    intro: "文档 OCR 识别与转换",
    inputs: [inp("fileUrl", "文件链接", [FlowNodeInputTypeEnum.INPUT], WorkflowIOValueTypeEnum.STRING, true), inp("outputFormat", "输出格式", [FlowNodeInputTypeEnum.SELECT], WorkflowIOValueTypeEnum.STRING, false, "markdown")],
    outputs: [out("content", "content", "识别内容", FlowNodeOutputTypeEnum.SOURCE, WorkflowIOValueTypeEnum.STRING)],
  },

  [FlowNodeTypeEnum.PERPLEXITY]: {
    flow_node_type: FlowNodeTypeEnum.PERPLEXITY,
    name: "Perplexity 工具集",
    avatar: "perplexity",
    color: "teal",
    intro: "使用 Perplexity AI 进行智能搜索",
    inputs: [inp("query", "搜索内容", [FlowNodeInputTypeEnum.REFERENCE], WorkflowIOValueTypeEnum.STRING, true), inp("model", "模型", [FlowNodeInputTypeEnum.SELECT], WorkflowIOValueTypeEnum.STRING, false, "sonar")],
    outputs: [out("answer", "answer", "搜索回答", FlowNodeOutputTypeEnum.SOURCE, WorkflowIOValueTypeEnum.STRING), out("sources", "sources", "引用来源", FlowNodeOutputTypeEnum.SOURCE, WorkflowIOValueTypeEnum.ARRAY_OBJECT)],
  },

  [FlowNodeTypeEnum.ALIYUN_BAILIAN]: {
    flow_node_type: FlowNodeTypeEnum.ALIYUN_BAILIAN,
    name: "阿里云百炼",
    avatar: "aliyun",
    color: "blue",
    intro: "调用阿里云百炼大模型服务",
    inputs: [inp("prompt", "提示词", [FlowNodeInputTypeEnum.TEXTAREA], WorkflowIOValueTypeEnum.STRING, true), inp("model", "模型", [FlowNodeInputTypeEnum.SELECT], WorkflowIOValueTypeEnum.STRING, false, "qwen-max")],
    outputs: [out("result", "result", "模型输出", FlowNodeOutputTypeEnum.SOURCE, WorkflowIOValueTypeEnum.STRING)],
  },

  [FlowNodeTypeEnum.YOUTUBE]: {
    flow_node_type: FlowNodeTypeEnum.YOUTUBE,
    name: "YouTube 工具集",
    avatar: "youtube",
    color: "coral",
    intro: "获取 YouTube 视频信息或字幕",
    inputs: [inp("videoUrl", "视频链接", [FlowNodeInputTypeEnum.INPUT], WorkflowIOValueTypeEnum.STRING, true), inp("action", "操作", [FlowNodeInputTypeEnum.SELECT], WorkflowIOValueTypeEnum.STRING, false, "transcript", "transcript/info")],
    outputs: [out("content", "content", "视频内容", FlowNodeOutputTypeEnum.SOURCE, WorkflowIOValueTypeEnum.STRING)],
  },

  [FlowNodeTypeEnum.ARXIV]: {
    flow_node_type: FlowNodeTypeEnum.ARXIV,
    name: "ArXiv 工具集",
    avatar: "arxiv",
    color: "red",
    intro: "搜索 ArXiv 学术论文",
    inputs: [inp("query", "搜索关键词", [FlowNodeInputTypeEnum.INPUT], WorkflowIOValueTypeEnum.STRING, true), inp("maxResults", "最大结果数", [FlowNodeInputTypeEnum.NUMBER_INPUT], WorkflowIOValueTypeEnum.NUMBER, false, 5)],
    outputs: [out("papers", "papers", "论文列表", FlowNodeOutputTypeEnum.SOURCE, WorkflowIOValueTypeEnum.ARRAY_OBJECT)],
  },

  [FlowNodeTypeEnum.METAX_SEARCH]: {
    flow_node_type: FlowNodeTypeEnum.METAX_SEARCH,
    name: "秘塔搜索工具集",
    avatar: "metax",
    color: "blue",
    intro: "使用秘塔搜索进行智能检索",
    inputs: [inp("query", "搜索内容", [FlowNodeInputTypeEnum.REFERENCE], WorkflowIOValueTypeEnum.STRING, true), inp("mode", "搜索模式", [FlowNodeInputTypeEnum.SELECT], WorkflowIOValueTypeEnum.STRING, false, "concise", "concise/detailed/research")],
    outputs: [out("answer", "answer", "搜索回答", FlowNodeOutputTypeEnum.SOURCE, WorkflowIOValueTypeEnum.STRING), out("sources", "sources", "引用来源", FlowNodeOutputTypeEnum.SOURCE, WorkflowIOValueTypeEnum.ARRAY_OBJECT)],
  },

  [FlowNodeTypeEnum.WECOM_AUTH]: {
    flow_node_type: FlowNodeTypeEnum.WECOM_AUTH,
    name: "企业微信授权",
    avatar: "wecom",
    color: "green",
    intro: "获取企业微信用户授权信息",
    inputs: [inp("corpId", "企业 ID", [FlowNodeInputTypeEnum.INPUT], WorkflowIOValueTypeEnum.STRING, true), inp("agentId", "应用 ID", [FlowNodeInputTypeEnum.INPUT], WorkflowIOValueTypeEnum.STRING, true)],
    outputs: [out("userId", "userId", "用户 ID", FlowNodeOutputTypeEnum.SOURCE, WorkflowIOValueTypeEnum.STRING), out("userInfo", "userInfo", "用户信息", FlowNodeOutputTypeEnum.SOURCE, WorkflowIOValueTypeEnum.OBJECT)],
  },

  [FlowNodeTypeEnum.WECOM_SMART_TABLE]: {
    flow_node_type: FlowNodeTypeEnum.WECOM_SMART_TABLE,
    name: "企业微信智能表",
    avatar: "wecom-table",
    color: "green",
    intro: "读写企业微信智能表数据",
    inputs: [inp("tableId", "表格 ID", [FlowNodeInputTypeEnum.INPUT], WorkflowIOValueTypeEnum.STRING, true), inp("operation", "操作", [FlowNodeInputTypeEnum.SELECT], WorkflowIOValueTypeEnum.STRING, true, undefined, "read/write/update"), inp("data", "数据", [FlowNodeInputTypeEnum.JSON_EDITOR], WorkflowIOValueTypeEnum.OBJECT, false)],
    outputs: [out("result", "result", "操作结果", FlowNodeOutputTypeEnum.SOURCE, WorkflowIOValueTypeEnum.OBJECT)],
  },

  [FlowNodeTypeEnum.DINGTALK_WEBHOOK]: {
    flow_node_type: FlowNodeTypeEnum.DINGTALK_WEBHOOK,
    name: "钉钉 webhook",
    avatar: "dingtalk",
    color: "blue",
    intro: "发送消息到钉钉机器人",
    inputs: [inp("webhookUrl", "Webhook URL", [FlowNodeInputTypeEnum.INPUT], WorkflowIOValueTypeEnum.STRING, true), inp("content", "消息内容", [FlowNodeInputTypeEnum.TEXTAREA], WorkflowIOValueTypeEnum.STRING, true), inp("msgType", "消息类型", [FlowNodeInputTypeEnum.SELECT], WorkflowIOValueTypeEnum.STRING, false, "text", "text/markdown")],
    outputs: [out("success", "success", "发送成功", FlowNodeOutputTypeEnum.SOURCE, WorkflowIOValueTypeEnum.BOOLEAN)],
  },

  [FlowNodeTypeEnum.WECOM_WEBHOOK]: {
    flow_node_type: FlowNodeTypeEnum.WECOM_WEBHOOK,
    name: "企业微信 webhook",
    avatar: "wecom-webhook",
    color: "green",
    intro: "发送消息到企业微信机器人",
    inputs: [inp("webhookUrl", "Webhook URL", [FlowNodeInputTypeEnum.INPUT], WorkflowIOValueTypeEnum.STRING, true), inp("content", "消息内容", [FlowNodeInputTypeEnum.TEXTAREA], WorkflowIOValueTypeEnum.STRING, true), inp("msgType", "消息类型", [FlowNodeInputTypeEnum.SELECT], WorkflowIOValueTypeEnum.STRING, false, "text")],
    outputs: [out("success", "success", "发送成功", FlowNodeOutputTypeEnum.SOURCE, WorkflowIOValueTypeEnum.BOOLEAN)],
  },
};

// ── Category Organization ──────────────────────────────────────────────────

export const NODE_CATEGORIES = [
  {
    type: "basic",
    label: "基础功能",
    nodeTypes: [
      FlowNodeTypeEnum.WORKFLOW_START,
      FlowNodeTypeEnum.AI_CHAT,
      FlowNodeTypeEnum.ANSWER,
      FlowNodeTypeEnum.TEXT_EDITOR,
      FlowNodeTypeEnum.IF_ELSE,
      FlowNodeTypeEnum.VARIABLE_UPDATE,
    ],
  },
  {
    type: "systemTools",
    label: "系统工具",
    nodeTypes: [
      FlowNodeTypeEnum.METAX_SEARCH,
      FlowNodeTypeEnum.PERPLEXITY,
      FlowNodeTypeEnum.WEB_SCRAPER,
      FlowNodeTypeEnum.GET_TIME,
      FlowNodeTypeEnum.HOT_TOPICS,
      FlowNodeTypeEnum.DATABASE_OP,
      FlowNodeTypeEnum.MARKDOWN_CONVERT,
      FlowNodeTypeEnum.BASE64_PARSE,
      FlowNodeTypeEnum.DALLE3,
      FlowNodeTypeEnum.DOC2X,
      FlowNodeTypeEnum.ALIYUN_BAILIAN,
      FlowNodeTypeEnum.YOUTUBE,
      FlowNodeTypeEnum.ARXIV,
      FlowNodeTypeEnum.WECOM_AUTH,
      FlowNodeTypeEnum.WECOM_SMART_TABLE,
      FlowNodeTypeEnum.DINGTALK_WEBHOOK,
      FlowNodeTypeEnum.WECOM_WEBHOOK,
    ],
  },
  {
    type: "myTools",
    label: "我的工具",
    nodeTypes: [
      FlowNodeTypeEnum.HTTP_REQUEST,
      FlowNodeTypeEnum.CODE,
      FlowNodeTypeEnum.READ_FILES,
    ],
  },
  {
    type: "agent",
    label: "Agent",
    nodeTypes: [
      FlowNodeTypeEnum.TOOL_CALL,
      FlowNodeTypeEnum.DATASET_SEARCH,
      FlowNodeTypeEnum.CLASSIFY_QUESTION,
      FlowNodeTypeEnum.CONTENT_EXTRACT,
      FlowNodeTypeEnum.USER_SELECT,
      FlowNodeTypeEnum.FORM_INPUT,
      FlowNodeTypeEnum.PARALLEL_RUN,
      FlowNodeTypeEnum.LOOP_RUN,
      FlowNodeTypeEnum.SYSTEM_CONFIG,
    ],
  },
];

// ── Factory ────────────────────────────────────────────────────────────────

let nodeCounter = 0;

export function createNode(flowNodeType: FlowNodeTypeEnum, position: { x: number; y: number }) {
  const defaults = NODE_DEFAULTS[flowNodeType];
  if (!defaults) throw new Error(`Unknown node type: ${flowNodeType}`);
  nodeCounter += 1;
  return {
    id: `${flowNodeType}-${nodeCounter}`,
    flow_node_type: flowNodeType,
    name: defaults.name,
    position,
    avatar: defaults.avatar,
    intro: defaults.intro,
    inputs: defaults.inputs.map((i) => ({ ...i })),
    outputs: defaults.outputs.map((o) => ({ ...o })),
    show_status: flowNodeType === FlowNodeTypeEnum.AI_CHAT,
    children_node_ids: [],
    version: "1.0",
  };
}
