"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { api, ApiError } from "@/lib/api";
import { useRole } from "@/lib/role-context";
import type { DocumentRead } from "@/lib/types";

export default function LandingPage() {
  const router = useRouter();
  const { role } = useRole();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleCreate() {
    setBusy(true);
    setError(null);
    try {
      const doc = await api.post<DocumentRead>("/documents", role);
      router.push(`/documents/${doc.id}`);
    } catch (e) {
      setError(e instanceof ApiError ? `${e.status}: ${e.message}` : String(e));
      setBusy(false);
    }
  }

  return (
    <main className="mx-auto max-w-2xl px-6 py-16">
      <h1 className="text-3xl font-bold">review_system 데모</h1>
      <p className="mt-3 text-gray-600">
        품의문서를 생성하고, 코멘트·AI 수정·승인·.docx 출력까지 한 화면에서 시연합니다.
      </p>
      <button
        type="button"
        onClick={handleCreate}
        disabled={busy}
        className="mt-8 rounded bg-blue-600 px-4 py-2 text-white hover:bg-blue-700 disabled:opacity-50"
      >
        {busy ? "생성 중…" : "새 품의문서 작성"}
      </button>
      {error && <p className="mt-4 text-red-600">{error}</p>}
    </main>
  );
}
