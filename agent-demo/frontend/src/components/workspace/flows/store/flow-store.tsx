/**
 * React context + useReducer store for the workflow editor.
 * Replaces Zustand to avoid adding a new dependency.
 */

"use client";

import { createContext, useCallback, useContext, useReducer, type Dispatch, type ReactNode } from "react";

import type { ChatConfig, FlowEdge, FlowNode, FlowNodeTypeEnum } from "@/core/agents/types";
import { createAgent, updateAgent } from "@/core/agents/api";

import { createNode } from "../templates/node-defaults";

// ── Types ──────────────────────────────────────────────────────────────────

export type EditorTab = "config" | "publish" | "logs";

export interface FlowEditorState {
  agentName: string;
  nodes: FlowNode[];
  edges: FlowEdge[];
  selectedNodeId: string | null;
  chatConfig: ChatConfig;
  isDirty: boolean;
  isSaving: boolean;
  activeTab: EditorTab;
}

type Action =
  | { type: "ADD_NODE"; flowNodeType: FlowNodeTypeEnum; position?: { x: number; y: number } }
  | { type: "UPDATE_NODE"; nodeId: string; updates: Partial<FlowNode> }
  | { type: "DELETE_NODE"; nodeId: string }
  | { type: "SELECT_NODE"; nodeId: string | null }
  | { type: "ADD_EDGE"; edge: FlowEdge }
  | { type: "DELETE_EDGE"; source: string; target: string }
  | { type: "UPDATE_CHAT_CONFIG"; updates: Partial<ChatConfig> }
  | { type: "SET_ACTIVE_TAB"; tab: EditorTab }
  | { type: "SET_SAVING"; saving: boolean }
  | { type: "SET_DIRTY"; dirty: boolean }
  | { type: "INIT_FROM_FLOW"; name: string; nodes: FlowNode[]; edges: FlowEdge[]; chatConfig?: ChatConfig };

// ── Reducer ────────────────────────────────────────────────────────────────

function flowEditorReducer(state: FlowEditorState, action: Action): FlowEditorState {
  switch (action.type) {
    case "ADD_NODE": {
      const pos = action.position ?? { x: 200 + Math.random() * 200, y: 100 + Math.random() * 200 };
      const newNode = createNode(action.flowNodeType, pos);
      return { ...state, nodes: [...state.nodes, newNode], isDirty: true };
    }
    case "UPDATE_NODE":
      return {
        ...state,
        nodes: state.nodes.map((n) => (n.id === action.nodeId ? { ...n, ...action.updates } : n)),
        isDirty: true,
      };
    case "DELETE_NODE":
      return {
        ...state,
        nodes: state.nodes.filter((n) => n.id !== action.nodeId),
        edges: state.edges.filter((e) => e.source !== action.nodeId && e.target !== action.nodeId),
        selectedNodeId: null,
        isDirty: true,
      };
    case "SELECT_NODE":
      return { ...state, selectedNodeId: action.nodeId };
    case "ADD_EDGE": {
      const exists = state.edges.some(
        (e) => e.source === action.edge.source && e.target === action.edge.target && e.source_handle === action.edge.source_handle && e.target_handle === action.edge.target_handle,
      );
      if (exists) return state;
      return { ...state, edges: [...state.edges, action.edge], isDirty: true };
    }
    case "DELETE_EDGE":
      return {
        ...state,
        edges: state.edges.filter((e) => !(e.source === action.source && e.target === action.target)),
        isDirty: true,
      };
    case "UPDATE_CHAT_CONFIG":
      return { ...state, chatConfig: { ...state.chatConfig, ...action.updates }, isDirty: true };
    case "SET_ACTIVE_TAB":
      return { ...state, activeTab: action.tab };
    case "SET_SAVING":
      return { ...state, isSaving: action.saving };
    case "SET_DIRTY":
      return { ...state, isDirty: action.dirty };
    case "INIT_FROM_FLOW":
      return {
        ...state,
        agentName: action.name,
        nodes: action.nodes,
        edges: action.edges,
        chatConfig: action.chatConfig ?? {},
        isDirty: false,
        selectedNodeId: null,
      };
    default:
      return state;
  }
}

// ── Context ────────────────────────────────────────────────────────────────

interface FlowEditorContextValue {
  state: FlowEditorState;
  dispatch: Dispatch<Action>;
  save: () => Promise<void>;
}

const FlowEditorContext = createContext<FlowEditorContextValue | null>(null);

const initialState: FlowEditorState = {
  agentName: "",
  nodes: [],
  edges: [],
  selectedNodeId: null,
  chatConfig: {},
  isDirty: false,
  isSaving: false,
  activeTab: "config",
};

export function FlowEditorProvider({ children }: { children: ReactNode }) {
  const [state, dispatch] = useReducer(flowEditorReducer, initialState);

  const save = useCallback(async () => {
    const { agentName, nodes, edges, chatConfig, isSaving } = state;
    if (isSaving || !agentName) return;
    dispatch({ type: "SET_SAVING", saving: true });
    try {
      const flow = { version: 2, nodes, edges, chat_config: chatConfig };
      try {
        await updateAgent(agentName, { flow, chat_config: chatConfig });
      } catch {
        await createAgent({ name: agentName, type: "flow", description: "Visual workflow agent", soul: "You are a visual workflow agent.", flow, chat_config: chatConfig });
      }
      dispatch({ type: "SET_DIRTY", dirty: false });
    } finally {
      dispatch({ type: "SET_SAVING", saving: false });
    }
  }, [state]);

  return <FlowEditorContext.Provider value={{ state, dispatch, save }}>{children}</FlowEditorContext.Provider>;
}

export function useFlowEditor() {
  const ctx = useContext(FlowEditorContext);
  if (!ctx) throw new Error("useFlowEditor must be used within FlowEditorProvider");
  return ctx;
}
