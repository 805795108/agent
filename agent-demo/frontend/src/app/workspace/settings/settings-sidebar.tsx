"use client";

import {
  BellIcon,
  BrainIcon,
  CpuIcon,
  InfoIcon,
  PaletteIcon,
  ReceiptIcon,
  SparklesIcon,
  UserIcon,
  WrenchIcon,
} from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";

import { useI18n } from "@/core/i18n/hooks";
import { cn } from "@/lib/utils";

const sections = [
  { id: "account", labelKey: "account" as const, icon: UserIcon },
  { id: "appearance", labelKey: "appearance" as const, icon: PaletteIcon },
  {
    id: "notification",
    labelKey: "notification" as const,
    icon: BellIcon,
  },
  { id: "memory", labelKey: "memory" as const, icon: BrainIcon },
  { id: "models", labelKey: "models" as const, icon: CpuIcon },
  { id: "tools", labelKey: "tools" as const, icon: WrenchIcon },
  { id: "skills", labelKey: "skills" as const, icon: SparklesIcon },
  { id: "billing", labelKey: "billing" as const, icon: ReceiptIcon },
  { id: "about", labelKey: "about" as const, icon: InfoIcon },
] as const;

export function SettingsSidebar() {
  const pathname = usePathname();
  const { t } = useI18n();

  return (
    <nav className="bg-sidebar flex w-[220px] shrink-0 flex-col border-r">
      <div className="p-4 pb-3">
        <h2 className="text-lg font-semibold">{t.settings.title}</h2>
        <p className="text-muted-foreground mt-0.5 text-xs">
          {t.settings.description}
        </p>
      </div>
      <ul className="flex-1 space-y-0.5 overflow-y-auto px-2 pb-4">
        {sections.map(({ id, labelKey, icon: Icon }) => {
          const href = `/workspace/settings/${id}`;
          const active =
            pathname === href ||
            (id === "appearance" && pathname === "/workspace/settings");
          const label =
            labelKey === "models"
              ? "模型"
              : t.settings.sections[labelKey];
          return (
            <li key={id}>
              <Link
                href={href}
                className={cn(
                  "flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium transition-colors",
                  active
                    ? "bg-primary text-primary-foreground shadow-sm"
                    : "text-muted-foreground hover:bg-muted hover:text-foreground",
                )}
              >
                <Icon className="size-4 shrink-0" />
                <span className="truncate">{label}</span>
              </Link>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
