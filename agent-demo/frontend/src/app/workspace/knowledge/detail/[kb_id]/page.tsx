import { KBDetailLayout } from "@/components/workspace/knowledge/detail/detail-layout";

export default async function KBDetailPage({ params }: { params: Promise<{ kb_id: string }> }) {
  const { kb_id } = await params;
  return <KBDetailLayout kbId={kb_id} />;
}
