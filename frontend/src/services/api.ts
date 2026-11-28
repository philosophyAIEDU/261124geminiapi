import type { CriteriaCatalog, CsvParseResponse, Health, Source, TaskInput, TaskResult } from "../types";

const BASE = (import.meta.env.VITE_API_BASE_URL ?? "").replace(/\/$/, "");
const ACCESS_KEY = "pai.accessCode";

export class ApiError extends Error {
  constructor(message: string, public status = 0, public code = "http") {
    super(message);
  }
}

export function getAccessCode(): string {
  try { return sessionStorage.getItem(ACCESS_KEY) ?? ""; } catch { return ""; }
}
export function setAccessCode(code: string) {
  try { sessionStorage.setItem(ACCESS_KEY, code); } catch { /* 저장 불가 환경 무시 */ }
}

function friendly(status: number, detail?: string): string {
  if (detail && typeof detail === "string") return detail;
  if (status === 0) return "서버에 연결하지 못했습니다. 백엔드 서버가 실행 중인지, 인터넷 연결 상태를 확인해 주세요.";
  if (status === 413) return "보낸 데이터가 너무 큽니다. 파일 크기나 업무 건수를 줄여 주세요.";
  if (status === 429) return "요청이 너무 많습니다. 1분 정도 기다린 뒤 다시 시도해 주세요.";
  if (status >= 500) return "서버에 일시적인 문제가 발생했습니다. 잠시 후 다시 시도해 주세요.";
  return "요청을 처리하지 못했습니다. 잠시 후 다시 시도해 주세요.";
}

async function request<T>(path: string, init: RequestInit = {}, signal?: AbortSignal): Promise<T> {
  const headers = new Headers(init.headers);
  const code = getAccessCode();
  if (code) headers.set("X-Access-Code", code);
  let res: Response;
  try {
    res = await fetch(`${BASE}${path}`, { ...init, headers, signal });
  } catch (e) {
    if ((e as Error).name === "AbortError") throw e;
    throw new ApiError(friendly(0), 0, "network");
  }
  if (!res.ok) {
    let detail: string | undefined;
    try { detail = (await res.json()).detail; } catch { /* 본문 없음 */ }
    throw new ApiError(friendly(res.status, detail), res.status, res.status === 401 ? "auth" : "http");
  }
  const type = res.headers.get("content-type") ?? "";
  return (type.includes("application/json") ? res.json() : res.blob()) as Promise<T>;
}

export const api = {
  health: () => request<Health>("/api/health"),
  criteria: () => request<CriteriaCatalog>("/api/criteria"),
  analyze: (tasks: TaskInput[], mode: Source, referenceDate: string | null, signal?: AbortSignal) =>
    request<{ results: TaskResult[] }>(
      "/api/analyze",
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ tasks, mode, reference_date: referenceDate || null }),
      },
      signal,
    ),
  parseCsv: (file: File, columns?: string[]) => {
    const fd = new FormData();
    fd.append("file", file);
    if (columns?.length) fd.append("columns", JSON.stringify(columns));
    return request<CsvParseResponse>("/api/csv/parse", { method: "POST", body: fd });
  },
  exportCsv: (rows: unknown[]) =>
    request<Blob>("/api/export", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ rows }),
    }),
  sampleCsvUrl: `${BASE}/api/sample-csv`,
};

export function downloadBlob(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
