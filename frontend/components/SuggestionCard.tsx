"use client";

import { useState } from "react";
import { api, ApiError } from "@/lib/api";
import { useRole } from "@/lib/role-context";
import type { SuggestionRead } from "@/lib/types";
import { ErrorBanner } from "./ErrorBanner";
import { SafeHtml } from "./SafeHtml";

interface Props {
  suggestion: SuggestionRead;
  onAfterMutation: () => Promise<void>;
}

export function SuggestionCard({ suggestion, onAfterMutation }: Props) {
  const { role } = useRole();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function decide(action: "accept" | "reject") {
    setBusy(true);
    setError(null);
    try {
      await api.post(`/suggestions/${suggestion.id}/${action}`, role);
      await onAfterMutation();
    } catch (e) {
      setError(e instanceof ApiError ? `${e.status}: ${e.message}` : String(e));
    } finally {
      setBusy(false);
    }
  }

  const badgeColor =
    suggestion.status === "pending" ? "bg-yellow-100 text-yellow-800"
    : suggestion.status === "accepted" ? "bg-green-100 text-green-800"
    : suggestion.status === "rejected" ? "bg-gray-100 text-gray-600"
    : "bg-red-100 text-red-700"; // stale

  return (
    <div className="space-y-2 rounded border border-gray-200 p-3">
      <div className="flex items-center justify-between">
        <span className={`rounded px-2 py-0.5 text-xs ${badgeColor}`}>{suggestion.status}</span>
        <span className="text-xs text-gray-500">{new Date(suggestion.created_at).toLocaleString()}</span>
      </div>
      <div>
        <p className="text-xs font-semibold text-gray-600">diff</p>
        <SafeHtml
          html={suggestion.diff_html}
          className="prose prose-sm mt-1 max-w-none rounded bg-gray-50 p-2 [&_del]:bg-red-100 [&_del]:text-red-800 [&_ins]:bg-green-100 [&_ins]:text-green-800"
        />
      </div>
      {suggestion.status === "pending" && (
        <div className="flex gap-2">
          <button
            type="button"
            disabled={busy}
            onClick={() => decide("accept")}
            className="rounded bg-green-600 px-3 py-1 text-sm text-white disabled:opacity-40"
          >수락</button>
          <button
            type="button"
            disabled={busy}
            onClick={() => decide("reject")}
            className="rounded bg-gray-300 px-3 py-1 text-sm text-gray-800 disabled:opacity-40"
          >거절</button>
        </div>
      )}
      {suggestion.status === "stale" && (
        <p className="text-xs text-red-700">블록이 변경되어 더 이상 유효하지 않습니다. 새 제안을 생성하세요.</p>
      )}
      <ErrorBanner message={error} />
    </div>
  );
}
