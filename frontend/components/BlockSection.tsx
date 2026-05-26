"use client";

import { useState } from "react";
import { api, ApiError } from "@/lib/api";
import { useRole } from "@/lib/role-context";
import type { Block, Stage } from "@/lib/types";
import { BlockEditor } from "./BlockEditor";
import { CommentForm } from "./CommentForm";
import { ErrorBanner } from "./ErrorBanner";

const SECTION_LABELS: Record<string, string> = {
  purpose: "목적",
  reason: "사유",
  details: "세부내용",
  budget: "예산",
  expected_effect: "기대효과",
  attachment: "첨부",
};

interface Props {
  documentId: number;
  block: Block;
  editable: boolean;
  stage: Stage;
  onAfterMutation: () => Promise<void>;
}

export function BlockSection({ documentId, block, editable, stage, onAfterMutation }: Props) {
  const { role } = useRole();
  const [error, setError] = useState<string | null>(null);

  async function save(html: string) {
    if (!editable) return;
    if (html === block.html) return;
    setError(null);
    try {
      await api.put(`/documents/${documentId}/blocks/${block.id}`, role, { html });
      await onAfterMutation();
    } catch (e) {
      setError(e instanceof ApiError ? `${e.status}: ${e.message}` : String(e));
    }
  }

  // 코멘트 입력은 검토자 + review 단계일 때만 노출(권한 강제는 서버).
  const showCommentForm = role === "reviewer" && stage === "review";

  return (
    <article className="space-y-1">
      <h3 className="text-sm font-semibold text-gray-700">
        {SECTION_LABELS[block.section] ?? block.section}
      </h3>
      <BlockEditor initialHtml={block.html} editable={editable} onSave={save} />
      <ErrorBanner message={error} />
      {showCommentForm && (
        <CommentForm documentId={documentId} blockId={block.id} onAfterMutation={onAfterMutation} />
      )}
    </article>
  );
}
