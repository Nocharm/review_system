"use client";

// 데모용 역할 전환 UI — 서버가 역할 판정을 담당하고, 클라이언트는 X-Role 헤더만 보낸다.
import { useRole } from "@/lib/role-context";
import type { Role } from "@/lib/types";

const ROLES: { value: Role; label: string }[] = [
  { value: "drafter", label: "기안자" },
  { value: "reviewer", label: "검토자" },
  { value: "approver", label: "승인자" },
];

export function RoleToggle() {
  const { role, setRole } = useRole();
  return (
    <div className="inline-flex rounded border border-gray-300 bg-white p-1 text-sm">
      {ROLES.map((r) => (
        <button
          key={r.value}
          type="button"
          onClick={() => setRole(r.value)}
          className={
            r.value === role
              ? "rounded bg-blue-600 px-3 py-1 text-white"
              : "rounded px-3 py-1 text-gray-700 hover:bg-gray-100"
          }
        >
          {r.label}
        </button>
      ))}
    </div>
  );
}
