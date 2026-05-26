// 에러 메시지가 있을 때만 렌더한다 — null이면 아무것도 반환하지 않아 레이아웃 공간을 차지하지 않는다.
export function ErrorBanner({ message }: { message: string | null }) {
  if (!message) return null;
  return (
    <p className="rounded border border-red-300 bg-red-50 px-3 py-2 text-sm text-red-700">
      {message}
    </p>
  );
}
