import axios, { AxiosError, InternalAxiosRequestConfig } from "axios";

const ACCESS_KEY = "moipis_access";
const REFRESH_KEY = "moipis_refresh";

export const tokenStore = {
  get access() {
    return localStorage.getItem(ACCESS_KEY);
  },
  get refresh() {
    return localStorage.getItem(REFRESH_KEY);
  },
  set(access: string, refresh?: string) {
    localStorage.setItem(ACCESS_KEY, access);
    if (refresh) localStorage.setItem(REFRESH_KEY, refresh);
  },
  clear() {
    localStorage.removeItem(ACCESS_KEY);
    localStorage.removeItem(REFRESH_KEY);
  },
};

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "/api",
  headers: { "Content-Type": "application/json" },
});

api.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  const token = tokenStore.access;
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

let refreshing: Promise<string | null> | null = null;

async function refreshToken(): Promise<string | null> {
  const refresh = tokenStore.refresh;
  if (!refresh) return null;
  try {
    const { data } = await axios.post(
      `${api.defaults.baseURL}/auth/refresh/`,
      { refresh },
    );
    tokenStore.set(data.access);
    return data.access as string;
  } catch {
    tokenStore.clear();
    return null;
  }
}

api.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const original = error.config as InternalAxiosRequestConfig & { _retry?: boolean };
    if (error.response?.status === 401 && original && !original._retry) {
      original._retry = true;
      refreshing = refreshing ?? refreshToken();
      const token = await refreshing;
      refreshing = null;
      if (token) {
        original.headers.Authorization = `Bearer ${token}`;
        return api(original);
      }
      if (!window.location.pathname.startsWith("/login")) {
        window.location.href = "/login";
      }
    }
    return Promise.reject(error);
  },
);

export async function login(loginValue: string, password: string): Promise<void> {
  const { data } = await api.post("/auth/login/", { login: loginValue, password });
  tokenStore.set(data.access, data.refresh);
}

export function logout(): void {
  tokenStore.clear();
}

export function errorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const data = error.response?.data;
    if (typeof data === "string") return data;
    if (data?.detail) return String(data.detail);
    if (data && typeof data === "object") {
      const parts: string[] = [];
      for (const [field, value] of Object.entries(data)) {
        const text = Array.isArray(value) ? value.join(" ") : String(value);
        parts.push(field === "non_field_errors" ? text : `${field}: ${text}`);
      }
      if (parts.length) return parts.join("; ");
    }
    return error.message;
  }
  return error instanceof Error ? error.message : String(error);
}

export async function fetchList<T>(
  url: string,
  params?: Record<string, string | number | undefined>,
): Promise<T[]> {
  const { data } = await api.get(url, { params });
  return Array.isArray(data) ? data : (data.results as T[]);
}
