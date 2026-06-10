"use client";

import MagicBento, { type BentoCardProps } from "@/components/ui/magic-bento";
import { cn } from "@/lib/utils";

import { Section } from "../section";

const COLOR = "#0a0a0a";
const features: BentoCardProps[] = [
  {
    color: COLOR,
    label: "上下文工程",
    title: "长期 / 短期记忆",
    description: "智能体现在可以更好地理解你",
  },
  {
    color: COLOR,
    label: "长任务运行",
    title: "规划与子任务拆解",
    description:
      "提前规划、推理复杂问题，并按顺序或并行执行",
  },
  {
    color: COLOR,
    label: "可扩展",
    title: "技能与工具",
    description:
      "即插即用，也可以替换内置工具，构建你需要的智能体。",
  },

  {
    color: COLOR,
    label: "持久化",
    title: "带文件系统的沙箱",
    description: "可读、可写、可运行，就像一台真实计算机",
  },
  {
    color: COLOR,
    label: "灵活",
    title: "多模型支持",
    description: "支持豆包、DeepSeek、OpenAI、Gemini 等",
  },
  {
    color: COLOR,
    label: "自由",
    title: "开源",
    description: "MIT 许可证，可自托管，完全可控",
  },
];

export function WhatsNewSection({ className }: { className?: string }) {
  return (
    <Section
      className={cn("", className)}
      title="AgentDemo 2.0 新变化"
      subtitle="AgentDemo 正从深度研究智能体进化为全栈超级智能体"
    >
      <div className="flex w-full items-center justify-center">
        <MagicBento data={features} />
      </div>
    </Section>
  );
}
