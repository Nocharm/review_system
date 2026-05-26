"use client";

import { useCallback, useEffect, useState } from "react";
import { api, ApiError } from "@/lib/api";
import { useRole } from "@/lib/role-context";
import type {
  CommentRead,
  DocumentRead,
  TaskRead,
  WorkflowEventRead,
} from "@/lib/types";

export interface DocumentBundle {
  document: DocumentRead;
  comments: CommentRead[];
  tasks: TaskRead[];
  events: WorkflowEventRead[];
}

// 문서 상세 페이지에 필요한 4개 엔드포인트를 병렬 fetch해 단일 bundle로 반환한다.
// role이 바뀌면 자동으로 재요청 — 서버가 역할별 권한을 판정하기 때문.
export function useDocument(documentId: number) {
  const { role } = useRole();
  const [bundle, setBundle] = useState<DocumentBundle | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    setError(null);
    try {
      const [document, comments, tasks, events] = await Promise.all([
        api.get<DocumentRead>(`/documents/${documentId}`, role),
        api.get<CommentRead[]>(`/documents/${documentId}/comments`, role),
        api.get<TaskRead[]>(`/documents/${documentId}/tasks`, role),
        api.get<WorkflowEventRead[]>(`/documents/${documentId}/workflow-events`, role),
      ]);
      setBundle({ document, comments, tasks, events });
    } catch (e) {
      setError(e instanceof ApiError ? `${e.status}: ${e.message}` : String(e));
    } finally {
      setLoading(false);
    }
  }, [documentId, role]);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  return { bundle, loading, error, refresh };
}
