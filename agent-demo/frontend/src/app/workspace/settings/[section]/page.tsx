"use client";

import { notFound } from "next/navigation";
import { use } from "react";

import { AboutSettingsPage } from "@/components/workspace/settings/about-settings-page";
import { AccountSettingsPage } from "@/components/workspace/settings/account-settings-page";
import { AppearanceSettingsPage } from "@/components/workspace/settings/appearance-settings-page";
import { BillingSettingsPage } from "@/components/workspace/settings/billing-settings-page";
import { MemorySettingsPage } from "@/components/workspace/settings/memory-settings-page";
import { ModelSettingsPage } from "@/components/workspace/settings/model-settings-page";
import { NotificationSettingsPage } from "@/components/workspace/settings/notification-settings-page";
import { SkillSettingsPage } from "@/components/workspace/settings/skill-settings-page";
import { ToolSettingsPage } from "@/components/workspace/settings/tool-settings-page";

const pages: Record<
  string,
  React.ComponentType<{ onClose?: () => void }>
> = {
  account: AccountSettingsPage,
  appearance: AppearanceSettingsPage,
  notification: NotificationSettingsPage,
  memory: MemorySettingsPage,
  models: ModelSettingsPage,
  tools: ToolSettingsPage,
  skills: SkillSettingsPage,
  billing: BillingSettingsPage,
  about: AboutSettingsPage,
};

export default function SettingsSectionPage({
  params,
}: {
  params: Promise<{ section: string }>;
}) {
  const { section } = use(params);
  const Page = pages[section];

  if (!Page) {
    notFound();
  }

  return <Page />;
}
