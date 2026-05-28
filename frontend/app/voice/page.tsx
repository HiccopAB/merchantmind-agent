"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { Database, Mic, MicOff, RefreshCcw, Send, Volume2 } from "lucide-react";

import { Badge } from "@/components/Badge";
import { DataSourceBadge } from "@/components/DataSourceBadge";
import { StateBlock } from "@/components/StateBlock";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { fetchProductRAGStatus, queryVoiceAgent, rebuildProductRAG } from "@/lib/api";
import type { DataSource, ProductRAGStatus, VoiceQueryResult } from "@/lib/types";

type SpeechRecognitionLike = {
  lang: string;
  continuous: boolean;
  interimResults: boolean;
  start: () => void;
  stop: () => void;
  onresult: ((event: { results: ArrayLike<{ 0: { transcript: string }; isFinal: boolean }> }) => void) | null;
  onend: (() => void) | null;
  onerror: (() => void) | null;
};

function getSpeechRecognition() {
  if (typeof window === "undefined") {
    return null;
  }
  const browserWindow = window as typeof window & {
    SpeechRecognition?: new () => SpeechRecognitionLike;
    webkitSpeechRecognition?: new () => SpeechRecognitionLike;
  };
  return browserWindow.SpeechRecognition ?? browserWindow.webkitSpeechRecognition ?? null;
}

const examples = [
  "现在店铺经营情况怎么样？",
  "找出高销量但评分低的商品",
  "差评主要原因是什么？",
  "下周适合推广什么商品？",
  "我现在最优先应该做什么？",
];

export default function VoicePage() {
  const [query, setQuery] = useState("");
  const [draftTranscript, setDraftTranscript] = useState("");
  const [listening, setListening] = useState(false);
  const [loading, setLoading] = useState(false);
  const [ragLoading, setRagLoading] = useState(false);
  const [source, setSource] = useState<DataSource>();
  const [error, setError] = useState<string>();
  const [result, setResult] = useState<VoiceQueryResult | null>(null);
  const [ragStatus, setRagStatus] = useState<ProductRAGStatus | null>(null);
  const [ragError, setRagError] = useState<string>();
  const [speechSupported, setSpeechSupported] = useState(false);
  const recognitionRef = useRef<SpeechRecognitionLike | null>(null);

  useEffect(() => {
    setSpeechSupported(Boolean(getSpeechRecognition()));
    fetchProductRAGStatus()
      .then(setRagStatus)
      .catch((err: unknown) => setRagError(err instanceof Error ? err.message : "商品知识库状态获取失败"));
  }, []);

  const canSpeak = useMemo(() => typeof window !== "undefined" && "speechSynthesis" in window, []);

  async function ask(nextQuery = query) {
    const trimmed = nextQuery.trim();
    if (!trimmed || loading) {
      return;
    }
    setLoading(true);
    setError(undefined);
    const response = await queryVoiceAgent(trimmed);
    setResult(response.data);
    setSource(response.source);
    setError(response.error);
    setLoading(false);
  }

  async function rebuildKnowledgeBase() {
    setRagLoading(true);
    setRagError(undefined);
    try {
      setRagStatus(await rebuildProductRAG());
    } catch (err) {
      setRagError(err instanceof Error ? err.message : "重建商品知识库失败");
    } finally {
      setRagLoading(false);
    }
  }

  function startListening() {
    const Recognition = getSpeechRecognition();
    if (!Recognition || listening) {
      return;
    }
    const recognition = new Recognition();
    recognition.lang = "zh-CN";
    recognition.continuous = false;
    recognition.interimResults = true;
    recognition.onresult = (event) => {
      let finalText = "";
      let interimText = "";
      for (let index = 0; index < event.results.length; index += 1) {
        const item = event.results[index];
        if (item.isFinal) {
          finalText += item[0].transcript;
        } else {
          interimText += item[0].transcript;
        }
      }
      setDraftTranscript(interimText);
      if (finalText.trim()) {
        setQuery(finalText.trim());
        setDraftTranscript("");
        ask(finalText.trim());
      }
    };
    recognition.onend = () => setListening(false);
    recognition.onerror = () => setListening(false);
    recognitionRef.current = recognition;
    setListening(true);
    recognition.start();
  }

  function stopListening() {
    recognitionRef.current?.stop();
    setListening(false);
  }

  function speakAnswer() {
    if (!canSpeak || !result?.answer) {
      return;
    }
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(result.answer);
    utterance.lang = "zh-CN";
    utterance.rate = 1;
    window.speechSynthesis.speak(utterance);
  }

  return (
    <div className="space-y-6">
      <div className="flex justify-end">
        <DataSourceBadge source={source} error={error} />
      </div>

      <div className="grid gap-6 xl:grid-cols-[1.2fr_0.8fr]">
        <Card>
          <CardHeader>
            <CardTitle>语音经营助手</CardTitle>
            <p className="text-sm text-muted-foreground">
              可以像语音助手一样提问，但回答只来自当前经营数据、Agent 指标和商品 RAG 知识库证据。
            </p>
          </CardHeader>
          <CardContent className="space-y-5">
            <div className="rounded-2xl bg-muted/45 p-4 text-sm leading-6 text-muted-foreground">
              识别层先使用浏览器 Web Speech API；知识层已经接入商品 RAG。后续你给语音识别 API 后，可以把录音识别也迁到后端。
            </div>

            <div className="flex flex-col gap-3 md:flex-row">
              <Input
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                placeholder="例如：找出高销量但评分低的商品，或问：现在最优先应该做什么？"
              />
              <Button onClick={() => ask()} disabled={!query.trim() || loading}>
                <Send className="h-4 w-4" aria-hidden="true" />
                {loading ? "分析中..." : "发送"}
              </Button>
              <Button
                variant={listening ? "destructive" : "secondary"}
                onClick={listening ? stopListening : startListening}
                disabled={!speechSupported}
              >
                {listening ? <MicOff className="h-4 w-4" aria-hidden="true" /> : <Mic className="h-4 w-4" aria-hidden="true" />}
                {listening ? "停止" : "语音输入"}
              </Button>
            </div>

            {!speechSupported ? (
              <StateBlock title="当前浏览器不支持内置语音识别" description="可以先使用文字输入；后续接入语音 API 后会支持更稳定的识别。" />
            ) : null}

            {draftTranscript ? (
              <div className="rounded-2xl border border-dashed border-primary/30 bg-primary/5 p-4 text-sm text-primary">
                正在识别：{draftTranscript}
              </div>
            ) : null}

            <div className="flex flex-wrap gap-2">
              {examples.map((example) => (
                <button
                  key={example}
                  type="button"
                  className="rounded-full bg-muted px-3 py-1.5 text-xs font-semibold text-muted-foreground transition-colors hover:bg-primary/10 hover:text-primary"
                  onClick={() => {
                    setQuery(example);
                    ask(example);
                  }}
                >
                  {example}
                </button>
              ))}
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>商品知识库 RAG</CardTitle>
            <p className="text-sm text-muted-foreground">对所有商品建立向量索引，语音问答会先检索商品证据再生成回答。</p>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid gap-3 text-sm">
              <div className="flex items-center justify-between rounded-2xl bg-muted/45 p-3">
                <span className="text-muted-foreground">数据集</span>
                <span className="font-semibold">{ragStatus?.dataset_source ?? "加载中"}</span>
              </div>
              <div className="flex items-center justify-between rounded-2xl bg-muted/45 p-3">
                <span className="text-muted-foreground">商品文档数</span>
                <span className="font-semibold">{ragStatus ? ragStatus.documents.toLocaleString() : "-"}</span>
              </div>
              <div className="flex items-center justify-between rounded-2xl bg-muted/45 p-3">
                <span className="text-muted-foreground">向量库</span>
                <span className="font-semibold">{ragStatus?.vector_backend ?? "-"}</span>
              </div>
              <div className="flex items-center justify-between rounded-2xl bg-muted/45 p-3">
                <span className="text-muted-foreground">重排器</span>
                <span className="font-semibold">{ragStatus?.reranker ?? "-"}</span>
              </div>
            </div>

            {ragError || ragStatus?.error ? (
              <div className="rounded-2xl bg-amber-50 p-3 text-xs leading-5 text-amber-700">
                {ragError || ragStatus?.error}
              </div>
            ) : null}

            <Button onClick={rebuildKnowledgeBase} disabled={ragLoading} variant="outline" className="w-full">
              {ragLoading ? <RefreshCcw className="h-4 w-4 animate-spin" /> : <Database className="h-4 w-4" />}
              {ragLoading ? "正在重建知识库..." : "重建商品知识库"}
            </Button>
          </CardContent>
        </Card>
      </div>

      {loading ? <StateBlock title="正在基于经营证据分析..." description="正在请求 POST /api/voice/query，并检索商品 RAG 知识库。" /> : null}

      {result ? (
        <section className="grid gap-6 xl:grid-cols-[1.05fr_0.95fr]">
          <Card>
            <CardHeader>
              <div className="flex flex-wrap items-center gap-3">
                <CardTitle>AI 语音回答</CardTitle>
                <Badge tone="blue">{result.intent}</Badge>
              </div>
              <p className="text-sm text-muted-foreground">问题：{result.query}</p>
            </CardHeader>
            <CardContent className="space-y-4">
              <p className="text-sm leading-7 text-muted-foreground">{result.answer}</p>
              <Button variant="outline" onClick={speakAnswer} disabled={!canSpeak}>
                <Volume2 className="h-4 w-4" aria-hidden="true" />
                播放回答
              </Button>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>证据与下一步动作</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-3">
                {result.evidence.map((item, index) => (
                  <div key={`${item.metric}-${index}`} className="rounded-2xl bg-muted/45 p-4 text-sm">
                    <p className="font-semibold text-foreground">{item.metric}</p>
                    <p className="mt-1 text-muted-foreground">{item.value}</p>
                    <p className="mt-1 text-xs leading-5 text-muted-foreground">{item.insight}</p>
                  </div>
                ))}
              </div>
              <div className="space-y-2">
                {result.suggested_actions.map((action) => (
                  <div key={action} className="rounded-xl bg-primary/5 px-3 py-2 text-sm text-primary">
                    {action}
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>

          {result.rag_context?.length ? (
            <Card className="xl:col-span-2">
              <CardHeader>
                <CardTitle>商品 RAG 检索结果</CardTitle>
              </CardHeader>
              <CardContent className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
                {result.rag_context.map((item, index) => (
                  <div key={`${item.metadata.product_id}-${index}`} className="rounded-2xl bg-muted/45 p-4 text-sm">
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge tone="blue">{item.metadata.category ?? "未分类"}</Badge>
                      <Badge tone="green">RAG {item.rerank_score ?? item.score ?? "-"}</Badge>
                    </div>
                    <p className="mt-3 font-semibold text-foreground">{item.metadata.product ?? "未知商品"}</p>
                    <p className="mt-2 text-xs leading-5 text-muted-foreground">
                      {item.metadata.revenue ?? "-"} / {item.metadata.orders ?? 0} 单 / {item.metadata.avg_score ?? 0} 分
                    </p>
                    <p className="mt-2 line-clamp-3 text-xs leading-5 text-muted-foreground">{item.text}</p>
                  </div>
                ))}
              </CardContent>
            </Card>
          ) : null}

          <Card className="xl:col-span-2">
            <CardHeader>
              <CardTitle>语音助手提示词</CardTitle>
            </CardHeader>
            <CardContent>
              <pre className="whitespace-pre-wrap rounded-2xl bg-slate-950 p-4 text-xs leading-6 text-slate-100">
                {result.system_prompt}
              </pre>
            </CardContent>
          </Card>
        </section>
      ) : null}
    </div>
  );
}
