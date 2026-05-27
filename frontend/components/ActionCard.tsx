"use client";

import { Copy } from "lucide-react";

import { PriorityBadge } from "@/components/Badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import type { ActionTask } from "@/lib/types";

function statusLabel(status: ActionTask["status"]) {
  if (status === "Accepted") {
    return "已接受";
  }
  if (status === "Ignored") {
    return "已忽略";
  }
  if (status === "Draft") {
    return "草稿";
  }
  return "待处理";
}

export function ActionCard({
  task,
  onAccept,
  onIgnore,
  onGenerateCopy,
}: {
  task: ActionTask;
  onAccept?: (id: string) => void;
  onIgnore?: (id: string) => void;
  onGenerateCopy?: (id: string) => void;
}) {
  const sources = task.source_agents?.length
    ? task.source_agents.join(" + ")
    : task.source_agent ?? "Agent";

  return (
    <Card>
      <CardContent className="p-6">
        <div className="flex flex-col gap-5 lg:flex-row lg:items-start lg:justify-between">
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-center gap-3">
              <PriorityBadge priority={task.priority} />
              <span className="rounded-full bg-muted px-2.5 py-1 text-xs font-semibold text-muted-foreground">
                {statusLabel(task.status)}
              </span>
            </div>
            <h3 className="mt-4 text-lg font-semibold tracking-normal">{task.title}</h3>
            <p className="mt-2 max-w-4xl text-sm leading-6 text-muted-foreground">{task.reason}</p>
            <p className="mt-4 text-sm font-semibold text-primary">{sources}</p>
            {task.generated_copy ? (
              <div className="mt-4 rounded-2xl bg-muted/55 p-4 text-sm leading-6 text-muted-foreground">
                <div className="mb-2 flex items-center gap-2 font-semibold text-foreground">
                  <Copy className="h-4 w-4" aria-hidden="true" />
                  生成文案
                </div>
                <pre className="whitespace-pre-wrap font-sans">{task.generated_copy}</pre>
              </div>
            ) : null}
          </div>
          <div className="flex flex-wrap gap-2 lg:justify-end">
            <Button size="sm" onClick={() => onAccept?.(task.id)} disabled={task.status === "Accepted"}>
              接受
            </Button>
            <Button
              size="sm"
              variant="outline"
              onClick={() => onIgnore?.(task.id)}
              disabled={task.status === "Ignored"}
            >
              忽略
            </Button>
            <Button size="sm" variant="secondary" onClick={() => onGenerateCopy?.(task.id)}>
              生成文案
            </Button>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
