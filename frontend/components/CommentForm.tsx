"use client";

import { useState } from "react";
import { api, ApiError } from "@/lib/api";
import { useRole } from "@/lib/role-context";
import { ErrorBanner } from "./ErrorBanner";

interface Props {
  documentId: number;
  blockId: number;
  onAfterMutation: () => Promise<void>;
}

export function CommentForm({ documentId, blockId, onAfterMutation }: Props) {
  const { role } = useRole();
  const [body, setBody] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submit() {
    if (!body.trim()) return;
    setBusy(true);
    setError(null);
    try {
      await api.post(`/documents/${documentId}/comments`, role, { block_id: blockId, body });
      setBody("");
      await onAfterMutation();
    } catch (e) {
      setError(e instanceof ApiError ? `${e.status}: ${e.message}` : String(e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="mt-2 flex flex-col gap-2 sm:flex-row sm:items-center">
      <input
        type="text"
        value={body}
        onChange={(e) => setBody(e.target.value)}
        placeholder="코멘트 (검토자) — 작성하면 작업이 자동 생성됩니다"
        className="flex-1 rounded border border-gray-300 px-2 py-1 text-sm"
      />
      <button
        type="button"
        disabled={busy || !body.trim()}
        onClick={submit}
        className="rounded bg-blue-600 px-3 py-1 text-sm text-white disabled:opacity-40"
      >코멘트 달기</button>
      <ErrorBanner message={error} />
    </div>
  );
}
