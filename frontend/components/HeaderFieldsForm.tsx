"use client";

import { useEffect, useState } from "react";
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
          <FieldRow key={f.id} field={f} editable={editable} onSave={save} />
        ))}
      </dl>
      <ErrorBanner message={error} />
    </div>
  );
}

interface RowProps {
  field: HeaderField;
  editable: boolean;
  onSave: (field: HeaderField, value: string) => Promise<void>;
}

function FieldRow({ field, editable, onSave }: RowProps) {
  // 외부 갱신(서버 응답 후 refresh)이 controlled input에 반영되도록 field.value를 동기화.
  const [value, setValue] = useState(field.value);
  useEffect(() => {
    setValue(field.value);
  }, [field.value]);

  return (
    <div className="flex items-center gap-2">
      <dt className="w-24 text-gray-500">{field.label}</dt>
      <dd className="flex-1">
        {editable ? (
          <input
            type="text"
            value={value}
            onChange={(e) => setValue(e.target.value)}
            onBlur={() => onSave(field, value)}
            className="w-full rounded border border-gray-200 px-2 py-1 focus:border-blue-500 focus:outline-none"
          />
        ) : (
          <span>{field.value || <span className="text-gray-400">—</span>}</span>
        )}
      </dd>
    </div>
  );
}
