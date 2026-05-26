"use client";

import { useState } from "react";
import { api, ApiError } from "@/lib/api";
import { useRole } from "@/lib/role-context";
import type { HeaderField } from "@/lib/types";
import { ErrorBanner } from "./ErrorBanner";

interface Props {
  documentId: number;
  fields: HeaderField[];
  editable: boolean;
  onAfterMutation: () => Promise<void>;
}

export function HeaderFieldsForm({ documentId, fields, editable, onAfterMutation }: Props) {
  const { role } = useRole();
  const [error, setError] = useState<string | null>(null);

  async function save(field: HeaderField, value: string) {
    if (value === field.value) return;
    setError(null);
    try {
      await api.patch(`/documents/${documentId}/fields/${field.id}`, role, { value });
      await onAfterMutation();
    } catch (e) {
      setError(e instanceof ApiError ? `${e.status}: ${e.message}` : String(e));
    }
  }

  return (
    <div className="space-y-2">
      <dl className="grid grid-cols-2 gap-2 text-sm">
        {fields.map((f) => (
          <div key={f.id} className="flex items-center gap-2">
            <dt className="w-24 text-gray-500">{f.label}</dt>
            <dd className="flex-1">
              {editable ? (
                <input
                  type="text"
                  defaultValue={f.value}
                  onBlur={(e) => save(f, e.target.value)}
                  className="w-full rounded border border-gray-200 px-2 py-1 focus:border-blue-500 focus:outline-none"
                />
              ) : (
                <span>{f.value || <span className="text-gray-400">—</span>}</span>
              )}
            </dd>
          </div>
        ))}
      </dl>
      <ErrorBanner message={error} />
    </div>
  );
}
