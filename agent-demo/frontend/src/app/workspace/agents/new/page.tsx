"use client";

import {
  ArrowLeftIcon,
  BotIcon,
  CheckCircleIcon,
  GitBranchIcon,
  InfoIcon,
  MoreHorizontalIcon,
  SaveIcon,
} from "lucide-react";
import { useRouter, useSearchParams } from "next/navigation";
import { useCallback, useEffect, useMemo, useState } from "react";
import { toast } from "sonner";

import {
  PromptInput,
  PromptInputFooter,
  PromptInputSubmit,
  PromptInputTextarea,
} from "@/components/ai-elements/prompt-input";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Input } from "@/components/ui/input";
import { ArtifactsProvider } from "@/components/workspace/artifacts";
import { MessageList } from "@/components/workspace/messages";
import { ThreadContext } from "@/components/workspace/messages/context";
import type { Agent } from "@/core/agents";
import {
  AgentNameCheckError,
  AgentsApiDisabledError,
  checkAgentName,
  createAgent,
  getAgent,
} from "@/core/agents/api";
import { useI18n } from "@/core/i18n/hooks";
import { useThreadStream } from "@/core/threads/hooks";
import { uuid } from "@/core/utils/uuid";
import { isIMEComposing } from "@/lib/ime";
import { cn } from "@/lib/utils";

type Step = "type" | "name" | "chat";
type AgentType = "agent" | "flow";
type SetupAgentStatus = "idle" | "requested" | "completed";

const NAME_RE = /^[A-Za-z0-9-]+$/;
const SAVE_HINT_STORAGE_KEY = "agent_demo.agent-create.save-hint-seen";
const AGENT_READ_RETRY_DELAYS_MS = [200, 500, 1_000, 2_000];

function wait(ms: number) {
  return new Promise((resolve) => window.setTimeout(resolve, ms));
}

async function getAgentWithRetry(agentName: string) {
  for (const delay of [0, ...AGENT_READ_RETRY_DELAYS_MS]) {
    if (delay > 0) {
      await wait(delay);
    }
    try {
      return await getAgent(agentName);
    } catch {
      // Retry until the write settles or the attempts are exhausted.
    }
  }
  return null;
}

// ── Agent Type Card ────────────────────────────────────────────────────────

function AgentTypeCard({
  icon: Icon,
  title,
  description,
  selected,
  onClick,
}: {
  icon: React.ComponentType<{ className?: string }>;
  title: string;
  description: string;
  selected: boolean;
  onClick: () => void;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={cn(
        "flex flex-col gap-3 rounded-xl border-2 p-5 text-left transition-all",
        selected
          ? "border-primary bg-primary/5 shadow-sm"
          : "border-border bg-card hover:border-primary/40 hover:shadow-sm",
      )}
    >
      <div
        className={cn(
          "flex h-11 w-11 items-center justify-center rounded-lg",
          selected ? "bg-primary/15 text-primary" : "bg-muted text-muted-foreground",
        )}
      >
        <Icon className="h-6 w-6" />
      </div>
      <div>
        <p className="text-sm font-semibold">{title}</p>
        <p className="text-muted-foreground mt-1 text-xs leading-relaxed">{description}</p>
      </div>
    </button>
  );
}

// ── Main Page ──────────────────────────────────────────────────────────────

export default function NewAgentPage() {
  const { t } = useI18n();
  const router = useRouter();
  const searchParams = useSearchParams();

  // Support ?type=flow query param to pre-select workflow type
  const preselectedType = searchParams.get("type") as AgentType | null;

  const [step, setStep] = useState<Step>(preselectedType ? "name" : "type");
  const [agentType, setAgentType] = useState<AgentType>(preselectedType ?? "agent");
  const [nameInput, setNameInput] = useState("");
  const [nameError, setNameError] = useState("");
  const [isCheckingName, setIsCheckingName] = useState(false);
  const [agentName, setAgentName] = useState("");
  const [agent, setAgent] = useState<Agent | null>(null);
  const [showSaveHint, setShowSaveHint] = useState(false);
  const [setupAgentStatus, setSetupAgentStatus] = useState<SetupAgentStatus>("idle");

  const threadId = useMemo(() => uuid(), []);

  const { thread, sendMessage } = useThreadStream({
    threadId: undefined,
    context: { mode: "flash", is_bootstrap: true },
    onFinish() {
      if (!agent && setupAgentStatus === "requested") {
        setSetupAgentStatus("idle");
      }
    },
    onToolEnd({ name }) {
      if (name !== "setup_agent" || !agentName) return;
      setSetupAgentStatus("completed");
      void getAgentWithRetry(agentName).then((fetched) => {
        if (fetched) {
          setAgent(fetched);
          return;
        }
        toast.error(t.agents.agentCreatedPendingRefresh);
      });
    },
  });

  useEffect(() => {
    if (typeof window === "undefined" || step !== "chat") return;
    if (window.localStorage.getItem(SAVE_HINT_STORAGE_KEY) === "1") return;
    setShowSaveHint(true);
    window.localStorage.setItem(SAVE_HINT_STORAGE_KEY, "1");
  }, [step]);

  // ── Type Selection → Name Input ────────────────────────────────────────
  const handleSelectType = useCallback((type: AgentType) => {
    setAgentType(type);
    setStep("name");
  }, []);

  // ── Name Confirmation ──────────────────────────────────────────────────
  const handleConfirmName = useCallback(async () => {
    const trimmed = nameInput.trim();
    if (!trimmed) return;
    if (!NAME_RE.test(trimmed)) {
      setNameError(t.agents.nameStepInvalidError);
      return;
    }

    setNameError("");
    setIsCheckingName(true);
    try {
      const result = await checkAgentName(trimmed);
      if (!result.available) {
        setNameError(t.agents.nameStepAlreadyExistsError);
        return;
      }
    } catch (err) {
      if (err instanceof AgentsApiDisabledError) {
        setNameError(t.agents.nameStepApiDisabledError);
      } else if (err instanceof AgentNameCheckError && err.reason === "backend_unreachable") {
        setNameError(t.agents.nameStepNetworkError);
      } else if (err instanceof AgentNameCheckError && err.reason === "request_failed") {
        setNameError(
          err.detail
            ? t.agents.nameStepCheckErrorWithDetail.replace("{detail}", err.detail)
            : t.agents.nameStepCheckError,
        );
      } else {
        setNameError(t.agents.nameStepCheckError);
      }
      return;
    } finally {
      setIsCheckingName(false);
    }

    // ─ Workflow: create and redirect ────────────────────────────────────
    if (agentType === "flow") {
      try {
        await createAgent({
          name: trimmed,
          type: "flow",
          description: "Visual workflow agent",
          soul: "You are a visual workflow agent.",
        });
        router.push(`/workspace/flows?agent=${encodeURIComponent(trimmed)}`);
        return;
      } catch (error) {
        setNameError(error instanceof Error ? error.message : t.agents.nameStepCheckError);
        return;
      }
    }

    // ── Chat Agent: proceed to chat-based creation ───────────────────────
    setAgentName(trimmed);
    setStep("chat");
    await sendMessage(
      threadId,
      { text: t.agents.nameStepBootstrapMessage.replace("{name}", trimmed), files: [] },
      { agent_name: trimmed },
    );
  }, [
    nameInput,
    agentType,
    router,
    sendMessage,
    t.agents.nameStepAlreadyExistsError,
    t.agents.nameStepApiDisabledError,
    t.agents.nameStepNetworkError,
    t.agents.nameStepBootstrapMessage,
    t.agents.nameStepCheckError,
    t.agents.nameStepCheckErrorWithDetail,
    t.agents.nameStepInvalidError,
    threadId,
  ]);

  const handleNameKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === "Enter" && !isIMEComposing(e)) {
      e.preventDefault();
      void handleConfirmName();
    }
  };

  // ── Chat submit ────────────────────────────────────────────────────────
  const handleChatSubmit = useCallback(
    async (text: string) => {
      const trimmed = text.trim();
      if (!trimmed || thread.isLoading) return;
      await sendMessage(threadId, { text: trimmed, files: [] }, { agent_name: agentName });
    },
    [agentName, sendMessage, thread.isLoading, threadId],
  );

  const handleSaveAgent = useCallback(async () => {
    if (!agentName || agent || thread.isLoading || setupAgentStatus !== "idle") return;
    setSetupAgentStatus("requested");
    setShowSaveHint(false);
    try {
      await sendMessage(
        threadId,
        { text: t.agents.saveCommandMessage, files: [] },
        { agent_name: agentName },
        { additionalKwargs: { hide_from_ui: true } },
      );
      toast.success(t.agents.saveRequested);
    } catch (error) {
      setSetupAgentStatus("idle");
      toast.error(error instanceof Error ? error.message : String(error));
    }
  }, [agent, agentName, sendMessage, setupAgentStatus, t.agents.saveCommandMessage, t.agents.saveRequested, thread.isLoading, threadId]);

  // ── Header ─────────────────────────────────────────────────────────────
  const header = (
    <header className="flex shrink-0 items-center justify-between gap-3 border-b px-4 py-3">
      <div className="flex items-center gap-3">
        <Button variant="ghost" size="icon-sm" onClick={() => router.push("/workspace/agents")}>
          <ArrowLeftIcon className="h-4 w-4" />
        </Button>
        <h1 className="text-sm font-semibold">{t.agents.createPageTitle}</h1>
      </div>
      {step === "chat" ? (
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button variant="ghost" size="icon-sm" aria-label={t.agents.more}>
              <MoreHorizontalIcon className="h-4 w-4" />
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end">
            <DropdownMenuItem
              onSelect={() => void handleSaveAgent()}
              disabled={[Boolean(agent), thread.isLoading, setupAgentStatus !== "idle"].some(Boolean)}
            >
              <SaveIcon className="h-4 w-4" />
              {setupAgentStatus === "requested" ? t.agents.saving : t.agents.save}
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      ) : null}
    </header>
  );

  // ── Step 1: Type Selection ─────────────────────────────────────────────
  if (step === "type") {
    return (
      <div className="flex size-full flex-col">
        {header}
        <main className="flex flex-1 flex-col items-center justify-center px-4">
          <div className="w-full max-w-2xl space-y-8">
            <div className="space-y-2 text-center">
              <h2 className="text-2xl font-semibold">{t.agents.selectTypeTitle}</h2>
              <p className="text-muted-foreground text-sm">{t.agents.selectTypeHint}</p>
            </div>

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <AgentTypeCard
                icon={BotIcon}
                title={t.agents.chatAgentTitle}
                description={t.agents.chatAgentDesc}
                selected={false}
                onClick={() => handleSelectType("agent")}
              />
              <AgentTypeCard
                icon={GitBranchIcon}
                title={t.agents.workflowTitle}
                description={t.agents.workflowDesc}
                selected={false}
                onClick={() => handleSelectType("flow")}
              />
            </div>
          </div>
        </main>
      </div>
    );
  }

  // ── Step 2: Name Input ─────────────────────────────────────────────────
  if (step === "name") {
    const isFlow = agentType === "flow";
    return (
      <div className="flex size-full flex-col">
        {header}
        <main className="flex flex-1 flex-col items-center justify-center px-4">
          <div className="w-full max-w-sm space-y-8">
            <div className="space-y-3 text-center">
              <div className={cn("mx-auto flex h-14 w-14 items-center justify-center rounded-full", isFlow ? "bg-purple-500/10" : "bg-primary/10")}>
                {isFlow ? (
                  <GitBranchIcon className="h-7 w-7 text-purple-500" />
                ) : (
                  <BotIcon className="text-primary h-7 w-7" />
                )}
              </div>
              <div className="space-y-1">
                <h2 className="text-xl font-semibold">
                  {isFlow ? t.agents.workflowTitle : t.agents.chatAgentTitle}
                </h2>
                <p className="text-muted-foreground text-sm">
                  {isFlow ? t.agents.workflowDesc : t.agents.nameStepHint}
                </p>
              </div>
            </div>

            <div className="space-y-3">
              <Input
                autoFocus
                placeholder={isFlow ? t.agents.workflowNamePlaceholder : t.agents.nameStepPlaceholder}
                value={nameInput}
                onChange={(e) => {
                  setNameInput(e.target.value);
                  setNameError("");
                }}
                onKeyDown={handleNameKeyDown}
                className={cn(nameError && "border-destructive")}
              />
              {nameError ? <p className="text-destructive text-sm">{nameError}</p> : null}
              <Button
                className="w-full"
                onClick={() => void handleConfirmName()}
                disabled={!nameInput.trim() || isCheckingName}
              >
                {isFlow ? t.agents.workflowCreateBtn : t.agents.nameStepContinue}
              </Button>
            </div>
          </div>
        </main>
      </div>
    );
  }

  // ── Step 3: Chat-based Creation (agent type only) ──────────────────────
  return (
    <ThreadContext.Provider value={{ thread }}>
      <ArtifactsProvider>
        <div className="flex size-full flex-col">
          {header}
          <main className="flex min-h-0 flex-1 flex-col">
            {showSaveHint ? (
              <div className="px-4 pt-4">
                <div className="mx-auto w-full max-w-(--container-width-md)">
                  <Alert>
                    <InfoIcon className="h-4 w-4" />
                    <AlertDescription>{t.agents.saveHint}</AlertDescription>
                  </Alert>
                </div>
              </div>
            ) : null}

            <div className="flex min-h-0 flex-1 justify-center">
              <MessageList
                className={cn("size-full", showSaveHint ? "pt-4" : "pt-10")}
                threadId={threadId}
                thread={thread}
              />
            </div>

            <div className="bg-background flex shrink-0 justify-center border-t px-4 py-4">
              <div className="w-full max-w-(--container-width-md)">
                {agent ? (
                  <div className="flex flex-col items-center gap-4 rounded-2xl border py-8 text-center">
                    <CheckCircleIcon className="text-primary h-10 w-10" />
                    <p className="font-semibold">{t.agents.agentCreated}</p>
                    <div className="flex gap-2">
                      <Button onClick={() => router.push(`/workspace/agents/${agentName}/chats/new`)}>
                        {t.agents.startChatting}
                      </Button>
                      <Button variant="outline" onClick={() => router.push("/workspace/agents")}>
                        {t.agents.backToGallery}
                      </Button>
                    </div>
                  </div>
                ) : (
                  <PromptInput onSubmit={({ text }) => void handleChatSubmit(text)}>
                    <PromptInputTextarea
                      autoFocus
                      placeholder={t.agents.createPageSubtitle}
                      disabled={thread.isLoading}
                    />
                    <PromptInputFooter className="justify-end">
                      <PromptInputSubmit disabled={thread.isLoading} />
                    </PromptInputFooter>
                  </PromptInput>
                )}
              </div>
            </div>
          </main>
        </div>
      </ArtifactsProvider>
    </ThreadContext.Provider>
  );
}
