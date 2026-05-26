"use client";

import { useState } from "react";
import { api, ApiError } from "@/lib/api";
import { useRole } from "@/lib/role-context";
import type { TaskRead } from "@/lib/types";
import { ErrorBanner } from "./ErrorBanner";

interface Props {
  tasks: TaskRead[];
  selectedTaskId: number | null;
  onSelect: (id: number) => void;
  onAfterMutation: () => Promise<void>;
}

export function TasksPanel({ tasks, selectedTaskId, onSelect, onAfterMutation }: Props) {
  const { role } = useRole();
  const [busyId, setBusyId] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function resolve(taskId: number) {
    setBusyId(taskId);
    setError(null);
    try {
      await api.post(`/tasks/${taskId}/resolve`, role);
      await onAfterMutation();
    } catch (e) {
      setError(e instanceof ApiError ? `${e.status}: ${e.message}` : String(e));
    } finally {
      setBusyId(null);
    }
  }

  if (tasks.length === 0) {
    return <p className="text-sm text-gray-500">작업이 아직 없습니다. 검토자가 코멘트를 달면 자동 생성됩니다.</p>;
  }

  return (
    <div className="space-y-2">
      <ErrorBanner message={error} />
      <ul className="space-y-1 text-sm">
        {tasks.map((t) => {
          const selected = t.id === selectedTaskId;
          return (
            <li key={t.id}
              className={selected
                ? "rounded border-2 border-blue-500 bg-blue-50 p-2"
                : "rounded border border-gray-200 p-2 hover:bg-gray-50"}>
              <div className="flex items-center justify-between gap-2">
                <button type="button" onClick={() => onSelect(t.id)} className="flex-1 text-left">
                  <span className={t.status === "resolved" ? "text-gray-400 line-through" : ""}>
                    {t.title}
                  </span>
                </button>
                {t.status === "open" && (
                  <button
                    type="button"
                    disabled={busyId === t.id}
                    onClick={() => resolve(t.id)}
                    className="rounded bg-gray-200 px-2 py-0.5 text-xs hover:bg-gray-300 disabled:opacity-40"
                  >수동 완료</button>
                )}
              </div>
            </li>
          );
        })}
      </ul>
    </div>
  );
}
