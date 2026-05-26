"use client";

import { useCallback, useEffect, useState } from "react";
import { api, ApiError } from "@/lib/api";
import { useRole } from "@/lib/role-context";
import type { ChatMessageRead, SuggestionRead } from "@/lib/types";

export interface TaskBundle {
  messages: ChatMessageRead[];
  suggestions: SuggestionRead[];
}

export function useTask(taskId: number | null) {
  const { role } = useRole();
  const [bundle, setBundle] = useState<TaskBundle | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    if (taskId == null) {
      setBundle(null);
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const [messages, suggestions] = await Promise.all([
        api.get<ChatMessageRead[]>(`/tasks/${taskId}/messages`, role),
        api.get<SuggestionRead[]>(`/tasks/${taskId}/suggestions`, role),
      ]);
      setBundle({ messages, suggestions });
    } catch (e) {
      setError(e instanceof ApiError ? `${e.status}: ${e.message}` : String(e));
    } finally {
      setLoading(false);
    }
  }, [taskId, role]);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  return { bundle, loading, error, refresh };
}
