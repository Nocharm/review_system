import type { Role } from "./types";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE ?? "http://localhost:8000";

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

async function request<T>(
  path: string,
  role: Role,
  init: RequestInit = {}
): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      "X-Role": role,
      ...(init.headers ?? {}),
    },
  });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = body?.detail ?? detail;
    } catch {
      // ignore JSON 파싱 실패
    }
    throw new ApiError(res.status, detail);
  }
  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}

export const api = {
  get<T>(path: string, role: Role) {
    return request<T>(path, role, { method: "GET" });
  },
  post<T>(path: string, role: Role, body?: unknown) {
    return request<T>(path, role, {
      method: "POST",
      body: body == null ? undefined : JSON.stringify(body),
    });
  },
  put<T>(path: string, role: Role, body: unknown) {
    return request<T>(path, role, { method: "PUT", body: JSON.stringify(body) });
  },
  patch<T>(path: string, role: Role, body: unknown) {
    return request<T>(path, role, { method: "PATCH", body: JSON.stringify(body) });
  },
};

export async function apiDownload(
  path: string,
  role: Role
): Promise<{ blob: Blob; filename: string }> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { "X-Role": role },
  });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = body?.detail ?? detail;
    } catch {
      // ignore
    }
    throw new ApiError(res.status, detail);
  }
  const disposition = res.headers.get("content-disposition") ?? "";
  const match = disposition.match(/filename="([^"]+)"/);
  return { blob: await res.blob(), filename: match ? match[1] : "document.docx" };
}
