export const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export type UserRole = "admin" | "salesman" | "production" | "accountant" | "auditor" | "owner";

export interface AuthUser {
  uid: string;
  email: string;
  name: string;
  role: UserRole;
  token?: string;
}

export async function apiFetch<T = any>(
  path: string,
  options: RequestInit & { user?: AuthUser | null } = {}
): Promise<T> {
  const { user, headers: customHeaders, ...rest } = options;
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(customHeaders as Record<string, string>),
  };

  if (user?.token) {
    headers["Authorization"] = `Bearer ${user.token}`;
  } else if (user) {
    headers["X-Mock-User-Id"] = user.uid;
    headers["X-Mock-Role"] = user.role;
  } else {
    headers["X-Mock-User-Id"] = "admin-1";
    headers["X-Mock-Role"] = "admin";
  }

  const res = await fetch(`${API_BASE_URL}${path}`, {
    ...rest,
    cache: "no-store",
    headers,
  });

  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const err = await res.json();
      detail = err.detail || detail;
    } catch {
      // ignore
    }
    throw new Error(detail);
  }

  return res.json();
}

export function getDownloadUrl(path: string): string {
  return `${API_BASE_URL}${path}`;
}
