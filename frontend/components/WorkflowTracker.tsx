// 현재 단계를 강조하고 이전 단계를 "완료" 스타일로 표시해 워크플로우 진행 상황을 한눈에 보여준다.
import type { Stage } from "@/lib/types";

const STAGES: { key: Stage; label: string }[] = [
  { key: "draft", label: "작성" },
  { key: "review", label: "검토" },
  { key: "approved", label: "승인" },
];

export function WorkflowTracker({ stage }: { stage: Stage }) {
  const currentIndex = STAGES.findIndex((s) => s.key === stage);
  return (
    <ol className="flex items-center gap-2">
      {STAGES.map((s, i) => {
        const active = i <= currentIndex;
        return (
          <li key={s.key} className="flex items-center gap-2">
            <span
              className={
                active
                  ? "rounded-full bg-blue-600 px-3 py-1 text-sm text-white"
                  : "rounded-full bg-gray-200 px-3 py-1 text-sm text-gray-600"
              }
            >
              {s.label}
            </span>
            {i < STAGES.length - 1 && <span className="text-gray-400">→</span>}
          </li>
        );
      })}
    </ol>
  );
}
