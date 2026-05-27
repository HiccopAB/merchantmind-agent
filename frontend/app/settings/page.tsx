"use client";

import { useEffect, useState } from "react";
import { KeyRound, Network, Play, Save } from "lucide-react";

import { Badge } from "@/components/Badge";
import { StateBlock } from "@/components/StateBlock";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import {
  fetchAgentWorkflowStatus,
  fetchLLMSettings,
  runAgentWorkflow,
  saveLLMSettings,
} from "@/lib/api";
import type { AgentWorkflowResult, LLMProvider, LLMSettings } from "@/lib/types";

const providerOptions: Array<{ value: LLMProvider; label: string; hint: string }> = [
  { value: "mock", label: "Mock 本地模式", hint: "不调用外部模型，适合离线演示" },
  { value: "openai", label: "OpenAI", hint: "默认 base URL: https://api.openai.com/v1" },
  { value: "deepseek", label: "DeepSeek", hint: "默认 base URL: https://api.deepseek.com" },
  { value: "gemini", label: "Gemini", hint: "当前保存配置，调用层后续扩展" },
  { value: "openai_compatible", label: "OpenAI Compatible", hint: "适合兼容 /chat/completions 的网关" },
];

function defaultModel(provider: LLMProvider) {
  if (provider === "openai") return "gpt-4o-mini";
  if (provider === "deepseek") return "deepseek-chat";
  if (provider === "gemini") return "gemini-1.5-flash";
  if (provider === "openai_compatible") return "gpt-4o-mini";
  return "mock-merchantmind";
}

export default function SettingsPage() {
  const [settings, setSettings] = useState<LLMSettings | null>(null);
  const [provider, setProvider] = useState<LLMProvider>("mock");
  const [model, setModel] = useState("mock-merchantmind");
  const [baseUrl, setBaseUrl] = useState("");
  const [apiKey, setApiKey] = useState("");
  const [temperature, setTemperature] = useState(0.2);
  const [workflowStatus, setWorkflowStatus] = useState<Record<string, unknown> | null>(null);
  const [workflowResult, setWorkflowResult] = useState<AgentWorkflowResult | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [running, setRunning] = useState(false);
  const [message, setMessage] = useState<string>();

  useEffect(() => {
    async function load() {
      setLoading(true);
      try {
        const [nextSettings, nextWorkflowStatus] = await Promise.all([
          fetchLLMSettings(),
          fetchAgentWorkflowStatus(),
        ]);
        setSettings(nextSettings);
        setProvider(nextSettings.provider);
        setModel(nextSettings.model);
        setBaseUrl(nextSettings.base_url);
        setTemperature(nextSettings.temperature);
        setWorkflowStatus(nextWorkflowStatus);
      } finally {
        setLoading(false);
      }
    }
    load();
  }, []);

  async function handleSave() {
    setSaving(true);
    setMessage(undefined);
    try {
      const saved = await saveLLMSettings({
        provider,
        model,
        base_url: baseUrl,
        api_key: apiKey,
        temperature,
      });
      setSettings(saved);
      setApiKey("");
      setMessage("LLM 配置已保存到后端本地配置文件。");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "保存失败");
    } finally {
      setSaving(false);
    }
  }

  async function handleRunWorkflow() {
    setRunning(true);
    setMessage(undefined);
    try {
      setWorkflowResult(await runAgentWorkflow());
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "LangGraph 工作流运行失败");
    } finally {
      setRunning(false);
    }
  }

  if (loading) {
    return <StateBlock title="正在加载 Agent 设置..." description="正在请求 LLM 与 LangGraph 状态。" />;
  }

  return (
    <div className="space-y-6">
      {message ? <StateBlock title={message} /> : null}

      <section className="grid gap-6 xl:grid-cols-[1fr_0.85fr]">
        <Card>
          <CardHeader>
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-primary/10 text-primary">
                <KeyRound className="h-5 w-5" aria-hidden="true" />
              </div>
              <div>
                <CardTitle>大模型接口设置</CardTitle>
                <p className="mt-1 text-sm text-muted-foreground">
                  API Key 存在后端本地配置文件，不会完整回显到前端。
                </p>
              </div>
            </div>
          </CardHeader>
          <CardContent className="space-y-5">
            <div className="grid gap-3 md:grid-cols-2">
              {providerOptions.map((option) => (
                <button
                  key={option.value}
                  type="button"
                  onClick={() => {
                    setProvider(option.value);
                    setModel(defaultModel(option.value));
                  }}
                  className={`rounded-2xl border p-4 text-left transition-colors ${
                    provider === option.value
                      ? "border-primary bg-primary/5"
                      : "border-border bg-card hover:bg-muted/50"
                  }`}
                >
                  <p className="font-semibold text-foreground">{option.label}</p>
                  <p className="mt-1 text-xs leading-5 text-muted-foreground">{option.hint}</p>
                </button>
              ))}
            </div>

            <div className="grid gap-4 md:grid-cols-2">
              <label className="space-y-2 text-sm font-semibold">
                模型名称
                <Input value={model} onChange={(event) => setModel(event.target.value)} />
              </label>
              <label className="space-y-2 text-sm font-semibold">
                Temperature
                <Input
                  type="number"
                  min={0}
                  max={2}
                  step={0.1}
                  value={temperature}
                  onChange={(event) => setTemperature(Number(event.target.value))}
                />
              </label>
            </div>

            <label className="space-y-2 text-sm font-semibold">
              Base URL
              <Input
                value={baseUrl}
                onChange={(event) => setBaseUrl(event.target.value)}
                placeholder="例如：https://api.openai.com/v1 或 https://api.deepseek.com"
              />
            </label>

            <label className="space-y-2 text-sm font-semibold">
              API Key
              <Input
                type="password"
                value={apiKey}
                onChange={(event) => setApiKey(event.target.value)}
                placeholder={settings?.api_key_masked ? `已配置：${settings.api_key_masked}` : "未配置"}
              />
            </label>

            <div className="rounded-2xl bg-muted/45 p-4 text-sm leading-6 text-muted-foreground">
              <p>配置文件位置：{settings?.config_path}</p>
              <p>当前状态：{settings?.configured ? "已配置真实模型" : "Mock 本地模式"}</p>
            </div>

            <Button onClick={handleSave} disabled={saving}>
              <Save className="h-4 w-4" aria-hidden="true" />
              {saving ? "保存中..." : "保存 LLM 设置"}
            </Button>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-primary/10 text-primary">
                <Network className="h-5 w-5" aria-hidden="true" />
              </div>
              <div>
                <CardTitle>LangGraph 工作流</CardTitle>
                <p className="mt-1 text-sm text-muted-foreground">
                  用图节点串联 Data Cleaner 到 Report Agent。
                </p>
              </div>
            </div>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex flex-wrap gap-2">
              <Badge tone={workflowStatus?.installed ? "green" : "yellow"}>
                {workflowStatus?.installed ? "LangGraph 已安装" : "Fallback 模式"}
              </Badge>
              <Badge tone="blue">{String(workflowStatus?.workflow ?? "-")}</Badge>
            </div>

            <Button onClick={handleRunWorkflow} disabled={running}>
              <Play className="h-4 w-4" aria-hidden="true" />
              {running ? "运行中..." : "运行 Agent 图"}
            </Button>

            {workflowResult ? (
              <div className="space-y-4">
                <div className="rounded-2xl bg-muted/45 p-4 text-sm leading-6 text-muted-foreground">
                  <p>运行引擎：{workflowResult.engine}</p>
                  <p>数据源：{String(workflowResult.dataset.source ?? "-")}</p>
                  <p>运行时间：{workflowResult.ran_at}</p>
                </div>
                <div className="rounded-2xl bg-muted/45 p-4">
                  <p className="text-sm font-semibold text-foreground">节点轨迹</p>
                  <div className="mt-3 grid gap-2">
                    {workflowResult.trace.map((step, index) => (
                      <div key={`${step}-${index}`} className="rounded-xl bg-card px-3 py-2 text-sm text-muted-foreground">
                        {index + 1}. {step}
                      </div>
                    ))}
                  </div>
                </div>
                <div className="rounded-2xl bg-muted/45 p-4 text-sm leading-6 text-muted-foreground">
                  {workflowResult.executive_summary}
                </div>
              </div>
            ) : null}
          </CardContent>
        </Card>
      </section>
    </div>
  );
}
