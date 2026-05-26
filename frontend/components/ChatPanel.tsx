"use client";

import { useState } from "react";
import { api, ApiError } from "@/lib/api";
import { useRole } from "@/lib/role-context";
import { useTask } from "@/hooks/useTask";
import { ErrorBanner } from "./ErrorBanner";
import { SuggestionCard } from "./SuggestionCard";

interface Props {
  taskId: number;
  onAfterMutation: () => Promise<void>;
}

export function ChatPanel({ taskId, onAfterMutation }: Props) {
  const { role } = useRole();
  const { bundle, loading, error, refresh } = useTask(taskId);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);

  async function send() {
    if (!input.trim()) return;
    setBusy(true);
    setActionError(null);
    try {
      await api.post(`/tasks/${taskId}/messages`, role, { content: input });
      setInput("");
      await refresh();
    } catch (e) {
      setActionError(e instanceof ApiError ? `${e.status}: ${e.message}` : String(e));
    } finally {
      setBusy(false);
    }
  }

  async function generate() {
    setBusy(true);
    setActionError(null);
    try {
      await api.post(`/tasks/${taskId}/suggestions`, role);
      await refresh();
    } catch (e) {
      setActionError(e instanceof ApiError ? `${e.status}: ${e.message}` : String(e));
    } finally {
      setBusy(false);
    }
  }

  async function afterSuggestionDecided() {
    // 본문이 갱신될 수 있으므로 페이지 전체 + 작업 번들 모두 새로고침.
    await Promise.all([refresh(), onAfterMutation()]);
  }

  return (
    <div className="sticky top-6 space-y-3 rounded bg-white p-4 shadow-sm">
      <h2 className="text-lg font-semibold">작업 #{taskId} AI 챗</h2>
      <ErrorBanner message={error ?? actionError} />

      <div className="max-h-72 space-y-2 overflow-y-auto rounded border border-gray-100 p-2 text-sm">
        {loading && <p className="text-gray-500">Loading…</p>}
        {bundle?.messages.length === 0 && <p className="text-gray-400">아직 메시지가 없습니다.</p>}
        {bundle?.messages.map((m) => (
          <div key={m.id} className={m.role === "user" ? "text-blue-700" : "text-gray-700"}>
            <span className="font-semibold">{m.role}</span>: {m.content}
          </div>
        ))}
      </div>

      <div className="flex gap-2">
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="요청을 입력하세요"
          className="flex-1 rounded border border-gray-300 px-2 py-1 text-sm"
        />
        <button
          type="button"
          disabled={busy || !input.trim()}
          onClick={send}
          className="rounded bg-blue-600 px-3 py-1 text-sm text-white disabled:opacity-40"
        >전송</button>
      </div>

      <button
        type="button"
        disabled={busy}
        onClick={generate}
        className="w-full rounded bg-purple-600 px-3 py-1 text-sm text-white disabled:opacity-40"
      >Suggestion 생성</button>

      <div className="space-y-2">
        {bundle?.suggestions.map((s) => (
          <SuggestionCard key={s.id} suggestion={s} onAfterMutation={afterSuggestionDecided} />
        ))}
      </div>
    </div>
  );
}
