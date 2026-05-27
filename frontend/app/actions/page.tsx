"use client";

import { useEffect, useState } from "react";

import { ActionCard } from "@/components/ActionCard";
import { DataSourceBadge } from "@/components/DataSourceBadge";
import { StateBlock } from "@/components/StateBlock";
import { acceptAction, fetchActions, generateActionCopy, ignoreAction } from "@/lib/api";
import type { ActionTask, DataSource } from "@/lib/types";

export default function ActionsPage() {
  const [tasks, setTasks] = useState<ActionTask[]>([]);
  const [source, setSource] = useState<DataSource>();
  const [error, setError] = useState<string>();
  const [operationError, setOperationError] = useState<string>();
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;

    async function loadActions() {
      setLoading(true);
      const result = await fetchActions();
      if (!active) {
        return;
      }
      setTasks(result.data);
      setSource(result.source);
      setError(result.error);
      setLoading(false);
    }

    loadActions();

    return () => {
      active = false;
    };
  }, []);

  function updateTask(next: ActionTask) {
    setTasks((current) => current.map((task) => (task.id === next.id ? next : task)));
  }

  async function runAction(actionId: string, handler: (id: string) => Promise<ActionTask>) {
    setOperationError(undefined);
    try {
      const next = await handler(actionId);
      updateTask(next);
    } catch (actionError) {
      setOperationError(
        actionError instanceof Error ? actionError.message : "行动状态更新失败，请检查后端接口。",
      );
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex justify-end">
        <DataSourceBadge source={source} error={error} />
      </div>

      {loading ? <StateBlock title="正在加载行动中心..." description="正在请求 GET /api/actions。" /> : null}

      {!loading && error ? (
        <StateBlock title="接口请求失败，已切换到 Mock Fallback" description="任务卡片仍可展示，但按钮会继续调用真实后端。" />
      ) : null}

      {operationError ? <StateBlock title="行动操作失败" description={operationError} /> : null}

      {!loading && tasks.length === 0 ? (
        <StateBlock title="暂无行动任务" description="请检查 Decision Agent 是否已经生成任务。" />
      ) : null}

      {!loading && tasks.length > 0 ? (
        <section className="space-y-4">
          {tasks.map((task) => (
            <ActionCard
              key={task.id}
              task={task}
              onAccept={(id) => runAction(id, acceptAction)}
              onIgnore={(id) => runAction(id, ignoreAction)}
              onGenerateCopy={(id) => runAction(id, generateActionCopy)}
            />
          ))}
        </section>
      ) : null}
    </div>
  );
}
