"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { Mic, MicOff, Send, Volume2 } from "lucide-react";

import { Badge } from "@/components/Badge";
import { DataSourceBadge } from "@/components/DataSourceBadge";
import { StateBlock } from "@/components/StateBlock";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { queryVoiceAgent } from "@/lib/api";
import type { DataSource, VoiceQueryResult } from "@/lib/types";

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
  "现在店铺经营情况怎么样",
  "找出高风险商品",
  "差评主要原因是什么",
  "下周适合推广什么商品",
  "我现在最优先该做什么",
];

export default function VoicePage() {
  const [query, setQuery] = useState("");
  const [draftTranscript, setDraftTranscript] = useState("");
  const [listening, setListening] = useState(false);
  const [loading, setLoading] = useState(false);
  const [source, setSource] = useState<DataSource>();
  const [error, setError] = useState<string>();
  const [result, setResult] = useState<VoiceQueryResult | null>(null);
  const [speechSupported, setSpeechSupported] = useState(false);
  const recognitionRef = useRef<SpeechRecognitionLike | null>(null);

  useEffect(() => {
    setSpeechSupported(Boolean(getSpeechRecognition()));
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

      <Card>
        <CardHeader>
          <CardTitle>语音经营助手</CardTitle>
          <p className="text-sm text-muted-foreground">
            像语音助手一样提问，但回答只来自当前经营数据、Agent 指标和证据链。
          </p>
        </CardHeader>
        <CardContent className="space-y-5">
          <div className="rounded-2xl bg-muted/45 p-4 text-sm leading-6 text-muted-foreground">
            当前版本优先使用浏览器语音识别；如果浏览器不支持，可以直接输入文字。等你提供语音 API 后，可替换为后端识别服务。
          </div>

          <div className="flex flex-col gap-3 md:flex-row">
            <Input
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="例如：找出高风险商品，或者问：现在最优先该做什么"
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
            <StateBlock title="当前浏览器不支持内置语音识别" description="可以先使用文字输入；后续接入你的语音 API 后会支持更稳定的识别。" />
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

      {loading ? <StateBlock title="正在基于经营证据分析..." description="正在请求 POST /api/voice/query。" /> : null}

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
                {result.evidence.map((item) => (
                  <div key={`${item.metric}-${item.value}`} className="rounded-2xl bg-muted/45 p-4 text-sm">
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
