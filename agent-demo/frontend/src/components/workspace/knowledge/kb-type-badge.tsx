import { Badge } from "@/components/ui/badge";
import type { KBType } from "@/core/knowledge";

const badgeConfig: Record<KBType, { label: string; className: string }> = {
  general: {
    label: "通用知识库",
    className: "bg-blue-100 text-blue-700 border-blue-200 dark:bg-blue-900/30 dark:text-blue-400 dark:border-blue-800",
  },
  defect: {
    label: "缺陷知识库",
    className: "bg-orange-100 text-orange-700 border-orange-200 dark:bg-orange-900/30 dark:text-orange-400 dark:border-orange-800",
  },
};

export function KBTypeBadge({ type }: { type: KBType }) {
  const config = badgeConfig[type];
  return <Badge variant="outline" className={config.className}>{config.label}</Badge>;
}
