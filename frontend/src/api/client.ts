import type {
  ActionSimulationResponse,
  AskResponse,
  DomainSummary,
  FullOntologyResponse,
  HealthResponse,
  RetrievedConcept,
  RootCauseResponse,
} from "../types/ontology";

const API_BASE = "";
const TOKEN_STORAGE_KEY = "ontobi_pin_token";

export function getStoredToken(): string | null {
  try {
    return sessionStorage.getItem(TOKEN_STORAGE_KEY);
  } catch {
    return null;
  }
}

export function setStoredToken(token: string): void {
  try {
    sessionStorage.setItem(TOKEN_STORAGE_KEY, token);
  } catch {
    // ignore storage quota errors
  }
}

export function clearStoredToken(): void {
  try {
    sessionStorage.removeItem(TOKEN_STORAGE_KEY);
  } catch {
    // ignore
  }
}

export class UnauthorizedError extends Error {
  constructor(message = "PIN authentication required") {
    super(message);
    this.name = "UnauthorizedError";
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const token = getStoredToken();
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(token ? { "X-OntoBI-Token": token } : {}),
    ...((init?.headers as Record<string, string>) || {}),
  };

  const res = await fetch(`${API_BASE}${path}`, {
    credentials: "same-origin",
    ...init,
    headers,
  });

  if (res.status === 401) {
    let detail = "PIN 码无效或会话已过期";
    try {
      const body = (await res.json()) as { detail?: string };
      if (body.detail) detail = body.detail;
    } catch {
      // keep default
    }
    throw new UnauthorizedError(detail);
  }

  if (!res.ok) {
    const txt = await res.text();
    throw new Error(`HTTP ${res.status}: ${txt.slice(0, 300)}`);
  }
  return (await res.json()) as T;
}

export const api = {
  authStatus: () =>
    request<{ pin_required: boolean; authenticated: boolean }>("/api/auth/status"),

  verifyPin: async (pin: string) => {
    const res = await request<{ authenticated: boolean; token: string }>(
      "/api/auth/verify-pin",
      {
        method: "POST",
        body: JSON.stringify({ pin }),
      }
    );
    if (res.token) setStoredToken(res.token);
    return res;
  },

  logout: async () => {
    clearStoredToken();
    return request<{ authenticated: boolean }>("/api/auth/logout", {
      method: "POST",
    });
  },

  health: () => request<HealthResponse>("/api/health"),

  listDomains: () => request<{ domains: DomainSummary[] }>("/api/domains"),

  getOntology: (domainId: string) =>
    request<FullOntologyResponse>(`/api/domains/${domainId}/ontology`),

  getTableSample: (domainId: string, tableName: string, limit = 5) =>
    request<{ table: string; row_count: number; sample: Record<string, unknown>[] }>(
      `/api/domains/${domainId}/tables/${tableName}/sample?limit=${limit}`
    ),

  retrieve: (domainId: string, query: string, topK = 6) =>
    request<{ domain_id: string; query: string; latency_ms: number; concepts: RetrievedConcept[] }>(
      `/api/domains/${domainId}/retrieve`,
      { method: "POST", body: JSON.stringify({ query, top_k: topK }) }
    ),

  ask: (domainId: string, question: string, abMode: boolean, sessionId: string) =>
    request<AskResponse>(`/api/domains/${domainId}/ask`, {
      method: "POST",
      body: JSON.stringify({ question, ab_mode: abMode, session_id: sessionId }),
    }),

  rootCause: (
    domainId: string,
    payload: { entity_type: string; entity_id: string; location_id?: string | null }
  ) =>
    request<RootCauseResponse>(`/api/domains/${domainId}/root-cause`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  simulateAction: (
    domainId: string,
    actionId: string,
    params: Record<string, unknown>,
    commitMock = false
  ) =>
    request<ActionSimulationResponse>(`/api/domains/${domainId}/actions/simulate`, {
      method: "POST",
      body: JSON.stringify({ action_id: actionId, params, commit_mock: commitMock }),
    }),
};
