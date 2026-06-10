import { ScrollArea } from "@/components/ui/scroll-area";

import { SettingsSidebar } from "./settings-sidebar";

export default function SettingsLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <div className="flex h-full min-h-0 flex-1">
      <SettingsSidebar />
      <ScrollArea className="h-full min-h-0 flex-1">
        <div className="mx-auto max-w-[800px] p-6 md:p-8">{children}</div>
      </ScrollArea>
    </div>
  );
}
