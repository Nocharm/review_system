"use client";

// 문서 상세 읽기 전용 골격 — useDocument로 4개 엔드포인트를 병렬 fetch하고
// 머리말·본문·작업·코멘트·변경이력을 섹션별로 표시한다.
import { use } from "react";
import { useDocument } from "@/hooks/useDocument";
import { WorkflowTracker } from "@/components/WorkflowTracker";
import { RoleToggle } from "@/components/RoleToggle";
import { ErrorBanner } from "@/components/ErrorBanner";
import { SafeHtml } from "@/components/SafeHtml";

const SECTION_LABELS: Record<string, string> = {
  purpose: "목적",
  reason: "사유",
  details: "세부내용",
  budget: "예산",
  expected_effect: "기대효과",
  attachment: "첨부",
};

export default function DocumentPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = use(params);
  const documentId = Number(id);
  const { bundle, loading, error } = useDocument(documentId);

  if (loading) return <main className="p-8">Loading…</main>;
  if (error) return <main className="p-8"><ErrorBanner message={error} /></main>;
  if (!bundle) return null;

  const { document, comments, tasks, events } = bundle;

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
        <dl className="grid grid-cols-2 gap-2 text-sm">
          {document.fields.map((f) => (
            <div key={f.id} className="flex gap-2">
              <dt className="w-24 text-gray-500">{f.label}</dt>
              <dd>{f.value || <span className="text-gray-400">—</span>}</dd>
            </div>
          ))}
        </dl>
      </section>

      <section className="rounded bg-white p-4 shadow-sm">
        <h2 className="mb-3 text-lg font-semibold">본문</h2>
        <div className="space-y-4">
          {document.blocks.map((b) => (
            <article key={b.id}>
              <h3 className="text-sm font-semibold text-gray-700">
                {SECTION_LABELS[b.section] ?? b.section}
              </h3>
              <SafeHtml html={b.html || "<p class='text-gray-400'>—</p>"} className="prose prose-sm mt-1 max-w-none" />
            </article>
          ))}
        </div>
      </section>

      <section className="rounded bg-white p-4 shadow-sm">
        <h2 className="mb-2 text-lg font-semibold">작업 ({tasks.length})</h2>
        {tasks.length === 0 ? (
          <p className="text-sm text-gray-500">아직 없음.</p>
        ) : (
          <ul className="space-y-1 text-sm">
            {tasks.map((t) => (
              <li key={t.id}>[{t.status}] {t.title}</li>
            ))}
          </ul>
        )}
      </section>

      <section className="rounded bg-white p-4 shadow-sm">
        <h2 className="mb-2 text-lg font-semibold">코멘트 ({comments.length})</h2>
        {comments.length === 0 ? (
          <p className="text-sm text-gray-500">아직 없음.</p>
        ) : (
          <ul className="space-y-1 text-sm">
            {comments.map((c) => (
              <li key={c.id}>[{c.status}] {c.author_role}: {c.body}</li>
            ))}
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
