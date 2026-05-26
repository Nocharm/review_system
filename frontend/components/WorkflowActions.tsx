"use client";

import { useState } from "react";
import { api, ApiError } from "@/lib/api";
import { useRole } from "@/lib/role-context";
import type { Stage } from "@/lib/types";
import { ErrorBanner } from "./ErrorBanner";

interface Props {
  documentId: number;
  stage: Stage;
  onAfterMutation: () => Promise<void>;
}

export function WorkflowActions({ documentId, stage, onAfterMutation }: Props) {
  const { role } = useRole();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [rejecting, setRejecting] = useState(false);
  const [reason, setReason] = useState("");

  async function call(path: string, body?: unknown) {
    setBusy(true);
    setError(null);
    try {
      await api.post(path, role, body);
      await onAfterMutation();
      setRejecting(false);
      setReason("");
    } catch (e) {
      setError(e instanceof ApiError ? `${e.status}: ${e.message}` : String(e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-2 rounded bg-white p-4 shadow-sm">
      <h2 className="text-lg font-semibold">단계 전이</h2>
      <div className="flex flex-wrap gap-2">
        <button
          type="button"
          disabled={busy || stage !== "draft"}
          onClick={() => call(`/documents/${documentId}/submit`)}
          className="rounded bg-blue-600 px-3 py-1 text-sm text-white disabled:opacity-40"
        >제출</button>
        <button
          type="button"
          disabled={busy || stage !== "review"}
          onClick={() => call(`/documents/${documentId}/approve`)}
          className="rounded bg-green-600 px-3 py-1 text-sm text-white disabled:opacity-40"
        >승인</button>
        <button
          type="button"
          disabled={busy || stage !== "review"}
          onClick={() => {
            setRejecting((v) => {
              if (v) setReason("");
              return !v;
            });
          }}
          className="rounded bg-red-600 px-3 py-1 text-sm text-white disabled:opacity-40"
        >반려</button>
      </div>
      {rejecting && (
        <div className="flex flex-col gap-2 sm:flex-row sm:items-center">
          <input
            type="text"
            value={reason}
            onChange={(e) => setReason(e.target.value)}
            placeholder="반려 사유 (필수)"
            className="flex-1 rounded border border-gray-300 px-2 py-1 text-sm"
          />
          <button
            type="button"
            disabled={busy || !reason.trim()}
            onClick={() => call(`/documents/${documentId}/reject`, { reason })}
            className="rounded bg-red-700 px-3 py-1 text-sm text-white disabled:opacity-40"
          >반려 보내기</button>
        </div>
      )}
      <ErrorBanner message={error} />
    </div>
  );
}
