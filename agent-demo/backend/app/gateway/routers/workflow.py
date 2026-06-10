"""Workflow node templates API."""

from fastapi import APIRouter
from agent_demo.config.agents_config import FlowNodeTypeEnum

router = APIRouter(prefix="/api/workflow", tags=["workflow"])


def _nt(t, name, intro, avatar, color, inputs=None, outputs=None):
    return {"id": t.value, "flow_node_type": t.value, "name": name, "intro": intro, "avatar": avatar, "color": color, "inputs": inputs or [], "outputs": outputs or []}

def _i(key, label, rtl, vt="any", req=False, val=None, desc=""):
    return {"key": key, "label": label, "render_type_list": rtl, "value_type": vt, "required": req, "value": val, "description": desc}

def _o(id, key, label, ot="source", vt="any"):
    return {"id": id, "key": key, "label": label, "type": ot, "value_type": vt}


def _build_templates():
    return [
        {"type": "basic", "label": "基础功能", "list": [
            _nt(FlowNodeTypeEnum.WORKFLOW_START, "开始", "工作流的起始节点", "workflow-start", "blue", outputs=[_o("userChatInput", "userChatInput", "用户问题")]),
            _nt(FlowNodeTypeEnum.AI_CHAT, "AI 对话", "调用大语言模型进行对话", "ai-chat", "blue", inputs=[_i("model", "AI 模型", ["selectLLMModel"], "string", True), _i("systemPrompt", "系统提示词", ["textarea"], "string"), _i("history", "历史消息", ["reference"], "chatHistory"), _i("userChatInput", "用户输入", ["reference"], "string", True)], outputs=[_o("answerText", "answerText", "AI 回复")]),
            _nt(FlowNodeTypeEnum.ANSWER, "指定回复", "直接返回预设的文本内容", "answer", "green", inputs=[_i("text", "回复内容", ["textarea"], "string", True)], outputs=[_o("text", "text", "回复文本")]),
            _nt(FlowNodeTypeEnum.TEXT_EDITOR, "文本拼接", "将多个变量和文本拼接为一段内容", "text-editor", "orange", inputs=[_i("text", "模板文本", ["textarea"], "string", True)], outputs=[_o("text", "text", "拼接结果")]),
            _nt(FlowNodeTypeEnum.IF_ELSE, "判断器", "根据条件分支路由到不同节点", "if-else", "green", inputs=[_i("condition", "条件表达式", ["input"], "string", True)], outputs=[_o("true", "true", "是", vt="boolean"), _o("false", "false", "否", vt="boolean")]),
            _nt(FlowNodeTypeEnum.VARIABLE_UPDATE, "变量更新", "更新全局变量的值", "variable-update", "orange", inputs=[_i("variableName", "变量名", ["input"], "string", True), _i("value", "新值", ["reference", "input"], "any", True)], outputs=[_o("value", "value", "更新后的值")]),
        ]},
        {"type": "systemTools", "label": "系统工具", "list": [
            _nt(FlowNodeTypeEnum.METAX_SEARCH, "秘塔搜索工具集", "使用秘塔搜索进行智能检索", "metax", "blue", inputs=[_i("query", "搜索内容", ["reference"], "string", True), _i("mode", "搜索模式", ["select"], "string", False, "concise")], outputs=[_o("answer", "answer", "搜索回答"), _o("sources", "sources", "引用来源", vt="arrayObject")]),
            _nt(FlowNodeTypeEnum.PERPLEXITY, "Perplexity 工具集", "使用 Perplexity AI 进行智能搜索", "perplexity", "teal", inputs=[_i("query", "搜索内容", ["reference"], "string", True)], outputs=[_o("answer", "answer", "搜索回答")]),
            _nt(FlowNodeTypeEnum.WEB_SCRAPER, "网页内容抓取", "抓取指定网页的文本内容", "web-scraper", "skyBlue", inputs=[_i("url", "网页 URL", ["input"], "string", True)], outputs=[_o("content", "content", "网页内容")]),
            _nt(FlowNodeTypeEnum.GET_TIME, "获取当前时间", "获取服务器当前时间", "clock", "orange", outputs=[_o("time", "time", "当前时间")]),
            _nt(FlowNodeTypeEnum.HOT_TOPICS, "热榜工具", "获取各平台热榜数据", "trending", "coral", inputs=[_i("platform", "平台", ["select"], "string", True)], outputs=[_o("topics", "topics", "热榜列表", vt="arrayObject")]),
            _nt(FlowNodeTypeEnum.DATABASE_OP, "数据库操作", "执行数据库查询或写入操作", "database", "teal", inputs=[_i("sql", "SQL 语句", ["textarea"], "string", True)], outputs=[_o("result", "result", "查询结果", vt="arrayObject")]),
            _nt(FlowNodeTypeEnum.MARKDOWN_CONVERT, "Markdown 转文件", "将 Markdown 内容转换为文件", "markdown", "indigo", inputs=[_i("content", "Markdown 内容", ["textarea"], "string", True)], outputs=[_o("fileUrl", "fileUrl", "文件链接")]),
            _nt(FlowNodeTypeEnum.BASE64_PARSE, "Base64 解析", "Base64 编码与解码", "base64", "gray", inputs=[_i("input", "输入内容", ["textarea"], "string", True)], outputs=[_o("output", "output", "解析结果")]),
            _nt(FlowNodeTypeEnum.DALLE3, "Dalle3 绘图", "使用 DALL-E 3 生成图片", "dalle3", "purple", inputs=[_i("prompt", "提示词", ["textarea"], "string", True)], outputs=[_o("imageUrl", "imageUrl", "图片链接")]),
            _nt(FlowNodeTypeEnum.DOC2X, "Doc2X 服务", "文档 OCR 识别与转换", "doc2x", "violet", inputs=[_i("fileUrl", "文件链接", ["input"], "string", True)], outputs=[_o("content", "content", "识别内容")]),
            _nt(FlowNodeTypeEnum.ALIYUN_BAILIAN, "阿里云百炼", "调用阿里云百炼大模型服务", "aliyun", "blue", inputs=[_i("prompt", "提示词", ["textarea"], "string", True)], outputs=[_o("result", "result", "模型输出")]),
            _nt(FlowNodeTypeEnum.YOUTUBE, "YouTube 工具集", "获取 YouTube 视频信息或字幕", "youtube", "coral", inputs=[_i("videoUrl", "视频链接", ["input"], "string", True)], outputs=[_o("content", "content", "视频内容")]),
            _nt(FlowNodeTypeEnum.ARXIV, "ArXiv 工具集", "搜索 ArXiv 学术论文", "arxiv", "red", inputs=[_i("query", "搜索关键词", ["input"], "string", True)], outputs=[_o("papers", "papers", "论文列表", vt="arrayObject")]),
            _nt(FlowNodeTypeEnum.WECOM_AUTH, "企业微信授权", "获取企业微信用户授权信息", "wecom", "green", inputs=[_i("corpId", "企业 ID", ["input"], "string", True)], outputs=[_o("userId", "userId", "用户 ID")]),
            _nt(FlowNodeTypeEnum.WECOM_SMART_TABLE, "企业微信智能表", "读写企业微信智能表数据", "wecom-table", "green", inputs=[_i("tableId", "表格 ID", ["input"], "string", True)], outputs=[_o("result", "result", "操作结果", vt="object")]),
            _nt(FlowNodeTypeEnum.DINGTALK_WEBHOOK, "钉钉 webhook", "发送消息到钉钉机器人", "dingtalk", "blue", inputs=[_i("webhookUrl", "Webhook URL", ["input"], "string", True), _i("content", "消息内容", ["textarea"], "string", True)], outputs=[_o("success", "success", "发送成功", vt="boolean")]),
            _nt(FlowNodeTypeEnum.WECOM_WEBHOOK, "企业微信 webhook", "发送消息到企业微信机器人", "wecom-webhook", "green", inputs=[_i("webhookUrl", "Webhook URL", ["input"], "string", True), _i("content", "消息内容", ["textarea"], "string", True)], outputs=[_o("success", "success", "发送成功", vt="boolean")]),
        ]},
        {"type": "myTools", "label": "我的工具", "list": [
            _nt(FlowNodeTypeEnum.HTTP_REQUEST, "HTTP 请求", "发送 HTTP 请求调用外部 API", "http", "skyBlue", inputs=[_i("url", "请求 URL", ["input"], "string", True), _i("method", "请求方法", ["select"], "string", False, "GET"), _i("headers", "请求头", ["jsonEditor"], "object"), _i("body", "请求体", ["jsonEditor", "textarea"], "any")], outputs=[_o("statusCode", "statusCode", "状态码", vt="number"), _o("body", "body", "响应体"), _o("headers", "respHeaders", "响应头", vt="object")]),
            _nt(FlowNodeTypeEnum.CODE, "代码运行", "执行自定义代码", "code", "gray", inputs=[_i("code", "代码", ["textarea"], "string", True), _i("language", "语言", ["select"], "string", False, "python")], outputs=[_o("result", "result", "运行结果")]),
            _nt(FlowNodeTypeEnum.READ_FILES, "文档解析", "解析用户上传的文档内容", "read-files", "emerald", inputs=[_i("files", "文件列表", ["reference"], "arrayString", True)], outputs=[_o("text", "text", "解析文本")]),
        ]},
        {"type": "agent", "label": "Agent", "list": [
            _nt(FlowNodeTypeEnum.TOOL_CALL, "工具调用", "让 AI 自主选择并调用工具", "tool-call", "coral", inputs=[_i("model", "AI 模型", ["selectLLMModel"], "string", True), _i("systemPrompt", "系统提示词", ["textarea"], "string"), _i("userChatInput", "用户输入", ["reference"], "string", True)], outputs=[_o("answerText", "answerText", "AI 回复")]),
            _nt(FlowNodeTypeEnum.DATASET_SEARCH, "知识库搜索", "从知识库中检索内容", "dataset-search", "teal", inputs=[_i("datasetIds", "知识库", ["selectDataset"], "arrayString", True), _i("query", "搜索词", ["reference"], "string", True), _i("limit", "返回数量", ["numberInput"], "number", False, 5)], outputs=[_o("results", "results", "搜索结果", vt="arrayObject"), _o("text", "text", "引用文本")]),
            _nt(FlowNodeTypeEnum.CLASSIFY_QUESTION, "问题分类", "根据预设类别对用户问题进行分类", "classify", "purple", inputs=[_i("model", "AI 模型", ["selectLLMModel"], "string", True), _i("userChatInput", "用户输入", ["reference"], "string", True), _i("classes", "分类列表", ["textarea"], "string", True)], outputs=[_o("result", "result", "分类结果")]),
            _nt(FlowNodeTypeEnum.CONTENT_EXTRACT, "文本内容提取", "从文本中提取结构化信息", "content-extract", "indigo", inputs=[_i("model", "AI 模型", ["selectLLMModel"], "string", True), _i("text", "待提取文本", ["reference"], "string", True), _i("extractKeys", "提取字段", ["textarea"], "string", True)], outputs=[_o("fields", "fields", "提取结果", vt="object")]),
            _nt(FlowNodeTypeEnum.USER_SELECT, "用户选择", "提供选项让用户选择", "user-select", "green", inputs=[_i("description", "描述", ["textarea"], "string"), _i("options", "选项列表", ["textarea"], "string", True)], outputs=[_o("result", "result", "用户选择")]),
            _nt(FlowNodeTypeEnum.FORM_INPUT, "表单输入", "收集用户填写的表单数据", "form-input", "violet", inputs=[_i("fields", "表单字段", ["textarea"], "string", True)], outputs=[_o("formData", "formData", "表单数据", vt="object")]),
            _nt(FlowNodeTypeEnum.PARALLEL_RUN, "并行执行", "同时执行多个分支并合并结果", "parallel", "blueLight", inputs=[], outputs=[_o("results", "results", "合并结果", vt="arrayAny")]),
            _nt(FlowNodeTypeEnum.LOOP_RUN, "循环执行", "循环执行子流程直到满足退出条件", "loop", "loopRun", inputs=[_i("loopInput", "循环输入", ["reference"], "arrayAny", True), _i("breakCondition", "退出条件", ["input"], "string")], outputs=[_o("loopOutput", "loopOutput", "循环输出", vt="arrayAny")]),
            _nt(FlowNodeTypeEnum.SYSTEM_CONFIG, "系统配置", "配置应用的系统参数", "system-config", "pink"),
        ]},
    ]


@router.get("/node-templates", summary="Get Node Templates")
async def get_node_templates() -> list[dict]:
    return _build_templates()
