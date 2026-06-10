"use client";

import { GitHubLogoIcon } from "@radix-ui/react-icons";
import Link from "next/link";

import { AuroraText } from "@/components/ui/aurora-text";
import { Button } from "@/components/ui/button";

import { Section } from "../section";

export function CommunitySection() {
  return (
    <Section
      title={
        <AuroraText colors={["#60A5FA", "#A5FA60", "#A560FA"]}>
          加入社区
        </AuroraText>
      }
      subtitle="贡献你的想法，一起塑造 AgentDemo 的未来。协作、创新，并创造真实影响。"
    >
      <div className="flex justify-center">
        <Button className="text-xl" size="lg" asChild>
          <Link
            href="https://github.com/bytedance/agent-demo"
            target="_blank"
            rel="noopener noreferrer"
          >
            <GitHubLogoIcon />
            立即参与贡献
          </Link>
        </Button>
      </div>
    </Section>
  );
}
