type EmbedPageProps = {
  params: Promise<{ share_id: string }>;
};

export default async function EmbedPage({ params }: EmbedPageProps) {
  const { share_id } = await params;
  return (
    <main className="min-h-screen bg-background p-6 text-foreground">
      <div className="mx-auto max-w-3xl rounded-2xl border bg-card p-6 shadow-sm">
        <p className="text-primary text-sm font-semibold">AgentDemo 共享会话</p>
        <h1 className="mt-2 text-2xl font-semibold">嵌入视图</h1>
        <p className="text-muted-foreground mt-3 text-sm">
          分享令牌：<code>{share_id}</code>
        </p>
        <p className="text-muted-foreground mt-4 text-sm">
          这是用于只读共享对话的 iframe 安全外壳。
          Gateway 分享记录可通过 <code>/api/share/{share_id}</code> 获取。
        </p>
      </div>
    </main>
  );
}
