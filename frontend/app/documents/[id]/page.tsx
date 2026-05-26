"use client";

import { use } from "react";
import { useDocument } from "@/hooks/useDocument";
import { useRole } from "@/lib/role-context";
import { WorkflowTracker } from "@/components/WorkflowTracker";
import { RoleToggle } from "@/components/RoleToggle";
import { ErrorBanner } from "@/components/ErrorBanner";
import { HeaderFieldsForm } from "@/components/HeaderFieldsForm";
import { BlockSection } from "@/components/BlockSection";
import { WorkflowActions } from "@/components/WorkflowActions";

export default function DocumentPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = use(params);
  const documentId = Number(id);
  const { bundle, loading, error, refresh } = useDocument(documentId);
  const { role } = useRole();

  if (loading) return <main className="p-8">Loading…</main>;
  if (error) return <main className="p-8"><ErrorBanner message={error} /></main>;
  if (!bundle) return null;

  const { document, comments, tasks, events } = bundle;
  // 본문 콘텐츠는 drafter + approved 아님일 때만 편집. 권한 강제는 서버.
  const editable = document.stage !== "approved" && role === "drafter";

  return (
    <main className="mx-auto max-w-5xl space-y-6 p-6">
      <header className="flex items-center justify-between rounded bg-white p-4 shadow-sm">
        <WorkflowTracker stage={document.stage} />
        <RoleToggle />
      </header>

      {document.status === "rejected" && document.reject_reason && (
        <div className="rounded border-l-4 border-red-500 bg-red-50 p-3">
          <p className="text-sm font-semibold text-red-700">반려됨</p>
          <p className="text-sm text-red-700">{document.reject_reason}</p>
        </div>
      )}

      <section className="rounded bg-white p-4 shadow-sm">
        <h2 className="mb-3 text-lg font-semibold">머리말</h2>
        <HeaderFieldsForm documentId={documentId} fields={document.fields} editable={editable} onAfterMutation={refresh} />
      </section>

      <section className="rounded bg-white p-4 shadow-sm">
        <h2 className="mb-3 text-lg font-semibold">본문</h2>
        <div className="space-y-4">
          {document.blocks.map((b) => (
            <BlockSection key={b.id} documentId={documentId} block={b} editable={editable} onAfterMutation={refresh} />
          ))}
        </div>
      </section>

      <WorkflowActions documentId={documentId} stage={document.stage} onAfterMutation={refresh} />

      <section className="rounded bg-white p-4 shadow-sm">
        <h2 className="mb-2 text-lg font-semibold">작업 ({tasks.length})</h2>
        {tasks.length === 0 ? <p className="text-sm text-gray-500">아직 없음.</p> : (
          <ul className="space-y-1 text-sm">
            {tasks.map((t) => <li key={t.id}>[{t.status}] {t.title}</li>)}
          </ul>
        )}
      </section>

      <section className="rounded bg-white p-4 shadow-sm">
        <h2 className="mb-2 text-lg font-semibold">코멘트 ({comments.length})</h2>
        {comments.length === 0 ? <p className="text-sm text-gray-500">아직 없음.</p> : (
          <ul className="space-y-1 text-sm">
            {comments.map((c) => <li key={c.id}>[{c.status}] {c.author_role}: {c.body}</li>)}
          </ul>
        )}
      </section>

      <section className="rounded bg-white p-4 shadow-sm">
        <h2 className="mb-2 text-lg font-semibold">변경 이력 ({events.length})</h2>
        <ul className="space-y-1 text-sm text-gray-600">
          {events.map((e) => (
            <li key={e.id}>
              {new Date(e.created_at).toLocaleString()} · {e.event_type} · {e.actor_role}
              {e.reason && ` · ${e.reason}`}
            </li>
          ))}
        </ul>
      </section>
    </main>
  );
}
