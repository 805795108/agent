"use client";

import {
  ReactFlow,
  Background,
  Controls,
  MiniMap,
  type Connection,
  type Edge,
  type Node,
  type NodeProps,
  Handle,
  Position,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import {
  ArrowLeftIcon,
  BotIcon,
  ClockIcon,
  CodeIcon,
  DatabaseIcon,
  FileTextIcon,
  GitBranchIcon,
  GlobeIcon,
  HandIcon,
  ImageIcon,
  LayersIcon,
  MessageSquareIcon,
  MicIcon,
  PlayIcon,
  PlusIcon,
  RepeatIcon,
  SaveIcon,
  SearchIcon,
  SettingsIcon,
  ShuffleIcon,
  SparklesIcon,
  TimerIcon,
  TrendingUpIcon,
  TypeIcon,
  UploadIcon,
  VariableIcon,
  VideoIcon,
  XIcon,
  ZapIcon,
} from "lucide-react";
import { useRouter, useSearchParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Textarea } from "@/components/ui/textarea";
import { getAgent } from "@/core/agents/api";
import type { ChatConfigVariable, FlowNode } from "@/core/agents/types";
import { FlowNodeTypeEnum } from "@/core/agents/types";
import { useI18n } from "@/core/i18n/hooks";
import { cn } from "@/lib/utils";

import { FlowEditorProvider, useFlowEditor } from "./store/flow-store";
import { NODE_CATEGORIES, NODE_DEFAULTS } from "./templates/node-defaults";

// ─ Icon map ───────────────────────────────────────────────────────────────

const NODE_ICONS: Record<string, React.ComponentType<{ className?: string }>> = {
  workflowStart: PlayIcon, systemConfig: SettingsIcon, aiChat: BotIcon,
  datasetSearch: SearchIcon, classifyQuestion: ShuffleIcon, contentExtract: FileTextIcon,
  toolCall: SparklesIcon, userSelect: HandIcon, formInput: LayersIcon,
  textEditor: TypeIcon, answer: MessageSquareIcon, httpRequest: GlobeIcon,
  code: CodeIcon, ifElse: GitBranchIcon, variableUpdate: VariableIcon,
  parallelRun: LayersIcon, loopRun: RepeatIcon, readFiles: FileTextIcon,
  // System tools
  webScraper: GlobeIcon, getTime: ClockIcon, hotTopics: TrendingUpIcon,
  databaseOp: DatabaseIcon, markdownConvert: FileTextIcon, base64Parse: CodeIcon,
  dalle3: ImageIcon, doc2x: FileTextIcon, perplexity: SearchIcon,
  aliyunBailian: SparklesIcon, youtube: VideoIcon, arxiv: SearchIcon,
  metaxSearch: SearchIcon, wecomAuth: ZapIcon, wecomSmartTable: DatabaseIcon,
  dingtalkWebhook: MessageSquareIcon, wecomWebhook: MessageSquareIcon,
};

const NODE_COLOR_MAP: Record<string, string> = {
  blue: "border-blue-300 bg-blue-50", pink: "border-pink-300 bg-pink-50",
  green: "border-green-300 bg-green-50", orange: "border-orange-300 bg-orange-50",
  teal: "border-teal-300 bg-teal-50", purple: "border-purple-300 bg-purple-50",
  indigo: "border-indigo-300 bg-indigo-50", coral: "border-rose-300 bg-rose-50",
  skyBlue: "border-sky-300 bg-sky-50", gray: "border-gray-300 bg-gray-50",
  violet: "border-violet-300 bg-violet-50", emerald: "border-emerald-300 bg-emerald-50",
  blueLight: "border-blue-200 bg-blue-50/50", loopRun: "border-amber-300 bg-amber-50",
  red: "border-red-300 bg-red-50",
};

// ── Custom Node ────────────────────────────────────────────────────────────

function WorkflowNode({ data, selected }: NodeProps) {
  const d = data as { flowNodeType: string; name: string; inputs: Array<{ key: string; label: string }>; outputs: Array<{ id: string; label: string }>; color: string; globalVars?: Array<{ key: string; label: string; type: string }> };
  const Icon = NODE_ICONS[d.flowNodeType] ?? BotIcon;
  const colorCls = NODE_COLOR_MAP[d.color] ?? NODE_COLOR_MAP.blue;

  return (
    <div className={cn("min-w-[200px] rounded-xl border-2 bg-white shadow-sm transition-all", selected ? "border-primary ring-2 ring-primary/20" : "border-gray-200")}>
      <div className={cn("flex items-center gap-2 rounded-t-[10px] px-3 py-2", colorCls)}>
        <Icon className="h-4 w-4" />
        <span className="text-xs font-semibold">{d.name}</span>
      </div>
      {d.outputs.length > 0 && (
        <div className="border-t px-3 py-1.5 space-y-1">
          <div className="text-[9px] font-semibold text-blue-600 uppercase tracking-wide mb-0.5">输出</div>
          {d.outputs.map((out) => (
            <div key={out.id} className="relative flex items-center justify-end text-[11px] text-gray-600 py-0.5">
              <span className="mr-3 truncate">{out.label}</span>
              <Handle type="source" position={Position.Right} id={out.id} className="!-right-[7px] !h-2.5 !w-2.5 !border-2 !border-gray-300 !bg-white" />
            </div>
          ))}
        </div>
      )}
      {d.globalVars && d.globalVars.length > 0 && (
        <div className="border-t px-3 py-1.5 space-y-1">
          <div className="text-[9px] font-semibold text-blue-600 uppercase tracking-wide mb-0.5">全局变量</div>
          {d.globalVars.map((gv) => (
            <div key={gv.key} className="flex items-center text-[11px] text-gray-600 py-0.5">
              <span className="text-red-400 mr-0.5">*</span>
              <span className="truncate">{gv.label}</span>
              <span className="ml-auto text-[9px] text-muted-foreground bg-gray-100 rounded px-1">{gv.type}</span>
            </div>
          ))}
        </div>
      )}
      {d.inputs.length > 0 && (
        <div className="border-t px-3 py-1.5 space-y-1">
          {d.inputs.map((inp) => (
            <div key={inp.key} className="relative flex items-center text-[11px] text-gray-600 py-0.5">
              <Handle type="target" position={Position.Left} id={inp.key} className="!-left-[7px] !h-2.5 !w-2.5 !border-2 !border-gray-300 !bg-white" />
              <span className="ml-3 truncate">{inp.label}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

const nodeTypes = { workflowNode: WorkflowNode };

// ── Node Panel ────────────────────────────────────────────────────────────

function NodePanel({ onAddNode }: { onAddNode: (type: FlowNodeTypeEnum) => void }) {
  const [activeCat, setActiveCat] = useState("basic");
  const [search, setSearch] = useState("");

  const filteredNodes = NODE_CATEGORIES.find((c) => c.type === activeCat)?.nodeTypes ?? [];
  const displayedNodes = search
    ? NODE_CATEGORIES.flatMap((c) => c.nodeTypes).filter((nt) => {
        const def = NODE_DEFAULTS[nt];
        return def && (def.name.toLowerCase().includes(search.toLowerCase()) || def.intro.toLowerCase().includes(search.toLowerCase()));
      })
    : filteredNodes;

  return (
    <div className="flex h-full w-64 flex-col border-r bg-white">
      {/* Category tabs */}
      <div className="flex items-center gap-0.5 border-b px-2 py-1.5">
        {NODE_CATEGORIES.map((cat) => (
          <button key={cat.type} onClick={() => { setActiveCat(cat.type); setSearch(""); }}
            className={cn("flex items-center gap-1 rounded-md px-2 py-1 text-[11px] transition-colors whitespace-nowrap", activeCat === cat.type ? "bg-primary/10 text-primary font-medium" : "text-muted-foreground hover:bg-muted")}>
            {cat.type === "basic" && <LayersIcon className="h-3 w-3" />}
            {cat.type === "systemTools" && <SettingsIcon className="h-3 w-3" />}
            {cat.type === "myTools" && <CodeIcon className="h-3 w-3" />}
            {cat.type === "agent" && <BotIcon className="h-3 w-3" />}
            {cat.label}
          </button>
        ))}
      </div>
      {/* Search */}
      <div className="border-b px-2 py-1.5">
        <div className="relative">
          <SearchIcon className="absolute left-2 top-1/2 -translate-y-1/2 h-3 w-3 text-muted-foreground" />
          <Input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="搜索工具" className="h-7 pl-7 text-xs" />
        </div>
      </div>
      {/* Node list */}
      <div className="flex-1 overflow-y-auto p-2">
        {activeCat === "systemTools" && !search && (
          <div className="mb-2">
            <div className="grid grid-cols-2 gap-1.5">
              {displayedNodes.map((nt) => {
                const def = NODE_DEFAULTS[nt];
                if (!def) return null;
                const Icon = NODE_ICONS[nt] ?? BotIcon;
                return (
                  <button key={nt} onClick={() => onAddNode(nt)}
                    className="flex flex-col items-center gap-1 rounded-lg border border-gray-100 bg-gray-50/50 px-2 py-2.5 text-center transition-colors hover:border-primary/30 hover:bg-primary/5">
                    <Icon className="h-5 w-5 text-muted-foreground" />
                    <span className="text-[10px] font-medium leading-tight truncate w-full">{def.name}</span>
                  </button>
                );
              })}
            </div>
          </div>
        )}
        {(activeCat !== "systemTools" || search) && (
          <div className="space-y-1">
            {displayedNodes.map((nt) => {
              const def = NODE_DEFAULTS[nt];
              if (!def) return null;
              const Icon = NODE_ICONS[nt] ?? BotIcon;
              return (
                <button key={nt} onClick={() => onAddNode(nt)}
                  className="flex w-full items-center gap-2 rounded-lg border border-gray-100 bg-gray-50/50 px-2.5 py-2 text-left transition-colors hover:border-primary/30 hover:bg-primary/5">
                  <Icon className="h-3.5 w-3.5 text-muted-foreground shrink-0" />
                  <div className="min-w-0">
                    <p className="font-medium text-[11px] truncate">{def.name}</p>
                    <p className="text-muted-foreground text-[9px] leading-tight truncate">{def.intro}</p>
                  </div>
                </button>
              );
            })}
          </div>
        )}
        {displayedNodes.length === 0 && (
          <div className="flex flex-col items-center justify-center py-8 text-muted-foreground">
            <SearchIcon className="h-6 w-6 mb-2 opacity-40" />
            <p className="text-xs">未找到匹配的工具</p>
          </div>
        )}
      </div>
    </div>
  );
}

// ── Config Panel ───────────────────────────────────────────────────────────

function ConfigPanel() {
  const { state, dispatch } = useFlowEditor();
  const { selectedNodeId, nodes } = state;
  const selectedNode = nodes.find((n) => n.id === selectedNodeId);

  if (!selectedNode) {
    return (
      <div className="flex h-full w-72 flex-col border-l bg-white">
        <div className="border-b px-3 py-2.5"><h3 className="text-xs font-semibold">节点配置</h3></div>
        <div className="flex flex-1 items-center justify-center p-4">
          <p className="text-muted-foreground text-xs">选择节点查看配置</p>
        </div>
      </div>
    );
  }

  const handleUpdateName = (name: string) => dispatch({ type: "UPDATE_NODE", nodeId: selectedNode.id, updates: { name } });
  const handleUpdateInput = (inputKey: string, value: unknown) => {
    const inputs = selectedNode.inputs.map((i) => (i.key === inputKey ? { ...i, value } : i));
    dispatch({ type: "UPDATE_NODE", nodeId: selectedNode.id, updates: { inputs } });
  };

  return (
    <div className="flex h-full w-72 flex-col border-l bg-white">
      <div className="flex items-center justify-between border-b px-3 py-2.5">
        <h3 className="text-xs font-semibold">节点配置</h3>
        <button onClick={() => dispatch({ type: "SELECT_NODE", nodeId: null })} className="text-muted-foreground hover:text-foreground">
          <XIcon className="h-3.5 w-3.5" />
        </button>
      </div>
      <div className="flex-1 overflow-y-auto p-3 space-y-4">
        {/* Node name */}
        <div>
          <label className="text-[10px] font-medium text-muted-foreground uppercase tracking-wide">名称</label>
          <Input value={selectedNode.name} onChange={(e) => handleUpdateName(e.target.value)} className="mt-1 h-7 text-xs" />
        </div>
        {/* Inputs */}
        {selectedNode.inputs.length > 0 && (
          <div>
            <label className="text-[10px] font-medium text-muted-foreground uppercase tracking-wide">输入</label>
            <div className="mt-1.5 space-y-2">
              {selectedNode.inputs.map((inp) => {
                const isTextarea = inp.render_type_list.includes("textarea" as never);
                const isNumber = inp.render_type_list.includes("numberInput" as never);
                const isSelect = inp.render_type_list.includes("select" as never);
                const isJson = inp.render_type_list.includes("jsonEditor" as never);
                const isLLM = inp.render_type_list.includes("selectLLMModel" as never);
                const isDataset = inp.render_type_list.includes("selectDataset" as never);
                const isReference = inp.render_type_list.includes("reference" as never);

                return (
                  <div key={inp.key}>
                    <label className="text-[11px] font-medium flex items-center gap-1">
                      {inp.required && <span className="text-red-500">*</span>}
                      {inp.label}
                    </label>
                    {isTextarea || isJson ? (
                      <Textarea value={String(inp.value ?? "")} onChange={(e) => handleUpdateInput(inp.key, e.target.value)}
                        className="mt-0.5 min-h-[60px] text-xs" placeholder={inp.placeholder} />
                    ) : isNumber ? (
                      <Input type="number" value={String(inp.value ?? "")} onChange={(e) => handleUpdateInput(inp.key, Number(e.target.value))}
                        className="mt-0.5 h-7 text-xs" />
                    ) : isSelect || isLLM || isDataset ? (
                      <select value={String(inp.value ?? "")} onChange={(e) => handleUpdateInput(inp.key, e.target.value)}
                        className="mt-0.5 flex h-7 w-full rounded-md border border-input bg-background px-2 text-xs">
                        <option value="">请选择</option>
                        {inp.list?.map((opt) => <option key={opt.value} value={opt.value}>{opt.label}</option>)}
                        {isLLM && <><option value="gpt-4o">GPT-4o</option><option value="gpt-4o-mini">GPT-4o-mini</option></>}
                      </select>
                    ) : isReference ? (
                      <div className="mt-0.5 flex items-center gap-1 rounded-md border border-dashed border-gray-300 bg-gray-50 px-2 py-1 text-xs text-muted-foreground">
                        <span className="truncate">{Array.isArray(inp.value) ? `${inp.value[0]}.${inp.value[1]}` : (inp.value ? String(inp.value) : "拖拽连接")}</span>
                      </div>
                    ) : (
                      <Input value={String(inp.value ?? "")} onChange={(e) => handleUpdateInput(inp.key, e.target.value)}
                        className="mt-0.5 h-7 text-xs" placeholder={inp.placeholder} />
                    )}
                    {inp.description && <p className="text-[9px] text-muted-foreground mt-0.5">{inp.description}</p>}
                  </div>
                );
              })}
            </div>
          </div>
        )}
        {/* Outputs (read-only) */}
        {selectedNode.outputs.length > 0 && (
          <div>
            <label className="text-[10px] font-medium text-muted-foreground uppercase tracking-wide">输出</label>
            <div className="mt-1.5 space-y-1">
              {selectedNode.outputs.map((out) => (
                <div key={out.id} className="flex items-center gap-1.5 rounded-md bg-gray-50 px-2 py-1 text-[11px]">
                  <span className="font-medium">{out.label}</span>
                  <span className="text-muted-foreground text-[9px]">{out.value_type}</span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

// ── Top Bar ────────────────────────────────────────────────────────────────

function TopBar() {
  const { state, dispatch, save } = useFlowEditor();
  const router = useRouter();
  const { t } = useI18n();

  const handleSave = async () => {
    try {
      await save();
      toast.success("工作流已保存");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "保存失败");
    }
  };

  return (
    <header className="flex h-11 shrink-0 items-center justify-between border-b bg-white px-4">
      <div className="flex items-center gap-3">
        <Button variant="ghost" size="icon-sm" onClick={() => router.push("/workspace/agents")}>
          <ArrowLeftIcon className="h-4 w-4" />
        </Button>
        <div className="flex items-center gap-2">
          <GitBranchIcon className="h-4 w-4 text-primary" />
          <span className="text-sm font-semibold">{state.agentName || "未命名"}</span>
          {state.isDirty && <span className="text-[10px] text-amber-500">● 未保存</span>}
        </div>
      </div>
      <div className="flex items-center gap-2">
        <Tabs value={state.activeTab} onValueChange={(v) => dispatch({ type: "SET_ACTIVE_TAB", tab: v as never })}>
          <TabsList className="h-7">
            <TabsTrigger value="config" className="text-xs h-6">应用配置</TabsTrigger>
            <TabsTrigger value="publish" className="text-xs h-6">发布渠道</TabsTrigger>
            <TabsTrigger value="logs" className="text-xs h-6">对话日志</TabsTrigger>
          </TabsList>
        </Tabs>
        <Button variant="outline" size="sm" className="h-7 text-xs" disabled={state.isSaving} onClick={handleSave}>
          <SaveIcon className="mr-1 h-3 w-3" />
          {state.isSaving ? "保存中..." : "保存"}
        </Button>
      </div>
    </header>
  );
}

// ── System Config Panel (shown in config tab) ──────────────────────────────

function SystemConfigTab() {
  const { state, dispatch } = useFlowEditor();
  const { chatConfig } = state;

  const toggleConfig = (key: string) => {
    const current = chatConfig as Record<string, any>;
    const val = current[key];
    if (typeof val === "boolean") {
      dispatch({ type: "UPDATE_CHAT_CONFIG", updates: { [key]: !val } });
    } else if (val && typeof val === "object" && "open" in val) {
      dispatch({ type: "UPDATE_CHAT_CONFIG", updates: { [key]: { ...val, open: !val.open } } });
    } else {
      dispatch({ type: "UPDATE_CHAT_CONFIG", updates: { [key]: { open: true } } });
    }
  };

  const getConfigStatus = (key: string): string => {
    const current = chatConfig as Record<string, any>;
    const val = current[key];
    if (val === undefined || val === null) return "关闭";
    if (typeof val === "boolean") return val ? "开启" : "关闭";
    if (typeof val === "object" && "open" in val) return val.open ? "开启" : "关闭";
    if (typeof val === "object" && "type" in val) return val.type === "none" ? "关闭" : val.type === "web" ? "浏览器自带(免费)" : "模型";
    return "关闭";
  };

  return (
    <div className="mx-auto max-w-2xl p-6 space-y-6">
      <div className="rounded-xl border bg-card p-5 space-y-4">
        <h3 className="text-sm font-semibold flex items-center gap-2"><SettingsIcon className="h-4 w-4 text-pink-500" /> 系统配置</h3>
        <p className="text-muted-foreground text-xs">可以配置应用的系统参数</p>

        {/* Welcome text */}
        <div>
          <label className="text-xs font-medium flex items-center gap-1">
            <MessageSquareIcon className="h-3.5 w-3.5 text-pink-400" /> 对话开场白
          </label>
          <Textarea value={chatConfig.welcome_text ?? ""}
            onChange={(e) => dispatch({ type: "UPDATE_CHAT_CONFIG", updates: { welcome_text: e.target.value } })}
            className="mt-1.5 min-h-[80px] text-xs"
            placeholder="每次对话开始前，发送一个初始内容。支持标准 Markdown 语法，可使用的额外标记：\n[快捷按键]：用户点击后可以直接发送该问题" />
        </div>

        {/* Variables */}
        <div>
          <label className="text-xs font-medium flex items-center gap-1">
            <VariableIcon className="h-3.5 w-3.5 text-blue-400" /> 全局变量
          </label>
          <div className="mt-1.5 space-y-2">
            {(chatConfig.variables ?? []).map((v, i) => (
              <div key={i} className="flex items-center gap-2">
                <Input value={v.key} placeholder="变量名" className="h-7 text-xs flex-1"
                  onChange={(e) => {
                    const vars = [...(chatConfig.variables ?? [])];
                    vars[i] = { key: e.target.value, label: v.label, type: v.type };
                    dispatch({ type: "UPDATE_CHAT_CONFIG", updates: { variables: vars } });
                  }} />
                <Input value={v.label} placeholder="标签" className="h-7 text-xs flex-1"
                  onChange={(e) => {
                    const vars = [...(chatConfig.variables ?? [])];
                    vars[i] = { key: v.key, label: e.target.value, type: v.type };
                    dispatch({ type: "UPDATE_CHAT_CONFIG", updates: { variables: vars } });
                  }} />
                <Button variant="ghost" size="icon-sm" onClick={() => {
                  const vars = (chatConfig.variables ?? []).filter((_, j) => j !== i);
                  dispatch({ type: "UPDATE_CHAT_CONFIG", updates: { variables: vars } });
                }}><XIcon className="h-3 w-3" /></Button>
              </div>
            ))}
            <Button variant="outline" size="sm" className="h-7 text-xs w-full"
              onClick={() => dispatch({ type: "UPDATE_CHAT_CONFIG", updates: { variables: [...(chatConfig.variables ?? []), { key: "", label: "", type: "input" }] } })}>
              <PlusIcon className="mr-1 h-3 w-3" /> 新增
            </Button>
          </div>
        </div>

        {/* File Upload */}
        <div className="flex items-center justify-between py-2 border-t">
          <label className="text-xs font-medium flex items-center gap-1.5">
            <UploadIcon className="h-3.5 w-3.5 text-green-500" /> 文件上传
          </label>
          <Button variant="ghost" size="sm" className="h-6 text-xs"
            onClick={() => {
              const current = chatConfig.file_select_config;
              dispatch({ type: "UPDATE_CHAT_CONFIG", updates: { file_select_config: current?.can_select_file ? { can_select_file: false } : { can_select_file: true, can_select_img: true, max_files: 5 } } });
            }}>
            {chatConfig.file_select_config?.can_select_file ? "开启" : "关闭"}
          </Button>
        </div>

        {/* TTS */}
        <div className="flex items-center justify-between py-2 border-t">
          <label className="text-xs font-medium flex items-center gap-1.5">
            <MicIcon className="h-3.5 w-3.5 text-blue-500" /> 语音播放
          </label>
          <Button variant="ghost" size="sm" className="h-6 text-xs"
            onClick={() => {
              const current = chatConfig.tts_config;
              const nextType = !current || current.type === "none" ? "web" : current.type === "web" ? "model" : "none";
              dispatch({ type: "UPDATE_CHAT_CONFIG", updates: { tts_config: { type: nextType as any } } });
            }}>
            {getConfigStatus("tts_config")}
          </Button>
        </div>

        {/* Voice Input */}
        <div className="flex items-center justify-between py-2 border-t">
          <label className="text-xs font-medium flex items-center gap-1.5">
            <MicIcon className="h-3.5 w-3.5 text-orange-500" /> 语音输入
          </label>
          <Button variant="ghost" size="sm" className="h-6 text-xs"
            onClick={() => toggleConfig("voice_input")}>
            {getConfigStatus("voice_input")}
          </Button>
        </div>

        {/* Question Guide */}
        <div className="flex items-center justify-between py-2 border-t">
          <label className="text-xs font-medium flex items-center gap-1.5">
            <SparklesIcon className="h-3.5 w-3.5 text-yellow-500" /> 猜你想问
          </label>
          <Button variant="ghost" size="sm" className="h-6 text-xs"
            onClick={() => {
              const current = chatConfig.question_guide;
              dispatch({ type: "UPDATE_CHAT_CONFIG", updates: { question_guide: { open: !current?.open } } });
            }}>
            {chatConfig.question_guide?.open ? "开启" : "关闭"}
          </Button>
        </div>

        {/* Scheduled Execution */}
        <div className="flex items-center justify-between py-2 border-t">
          <label className="text-xs font-medium flex items-center gap-1.5">
            <TimerIcon className="h-3.5 w-3.5 text-red-500" /> 定时执行
          </label>
          <Button variant="ghost" size="sm" className="h-6 text-xs"
            onClick={() => {
              const current = chatConfig.scheduled_execute;
              dispatch({ type: "UPDATE_CHAT_CONFIG", updates: { scheduled_execute: { open: !current?.open } } });
            }}>
            {chatConfig.scheduled_execute?.open ? "开启" : "未开启"}
          </Button>
        </div>

        {/* Auto Execute */}
        <div className="flex items-center justify-between py-2 border-t">
          <label className="text-xs font-medium flex items-center gap-1.5">
            <ZapIcon className="h-3.5 w-3.5 text-purple-500" /> 自动执行
          </label>
          <Button variant="ghost" size="sm" className="h-6 text-xs"
            onClick={() => {
              const current = chatConfig.auto_execute;
              dispatch({ type: "UPDATE_CHAT_CONFIG", updates: { auto_execute: { open: !current?.open } } });
            }}>
            {chatConfig.auto_execute?.open ? "开启" : "关闭"}
          </Button>
        </div>

        {/* Input Guide */}
        <div className="flex items-center justify-between py-2 border-t">
          <label className="text-xs font-medium flex items-center gap-1.5">
            <TypeIcon className="h-3.5 w-3.5 text-indigo-500" /> 输入引导
          </label>
          <Button variant="ghost" size="sm" className="h-6 text-xs"
            onClick={() => {
              const current = chatConfig.chat_input_guide;
              dispatch({ type: "UPDATE_CHAT_CONFIG", updates: { chat_input_guide: { open: !current?.open } } });
            }}>
            {chatConfig.chat_input_guide?.open ? "开启" : "关闭"}
          </Button>
        </div>

        {/* Instruction */}
        <div className="border-t pt-3">
          <label className="text-xs font-medium">使用说明</label>
          <Textarea value={chatConfig.instruction ?? ""}
            onChange={(e) => dispatch({ type: "UPDATE_CHAT_CONFIG", updates: { instruction: e.target.value } })}
            className="mt-1.5 min-h-[60px] text-xs" placeholder="描述应用的使用说明..." />
        </div>
      </div>
    </div>
  );
}

// ── Inner Editor (with provider context) ───────────────────────────────────

function FlowEditorInner() {
  const { state, dispatch } = useFlowEditor();
  const searchParams = useSearchParams();
  const router = useRouter();

  // Load existing flow from URL param
  useEffect(() => {
    const agentName = searchParams.get("agent");
    if (!agentName) return;
    getAgent(agentName).then((agent) => {
      if (agent.flow) {
        dispatch({
          type: "INIT_FROM_FLOW",
          name: agentName,
          nodes: agent.flow.nodes,
          edges: agent.flow.edges,
          chatConfig: agent.flow.chat_config ?? agent.chat_config ?? undefined,
        });
      } else {
        dispatch({ type: "INIT_FROM_FLOW", name: agentName, nodes: [], edges: [] });
      }
    }).catch(() => {
      // If agent doesn't exist yet, just set the name
      dispatch({ type: "INIT_FROM_FLOW", name: agentName, nodes: [], edges: [] });
    });
  }, [searchParams, dispatch]);

  // Convert FlowNode[] to ReactFlow Node[]
  const GLOBAL_VARS = [
    { key: "userId", label: "使用者 ID", type: "String" },
    { key: "appId", label: "应用 ID", type: "String" },
    { key: "chatId", label: "当前对话 ID", type: "String" },
    { key: "replyId", label: "AI 回复的 ID", type: "String" },
    { key: "histories", label: "历史记录", type: "历史记录" },
    { key: "currentTime", label: "当前时间", type: "String" },
  ];

  const rfNodes: Node[] = state.nodes.map((n) => {
    const isStart = n.flow_node_type === FlowNodeTypeEnum.WORKFLOW_START;
    return {
      id: n.id,
      type: "workflowNode",
      position: n.position,
      data: {
        flowNodeType: n.flow_node_type,
        name: n.name,
        inputs: n.inputs.map((i) => ({ key: i.key, label: i.label })),
        outputs: n.outputs.map((o) => ({ id: o.id, label: o.label })),
        color: NODE_DEFAULTS[n.flow_node_type]?.color ?? "blue",
        globalVars: isStart ? GLOBAL_VARS : undefined,
      },
    };
  });

  // Convert FlowEdge[] to ReactFlow Edge[]
  const rfEdges: Edge[] = state.edges.map((e) => ({
    id: `${e.source}-${e.source_handle}-${e.target}-${e.target_handle}`,
    source: e.source,
    target: e.target,
    sourceHandle: e.source_handle,
    targetHandle: e.target_handle,
    animated: true,
    style: { stroke: "#94a3b8" },
  }));

  const handleAddNode = useCallback((type: FlowNodeTypeEnum) => {
    dispatch({ type: "ADD_NODE", flowNodeType: type });
  }, [dispatch]);

  const handleNodesChange = useCallback((changes: any[]) => {
    for (const change of changes) {
      if (change.type === "position" && change.position) {
        dispatch({ type: "UPDATE_NODE", nodeId: change.id, updates: { position: change.position } });
      } else if (change.type === "remove") {
        dispatch({ type: "DELETE_NODE", nodeId: change.id });
      }
    }
  }, [dispatch]);

  const handleEdgesChange = useCallback((changes: any[]) => {
    for (const change of changes) {
      if (change.type === "remove") {
        // Find the edge to delete
        const edge = rfEdges.find((e) => e.id === change.id);
        if (edge) dispatch({ type: "DELETE_EDGE", source: edge.source, target: edge.target });
      }
    }
  }, [dispatch, rfEdges]);

  const handleConnect = useCallback((connection: Connection) => {
    if (!connection.sourceHandle || !connection.targetHandle) return;
    dispatch({
      type: "ADD_EDGE",
      edge: {
        source: connection.source!,
        source_handle: connection.sourceHandle,
        target: connection.target!,
        target_handle: connection.targetHandle,
      },
    });
  }, [dispatch]);

  const onNodeClick = useCallback((_: any, node: Node) => {
    dispatch({ type: "SELECT_NODE", nodeId: node.id });
  }, [dispatch]);

  const onPaneClick = useCallback(() => {
    dispatch({ type: "SELECT_NODE", nodeId: null });
  }, [dispatch]);

  return (
    <div className="flex h-screen flex-col bg-gray-50">
      <TopBar />
      <div className="flex min-h-0 flex-1">
        {/* Left: Node Panel */}
        <NodePanel onAddNode={handleAddNode} />

        {/* Center: Canvas or Config Tab */}
        {state.activeTab === "config" ? (
          <div className="flex min-w-0 flex-1">
            <div className="flex-1">
              <ReactFlow
                nodes={rfNodes}
                edges={rfEdges}
                nodeTypes={nodeTypes}
                onNodesChange={handleNodesChange}
                onEdgesChange={handleEdgesChange}
                onConnect={handleConnect}
                onNodeClick={onNodeClick}
                onPaneClick={onPaneClick}
                fitView
                deleteKeyCode="Backspace"
              >
                <Background gap={16} size={1} />
                <Controls showInteractive={false} />
                <MiniMap nodeColor="#94a3b8" maskColor="rgba(0,0,0,0.05)" />
              </ReactFlow>
            </div>
            <ConfigPanel />
          </div>
        ) : state.activeTab === "publish" ? (
          <div className="flex flex-1 items-center justify-center">
            <p className="text-muted-foreground text-sm">发布渠道功能开发中</p>
          </div>
        ) : (
          <div className="flex flex-1 items-center justify-center">
            <p className="text-muted-foreground text-sm">对话日志功能开发中</p>
          </div>
        )}
      </div>
    </div>
  );
}

// ── Public Component ───────────────────────────────────────────────────────

export function FlowEditorWorkspace() {
  return (
    <FlowEditorProvider>
      <FlowEditorInner />
    </FlowEditorProvider>
  );
}
