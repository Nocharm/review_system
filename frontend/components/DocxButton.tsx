"use client";

import { useState } from "react";
import { apiDownload, ApiError } from "@/lib/api";
import { useRole } from "@/lib/role-context";
import { ErrorBanner } from "./ErrorBanner";

export function DocxButton({ documentId }: { documentId: number }) {
  const { role } = useRole();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function download() {
    setBusy(true);
    setError(null);
    try {
      const { blob, filename } = await apiDownload(`/documents/${documentId}/docx`, role);
      const url = URL.createObjectURL(blob);
      const a = window.document.createElement("a");
      a.href = url;
      a.download = filename;
      a.click();
      URL.revokeObjectURL(url);
    } catch (e) {
      setError(e instanceof ApiError ? `${e.status}: ${e.message}` : String(e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div>
      <button
        type="button"
        disabled={busy}
        onClick={download}
        className="rounded bg-emerald-600 px-3 py-1 text-sm text-white hover:bg-emerald-700 disabled:opacity-40"
      >{busy ? "다운로드 중…" : ".docx 다운로드"}</button>
      <ErrorBanner message={error} />
    </div>
  );
}
