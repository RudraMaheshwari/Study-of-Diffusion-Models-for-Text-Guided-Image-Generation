import { API_BASE, GenerationResponse, resolveImageUrl } from "@/lib/api";

async function loadHistory(): Promise<GenerationResponse[]> {
  try {
    const res = await fetch(`${API_BASE}/history?limit=60`, { cache: "no-store" });
    if (!res.ok) return [];
    const data = await res.json();
    return data.items as GenerationResponse[];
  } catch {
    return [];
  }
}

export default async function HistoryPage() {
  const items = await loadHistory();
  return (
    <div className="space-y-6">
      <section>
        <h1 className="text-3xl font-semibold tracking-tight">History</h1>
        <p className="text-sm text-gray-400">Most recent generations.</p>
      </section>

      {items.length === 0 ? (
        <div className="panel text-sm text-gray-400">
          No generations yet. Head to <a className="underline" href="/">the generator</a> and make one.
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {items.map((item) => {
            const imageUrl = resolveImageUrl(item.image_url);
            return (
              <article key={item.id} className="panel space-y-3">
                <div className="aspect-square overflow-hidden rounded-xl bg-ink-900">
                  {imageUrl ? (
                    // eslint-disable-next-line @next/next/no-img-element
                    <img src={imageUrl} alt={item.original_prompt} className="h-full w-full object-cover" />
                  ) : (
                    <div className="flex h-full w-full items-center justify-center text-xs text-gray-500">
                      {item.status}
                    </div>
                  )}
                </div>
                <div className="text-sm text-gray-200 line-clamp-2">{item.original_prompt}</div>
                {item.style_tags.length > 0 && (
                  <div className="flex flex-wrap gap-1.5">
                    {item.style_tags.slice(0, 6).map((t) => (
                      <span key={t} className="tag">{t}</span>
                    ))}
                  </div>
                )}
                <div className="flex items-center justify-between text-[11px] text-gray-500">
                  <span>{new Date(item.created_at).toLocaleString()}</span>
                  <span>seed {item.seed ?? "—"}</span>
                </div>
              </article>
            );
          })}
        </div>
      )}
    </div>
  );
}
