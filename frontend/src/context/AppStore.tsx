import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import type { CriteriaCatalog, Health, HumanOverride, ReviewSettings, Source, TaskInput, TaskResult } from "../types";
import { DEFAULT_SETTINGS } from "../lib/constants";
import { api, ApiError } from "../services/api";

const SETTINGS_KEY = "pai.reviewSettings";
const CHUNK = 5; // 한 번에 서버로 보내는 업무 수 (진행률 표시 단위)

export interface Progress { total: number; done: number; failed: number; running: boolean; cancelled: boolean }

interface Store {
  health: Health | null;
  healthError: string | null;
  refreshHealth: () => void;
  criteria: CriteriaCatalog | null;
  results: TaskResult[];
  overrides: Record<string, HumanOverride>;
  settings: ReviewSettings;
  setSettings: (s: ReviewSettings) => void;
  progress: Progress | null;
  runAnalysis: (tasks: TaskInput[], mode: Source, opts?: { replace?: boolean }) => Promise<void>;
  retryFailed: () => Promise<void>;
  cancel: () => void;
  updateOverride: (id: string, patch: Partial<HumanOverride>) => void;
  clearOverride: (id: string, field: keyof HumanOverride) => void;
  clearResults: () => void;
  privacyAcknowledged: boolean;
  setPrivacyAcknowledged: (v: boolean) => void;
  /** 분석 기준일(YYYY-MM-DD). 업무에 적힌 날짜까지 남은 기간을 AI가 판단할 때 씁니다. */
  referenceDate: string;
  setReferenceDate: (v: string) => void;
}

const Ctx = createContext<Store | null>(null);

function loadSettings(): ReviewSettings {
  try {
    const raw = localStorage.getItem(SETTINGS_KEY);
    if (raw) return { ...DEFAULT_SETTINGS, ...JSON.parse(raw) };
  } catch { /* 저장소 사용 불가 */ }
  return DEFAULT_SETTINGS;
}

export function todayIso(): string {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

function clientError(t: TaskInput, mode: Source, message: string, code: string): TaskResult {
  return {
    id: t.id, text: t.text, status: "error", source: mode,
    error: { code, message, retryable: code !== "auth" },
    analyzed_at: new Date().toISOString(),
  };
}

export function AppStoreProvider({ children }: { children: ReactNode }) {
  const [health, setHealth] = useState<Health | null>(null);
  const [healthError, setHealthError] = useState<string | null>(null);
  const [criteria, setCriteria] = useState<CriteriaCatalog | null>(null);
  const [results, setResults] = useState<TaskResult[]>([]);
  const [overrides, setOverrides] = useState<Record<string, HumanOverride>>({});
  const [settings, setSettingsState] = useState<ReviewSettings>(loadSettings);
  const [progress, setProgress] = useState<Progress | null>(null);
  const [privacyAcknowledged, setPrivacyAcknowledged] = useState(false);
  const [referenceDate, setReferenceDate] = useState<string>(todayIso);
  const refDateRef = useRef(referenceDate);
  refDateRef.current = referenceDate;
  const abortRef = useRef<AbortController | null>(null);
  const lastMode = useRef<Source>("gemini");

  const refreshHealth = useCallback(() => {
    api.health().then((h) => { setHealth(h); setHealthError(null); })
      .catch((e: ApiError) => setHealthError(e.message));
    api.criteria().then(setCriteria).catch(() => undefined);
  }, []);
  useEffect(refreshHealth, [refreshHealth]);

  const setSettings = useCallback((s: ReviewSettings) => {
    setSettingsState(s);
    try { localStorage.setItem(SETTINGS_KEY, JSON.stringify(s)); } catch { /* 무시 */ }
  }, []);

  const upsert = (incoming: TaskResult[]) =>
    setResults((prev) => {
      const map = new Map(prev.map((r) => [r.id, r]));
      for (const r of incoming) map.set(r.id, r);
      return Array.from(map.values());
    });

  const runAnalysis = useCallback(async (tasks: TaskInput[], mode: Source, opts?: { replace?: boolean }) => {
    if (!tasks.length) return;
    lastMode.current = mode;
    if (opts?.replace) { setResults([]); setOverrides({}); }
    const ctrl = new AbortController();
    abortRef.current = ctrl;
    let done = 0, failed = 0;
    setProgress({ total: tasks.length, done: 0, failed: 0, running: true, cancelled: false });

    // 업무를 작은 묶음으로 순차 전송 → 진행률 표시, 일부 실패 시 성공분 유지
    for (let i = 0; i < tasks.length; i += CHUNK) {
      if (ctrl.signal.aborted) break;
      const chunk = tasks.slice(i, i + CHUNK);
      let chunkResults: TaskResult[];
      try {
        chunkResults = (await api.analyze(chunk, mode, refDateRef.current, ctrl.signal)).results;
      } catch (e) {
        if ((e as Error).name === "AbortError") break;
        const err = e as ApiError;
        chunkResults = chunk.map((t) => clientError(t, mode, err.message, err.code));
      }
      upsert(chunkResults);
      done += chunkResults.length;
      failed += chunkResults.filter((r) => r.status === "error").length;
      setProgress({ total: tasks.length, done, failed, running: true, cancelled: false });
    }
    setProgress({ total: tasks.length, done, failed, running: false, cancelled: ctrl.signal.aborted });
    abortRef.current = null;
  }, []);

  const retryFailed = useCallback(async () => {
    const failedTasks = results.filter((r) => r.status === "error").map((r) => ({ id: r.id, text: r.text }));
    const mode = results.find((r) => r.status === "error")?.source ?? lastMode.current;
    await runAnalysis(failedTasks, mode);
  }, [results, runAnalysis]);

  const cancel = useCallback(() => abortRef.current?.abort(), []);

  const updateOverride = useCallback((id: string, patch: Partial<HumanOverride>) =>
    setOverrides((prev) => ({ ...prev, [id]: { ...prev[id], ...patch, updatedAt: new Date().toISOString() } })), []);

  const clearOverride = useCallback((id: string, field: keyof HumanOverride) =>
    setOverrides((prev) => {
      const next = { ...prev[id] };
      delete next[field];
      return { ...prev, [id]: next };
    }), []);

  const clearResults = useCallback(() => { setResults([]); setOverrides({}); setProgress(null); }, []);

  const value = useMemo<Store>(() => ({
    health, healthError, refreshHealth, criteria, results, overrides, settings, setSettings, progress,
    runAnalysis, retryFailed, cancel, updateOverride, clearOverride, clearResults,
    privacyAcknowledged, setPrivacyAcknowledged, referenceDate, setReferenceDate,
  }), [health, healthError, refreshHealth, criteria, results, overrides, settings, setSettings, progress,
    runAnalysis, retryFailed, cancel, updateOverride, clearOverride, clearResults, privacyAcknowledged, referenceDate]);

  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useStore(): Store {
  const v = useContext(Ctx);
  if (!v) throw new Error("AppStoreProvider missing");
  return v;
}
