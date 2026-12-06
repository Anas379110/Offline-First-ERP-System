export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

export function useApi() {
  const config = useRuntimeConfig();
  const auth = useAuthStore();
  const base = config.public.apiBase as string;

  async function refreshTokens(): Promise<boolean> {
    if (!auth.refresh) return false;
    try {
      const resp = await fetch(`${base}/auth/token/refresh/`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ refresh: auth.refresh }),
      });
      if (!resp.ok) return false;
      const data = await resp.json();
      auth.setTokens(data.access, auth.refresh);
      return true;
    } catch {
      return false;
    }
  }

  async function raw(path: string, options: RequestInit = {}, retry = true): Promise<Response> {
    const headers: Record<string, string> = { ...(options.headers as Record<string, string> || {}) };
    if (auth.access) headers.Authorization = `Bearer ${auth.access}`;
    if (options.body && !headers["Content-Type"]) headers["Content-Type"] = "application/json";
    const resp = await fetch(`${base}${path}`, { ...options, headers });
    if (resp.status === 401 && retry && auth.refresh) {
      const ok = await refreshTokens();
      if (ok) return raw(path, options, false);
      auth.clear();
      await navigateTo("/login");
    }
    return resp;
  }

  async function request<T = any>(path: string, options: RequestInit = {}): Promise<T> {
    const resp = await raw(path, options);
    if (!resp.ok) throw new ApiError(resp.status, await resp.text());
    return resp.json() as Promise<T>;
  }

  async function download(path: string, filename: string) {
    const resp = await raw(path);
    if (!resp.ok) throw new ApiError(resp.status, "download failed");
    const blob = await resp.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
  }

  return { request, download };
}
