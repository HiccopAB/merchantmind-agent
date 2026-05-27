import { Lightbulb, Megaphone, Sparkles, UserRoundCheck } from "lucide-react";

import { PriorityBadge } from "@/components/Badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { Recommendation } from "@/lib/types";

const icons = [Lightbulb, Megaphone, UserRoundCheck, Sparkles];

function evidenceText(evidence?: Record<string, unknown>) {
  if (!evidence) {
    return [];
  }

  return Object.entries(evidence)
    .slice(0, 4)
    .map(([key, value]) => `${key}: ${Array.isArray(value) ? value.join("、") : String(value)}`);
}

export function RecommendationCard({
  item,
  index,
}: {
  item: Recommendation;
  index: number;
}) {
  const Icon = icons[index % icons.length];

  return (
    <Card className="h-full">
      <CardHeader>
        <div className="flex items-start justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-primary/10 text-primary">
              <Icon className="h-5 w-5" aria-hidden="true" />
            </div>
            <div>
              <CardTitle>{item.type}</CardTitle>
              <p className="mt-1 text-sm text-muted-foreground">{item.target}</p>
            </div>
          </div>
          <PriorityBadge priority={item.priority} />
        </div>
      </CardHeader>
      <CardContent>
        <p className="text-sm leading-6 text-muted-foreground">{item.reason}</p>
        <div className="mt-4 grid gap-3 rounded-2xl bg-muted/45 p-4 text-xs text-muted-foreground">
          <div className="flex items-center justify-between gap-3">
            <span className="font-semibold text-foreground">来源 Agent</span>
            <span>{item.source_agent}</span>
          </div>
          {typeof item.score === "number" ? (
            <div className="flex items-center justify-between gap-3">
              <span className="font-semibold text-foreground">推荐分</span>
              <span>{item.score.toFixed(1)}</span>
            </div>
          ) : null}
          {evidenceText(item.evidence).map((line) => (
            <p key={line}>{line}</p>
          ))}
        </div>
        <div className="mt-5 flex flex-wrap gap-2">
          <Button size="sm">加入行动中心</Button>
          <Button size="sm" variant="outline">
            生成文案
          </Button>
          <Button size="sm" variant="ghost">
            忽略
          </Button>
        </div>
      </CardContent>
    </Card>
  );
}
