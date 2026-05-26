"use client";

import { use, useState } from "react";
import { useDocument } from "@/hooks/useDocument";
import { useRole } from "@/lib/role-context";
import { WorkflowTracker } from "@/components/WorkflowTracker";
import { RoleToggle } from "@/components/RoleToggle";
import { ErrorBanner } from "@/components/ErrorBanner";
import { HeaderFieldsForm } from "@/components/HeaderFieldsForm";
import { BlockSection } from "@/components/BlockSection";
import { WorkflowActions } from "@/components/WorkflowActions";
import { TasksPanel } from "@/components/TasksPanel";
import { ChatPanel } from "@/components/ChatPanel";
import { DocxButton } from "@/components/DocxButton";

export default function DocumentPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = use(params);
  const documentId = Number(id);
  const { bundle, loading, error, refresh } = useDocument(documentId);
  const { role } = useRole();
  const [selectedTaskId, setSelectedTaskId] = useState<number | null>(null);

  if (loading) return <main className="p-8">Loading…</main>;
  if (error) return <main className="p-8"><ErrorBanner message={error} /></main>;
  if (!bundle) return null;

  const { document, comments, tasks, events } = bundle;
  const editable = document.stage !== "approved" && role === "drafter";

  return (
    <main className="mx-auto max-w-7xl space-y-6 p-6">
      <header className="flex items-center justify-between rounded bg-white p-4 shadow-sm">
        <WorkflowTracker stage={document.stage} />
        <div className="flex items-center gap-3">
          {document.stage === "approved" && <DocxButton documentId={documentId} />}
          <RoleToggle />
        </div>
      </header>

      {document.status === "rejected" && document.reject_reason && (
        <div className="rounded border-l-4 border-red-500 bg-red-50 p-3">
          <p className="text-sm font-semibold text-red-700">반려됨</p>
          <p className="text-sm text-red-700">{document.reject_reason}</p>
        </div>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="space-y-6 lg:col-span-2">
          <section className="rounded bg-white p-4 shadow-sm">
            <h2 className="mb-3 text-lg font-semibold">머리말</h2>
            <HeaderFieldsForm documentId={documentId} fields={document.fields} editable={editable} onAfterMutation={refresh} />
          </section>

          <section className="rounded bg-white p-4 shadow-sm">
            <h2 className="mb-3 text-lg font-semibold">본문</h2>
            <div className="space-y-4">
              {document.blocks.map((b) => (
                <BlockSection key={b.id} documentId={documentId} block={b} editable={editable} stage={document.stage} onAfterMutation={refresh} />
              ))}
            </div>
          </section>

          <WorkflowActions documentId={documentId} stage={document.stage} onAfterMutation={refresh} />

          <section className="rounded bg-white p-4 shadow-sm">
            <h2 className="mb-3 text-lg font-semibold">작업</h2>
            <TasksPanel tasks={tasks} selectedTaskId={selectedTaskId} onSelect={setSelectedTaskId} onAfterMutation={refresh} />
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
        </div>

        <aside className="lg:col-span-1">
          {(() => {
            // 선택된 작업이 현재 작업 목록에 없으면(refresh 후 사라졌을 수 있음) 챗 패널을 숨긴다.
            const exists = selectedTaskId != null && tasks.some((t) => t.id === selectedTaskId);
            return exists ? (
              <ChatPanel taskId={selectedTaskId as number} onAfterMutation={refresh} />
            ) : (
              <div className="sticky top-6 rounded bg-white p-4 text-sm text-gray-500 shadow-sm">
                작업을 선택하면 AI 챗이 여기 표시됩니다.
              </div>
            );
          })()}
        </aside>
      </div>
    </main>
  );
}
