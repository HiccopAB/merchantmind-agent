import { Badge } from "@/components/Badge";
import type { DataSource } from "@/lib/types";

export function DataSourceBadge({
  source,
  error,
}: {
  source?: DataSource;
  error?: string;
}) {
  if (!source) {
    return null;
  }

  const isLive = source === "live";

  return (
    <div className="flex flex-wrap items-center justify-end gap-2">
      <Badge tone={isLive ? "green" : "yellow"}>{isLive ? "Live API" : "Mock Fallback"}</Badge>
      {error ? <span className="text-xs text-muted-foreground">接口错误：{error}</span> : null}
    </div>
  );
}
