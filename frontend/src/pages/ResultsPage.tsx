import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowDown, ArrowUp, ArrowUpDown, ClipboardList, Download, FlaskConical, Inbox, Loader2, RotateCcw, Search,
  Settings2, ShieldAlert, Siren, Building2, BookOpenCheck, ChevronRight,
} from "lucide-react";
import { useStore } from "../context/AppStore";
import { evaluate, pct, INFO_LABEL, type Evaluation, type ReviewStatus } from "../lib/evaluate";
import { CATEGORY_IDS, CATEGORY_LABELS, URGENCY_LABELS } from "../lib/constants";
import { CONFIDENCE_HELP, METHOD_HELP } from "../lib/help";
import { toExportRows } from "../lib/export";
import { api, downloadBlob, ApiError } from "../services/api";
import type { CategoryId, TaskResult } from "../types";
import { Alert, Button, Card, HelpTip, PageHeader } from "../components/ui";
import { CategoryBadge, SourceBadge, StatusBadge, UrgencyBadge } from "../components/Badges";
import TaskDetail from "../components/TaskDetail";

type SortKey = "id" | "category" | "urgency" | "confidence" | "status";
type Quick = "all" | "review" | "done" | "error";
const STATUS_ORDER: Record<ReviewStatus, number> = { error: 0, needs_review: 1, recheck: 2, normal: 3, done: 4 };

export default function ResultsPage() {
  const { results, overrides, settings, progress, retryFailed } = useStore();
  const [quick, setQuick] = useState<Quick>("all");
  const [cat, setCat] = useState<"all" | CategoryId>("all");
  const [urg, setUrg] = useState<"all" | "0" | "1" | "2" | "3" | "check">("all");
  const [status, setStatus] = useState<"all" | ReviewStatus>("all");
  const [q, setQ] = useState("");
  const [sort, setSort] = useState<{ key: SortKey; dir: 1 | -1 }>({ key: "id", dir: 1 });
  const [selected, setSelected] = useState<string | null>(null);
  const [exporting, setExporting] = useState(false);
  const [exportError, setExportError] = useState<string | null>(null);

  const rows = useMemo(() => results.map((r) => ({ r, e: evaluate(r, overrides[r.id], settings) })), [results, overrides, settings]);

  const stats = useMemo(() => ({
    total: rows.length,
    dept: rows.filter(({ e }) => e.category?.id === "dept_admin").length,
    researchCourse: rows.filter(({ e }) => e.category?.id === "research_admin" || e.category?.id === "course_admin").length,
    urgent: rows.filter(({ e }) => e.isUrgent).length,
    review: rows.filter(({ e }) => e.needsHumanReview && e.status !== "done").length,
  }), [rows]);

  const filtered = useMemo(() => {
    const needle = q.trim().toLowerCase();
    const list = rows.filter(({ r, e }) => {
      if (quick === "review" && !(e.needsHumanReview && e.status !== "done")) return false;
      if (quick === "done" && e.status !== "done") return false;
      if (quick === "error" && r.status !== "error") return false;
      if (cat !== "all" && e.category?.id !== cat) return false;
      if (urg === "check" && !e.urgency?.needsCheck) return false;
      if (urg !== "all" && urg !== "check" && (e.urgency?.level !== Number(urg) || e.urgency?.needsCheck)) return false;
      if (status !== "all" && e.status !== status) return false;
      if (needle && !(`${r.id} ${r.text}`.toLowerCase().includes(needle))) return false;
      return true;
    });
    const val = ({ r, e }: { r: TaskResult; e: Evaluation }): string | number => {
      switch (sort.key) {
        case "id": return r.id;
        case "category": return e.category?.label ?? "힣";
        case "urgency": return e.urgency ? e.urgency.level + (e.urgency.fromHuman ? 0 : e.urgency.score / 10) : -1;
        case "confidence": return e.overallConfidence ?? -1;
        case "status": return STATUS_ORDER[e.status];
      }
    };
    return [...list].sort((a, b) => {
      const va = val(a), vb = val(b);
      const c = typeof va === "number" && typeof vb === "number" ? va - vb : String(va).localeCompare(String(vb), "ko", { numeric: true });
      return c * sort.dir;
    });
  }, [rows, quick, cat, urg, status, q, sort]);

  const failed = results.filter((r) => r.status === "error").length;
  const hasMock = results.some((r) => r.source === "mock");
  const running = !!progress?.running;

  async function exportCsv() {
    setExporting(true); setExportError(null);
    try {
      const blob = await api.exportCsv(toExportRows(results, overrides, settings));
      const stamp = new Date().toISOString().slice(0, 16).replace(/[-:T]/g, "");
      downloadBlob(blob, `행정업무_분석결과_${stamp}.csv`);
    } catch (e) {
      setExportError((e as ApiError).message);
    } finally {
      setExporting(false);
    }
  }

  const toggleSort = (key: SortKey) => setSort((s) => (s.key === key ? { key, dir: (s.dir * -1) as 1 | -1 } : { key, dir: 1 }));
  const SortIcon = ({ k }: { k: SortKey }) => sort.key !== k ? <ArrowUpDown className="h-3.5 w-3.5 opacity-40" /> : sort.dir === 1 ? <ArrowUp className="h-3.5 w-3.5" /> : <ArrowDown className="h-3.5 w-3.5" />;
  const th = (k: SortKey, label: string, extra?: React.ReactNode) => (
    <th scope="col" className="px-3 py-3 font-semibold" aria-sort={sort.key === k ? (sort.dir === 1 ? "ascending" : "descending") : "none"}>
      <span className="inline-flex items-center gap-1">
        <button className="inline-flex items-center gap-1 hover:text-blue" onClick={() => toggleSort(k)}>{label}<SortIcon k={k} /></button>
        {extra}
      </span>
    </th>
  );

  if (!results.length)
    return (
      <div className="mx-auto max-w-3xl px-4 py-20 text-center sm:px-6">
        {running ? <Loader2 className="mx-auto h-12 w-12 animate-spin text-blue" /> : <Inbox className="mx-auto h-12 w-12 text-muted" />}
        <h1 className="mt-4 text-2xl font-bold text-navy">{running ? "분석 중입니다…" : "아직 분석 결과가 없습니다."}</h1>
        <p className="mt-2 text-muted">AI 업무 분석 화면에서 업무를 입력하거나 CSV 파일을 올린 뒤 분석을 실행해 주세요.<br />분석 결과는 이 브라우저 화면에만 잠시 보관되며, 새로고침하면 사라집니다.</p>
        <Link to="/analyze" className="mt-6 inline-flex items-center gap-2 rounded-xl bg-navy px-5 py-3 font-semibold text-white hover:bg-navy-700">AI 업무 분석하러 가기 <ChevronRight className="h-4 w-4" /></Link>
      </div>
    );

  const STAT_CARDS = [
    { label: "전체 업무", value: stats.total, icon: ClipboardList, tone: "text-navy bg-navy/8" },
    { label: "학과 행정", value: stats.dept, icon: Building2, tone: "text-blue bg-blue-50" },
    { label: "연구·수업 행정", value: stats.researchCourse, icon: BookOpenCheck, tone: "text-violet-700 bg-violet-50" },
    { label: "긴급 검토 필요", value: stats.urgent, icon: Siren, tone: "text-rose-700 bg-rose-50", onClick: () => { setUrg("3"); setQuick("all"); } },
    { label: "사람 검토 필요", value: stats.review, icon: ShieldAlert, tone: "text-amber-800 bg-gold-50", onClick: () => setQuick("review") },
  ];

  return (
    <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6">
      <PageHeader eyebrow="분석 결과" title="AI 분석 결과와 검토"
        desc="AI가 판단한 결과와 신뢰도를 확인하고, 필요한 업무는 직접 검토·수정하세요. 결과는 새로고침하면 사라지므로 필요하면 CSV로 저장해 주세요.">
        <Link to="/settings" className="inline-flex items-center gap-2 rounded-xl bg-white px-4 py-2.5 text-[15px] font-semibold text-navy ring-1 ring-inset ring-navy/20 hover:bg-blue-50"><Settings2 className="h-4 w-4" />검토 기준 설정</Link>
        <Button onClick={exportCsv} disabled={exporting}>{exporting ? <Loader2 className="h-4 w-4 animate-spin" /> : <Download className="h-4 w-4" />}CSV 다운로드</Button>
      </PageHeader>

      <div className="space-y-3">
        {hasMock && (
          <Alert tone="warn" icon={<FlaskConical className="h-5 w-5" />} title="‘모의 결과’가 포함되어 있습니다.">
            모의 결과는 API 키 없이 화면을 체험하기 위한 키워드 규칙 결과이며, 실제 Gemini Decisions API의 판단이 아닙니다.
          </Alert>
        )}
        {failed > 0 && (
          <Alert tone="error" title={`일부 업무를 분석하지 못했습니다 (${failed}건).`}>
            이미 성공한 결과는 그대로 유지됩니다. 실패한 업무만 다시 시도할 수 있습니다.
            <div className="mt-2"><Button size="sm" variant="secondary" onClick={retryFailed} disabled={running}>{running ? <Loader2 className="h-4 w-4 animate-spin" /> : <RotateCcw className="h-4 w-4" />}실패한 업무만 다시 시도</Button></div>
          </Alert>
        )}
        {exportError && <Alert tone="error">{exportError}</Alert>}
      </div>

      <div className="mt-6 grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5">
        {STAT_CARDS.map(({ label, value, icon: Icon, tone, onClick }) => {
          const inner = (
            <>
              <span className={`grid h-10 w-10 place-items-center rounded-xl ${tone}`}><Icon className="h-5 w-5" /></span>
              <p className="mt-3 text-sm font-medium text-muted">{label}</p>
              <p className="mt-0.5 text-3xl font-bold text-navy tabular">{value}<span className="ml-0.5 text-base font-semibold text-muted">건</span></p>
            </>
          );
          return onClick ? (
            <button key={label} onClick={onClick} className="rounded-2xl bg-white p-4 text-left ring-1 ring-line transition hover:ring-blue/40 last:col-span-2 sm:last:col-span-1">{inner}</button>
          ) : <Card key={label} className="p-4">{inner}</Card>;
        })}
      </div>
      <p className="mt-2 text-xs text-muted">긴급 검토 필요: 최종 시급성이 3단계이고 기한·영향 근거가 확인된 업무 · 사람 검토 필요: 검토가 아직 끝나지 않은 업무</p>

      {/* 세 판단 방식의 역할 */}
      <Card className="mt-6 grid gap-0 divide-y divide-line sm:grid-cols-3 sm:divide-x sm:divide-y-0">
        {(["noul", "choice", "score"] as const).map((m) => (
          <div key={m} className="p-4">
            <p className="flex items-center gap-1.5 text-sm font-bold text-navy">
              <span className="rounded-md bg-navy px-1.5 py-0.5 font-mono text-xs text-gold">{m}</span>{METHOD_HELP[m].title}
              <HelpTip title={`${m} — ${METHOD_HELP[m].title}`}>{METHOD_HELP[m].body}</HelpTip>
            </p>
            <p className="mt-1 text-sm leading-relaxed text-muted">{METHOD_HELP[m].usedFor}</p>
          </div>
        ))}
      </Card>

      {/* 필터 */}
      <div className="mt-8 flex flex-wrap gap-1 rounded-xl bg-navy/5 p-1" role="tablist" aria-label="빠른 보기">
        {([
          ["all", `전체 ${rows.length}`],
          ["review", `검토 필요 목록 ${stats.review}`],
          ["done", `검토 완료 ${rows.filter(({ e }) => e.status === "done").length}`],
          ["error", `분석 실패 ${failed}`],
        ] as [Quick, string][]).map(([k, label]) => (
          <button key={k} role="tab" aria-selected={quick === k} onClick={() => setQuick(k)}
            className={`rounded-lg px-3 py-2 text-sm font-semibold ${quick === k ? "bg-white text-navy shadow-sm ring-1 ring-line" : "text-muted hover:text-navy"}`}>{label}</button>
        ))}
      </div>

      <div className="mt-3 grid gap-2 sm:grid-cols-2 lg:grid-cols-[1.5fr_1fr_1fr_1fr]">
        <label className="relative">
          <span className="sr-only">업무 검색</span>
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted" />
          <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="업무 내용 또는 ID 검색" className="w-full rounded-xl border border-line bg-white py-2.5 pl-9 pr-3 text-sm focus:border-blue focus:outline-none" />
        </label>
        <Select label="업무 유형" value={cat} onChange={(v) => setCat(v as typeof cat)} options={[["all", "업무 유형: 전체"], ...CATEGORY_IDS.map((c) => [c, CATEGORY_LABELS[c]] as [string, string])]} />
        <Select label="시급성" value={urg} onChange={(v) => setUrg(v as typeof urg)} options={[["all", "시급성: 전체"], ...URGENCY_LABELS.map((l, i) => [String(i), `${i}단계 · ${l}`] as [string, string]), ["check", "추가 확인 필요"]]} />
        <Select label="검토 상태" value={status} onChange={(v) => setStatus(v as typeof status)} options={[["all", "검토 상태: 전체"], ["needs_review", "사람 검토 필요"], ["recheck", "재확인 권장"], ["normal", "일반 검토"], ["done", "검토 완료"], ["error", "분석 실패"]]} />
      </div>

      <p className="mt-3 text-sm text-muted">{filtered.length}건 표시 · 행을 누르면 후보별 확률과 판단 기준을 보고, 직접 수정할 수 있습니다.</p>

      {/* 데스크톱 표 */}
      <Card className="mt-2 hidden overflow-hidden lg:block">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-ivory text-left text-navy">
              <tr>
                {th("id", "ID")}
                <th scope="col" className="px-3 py-3 font-semibold">업무 내용</th>
                {th("category", "업무 유형", <HelpTip title="choice — 업무 유형">{METHOD_HELP.choice.body}</HelpTip>)}
                <th scope="col" className="px-3 py-3 font-semibold"><span className="inline-flex items-center gap-1">정보 충분<HelpTip title="noul — 정보 충분 여부">{METHOD_HELP.noul.body}</HelpTip></span></th>
                {th("urgency", "시급성", <HelpTip title="score — 시급성">{METHOD_HELP.score.body}</HelpTip>)}
                {th("confidence", "신뢰도", <HelpTip title="신뢰도란?">{CONFIDENCE_HELP}</HelpTip>)}
                {th("status", "검토 상태")}
              </tr>
            </thead>
            <tbody className="divide-y divide-line">
              {filtered.map(({ r, e }) => (
                <tr key={r.id} onClick={() => setSelected(r.id)} tabIndex={0} onKeyDown={(ev) => ev.key === "Enter" && setSelected(r.id)}
                  className="cursor-pointer align-top hover:bg-blue-50/50 focus:bg-blue-50/70 focus:outline-none">
                  <td className="whitespace-nowrap px-3 py-3 font-mono text-xs text-muted">{r.id}{r.source === "mock" && <div className="mt-1"><SourceBadge source="mock" /></div>}</td>
                  <td className="max-w-md px-3 py-3 leading-relaxed text-ink">{r.text}</td>
                  {e.ok ? (
                    <>
                      <td className="px-3 py-3"><CategoryBadge id={e.category!.id} edited={e.category!.fromHuman} /></td>
                      <td className="px-3 py-3 whitespace-nowrap">
                        <span className={e.info!.verdict === "yes" ? "text-emerald-700" : e.info!.verdict === "no" ? "text-rose-700" : "text-amber-800"}>{INFO_LABEL[e.info!.verdict]}</span>
                        <span className="ml-1 text-xs text-muted tabular">({pct(e.info!.probability)})</span>
                      </td>
                      <td className="px-3 py-3">
                        <UrgencyBadge level={e.urgency!.level} label={e.urgency!.label} needsCheck={e.urgency!.needsCheck} edited={e.urgency!.fromHuman} />
                        <div className="mt-1 text-xs text-muted tabular">AI 점수 {e.urgency!.score.toFixed(2)} / 3</div>
                      </td>
                      <td className="px-3 py-3 tabular"><ConfidenceCell value={e.overallConfidence!} /></td>
                    </>
                  ) : (
                    <td colSpan={4} className="px-3 py-3 text-rose-700">{r.error?.message ?? "분석하지 못했습니다."}</td>
                  )}
                  <td className="px-3 py-3"><StatusBadge status={e.status} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {!filtered.length && <p className="p-8 text-center text-muted">조건에 맞는 업무가 없습니다.</p>}
      </Card>

      {/* 모바일 카드 목록 */}
      <div className="mt-2 space-y-3 lg:hidden">
        <div className="flex flex-wrap gap-2 text-sm">
          <span className="text-muted">정렬:</span>
          {([["id", "ID"], ["urgency", "시급성"], ["confidence", "신뢰도"], ["status", "검토 상태"]] as [SortKey, string][]).map(([k, l]) => (
            <button key={k} onClick={() => toggleSort(k)} className={`inline-flex items-center gap-1 rounded-lg px-2 py-1 ${sort.key === k ? "bg-navy text-white" : "bg-white ring-1 ring-line"}`}>{l}<SortIcon k={k} /></button>
          ))}
        </div>
        {filtered.map(({ r, e }) => (
          <button key={r.id} onClick={() => setSelected(r.id)} className="block w-full rounded-2xl bg-white p-4 text-left ring-1 ring-line">
            <div className="flex items-center justify-between gap-2">
              <span className="font-mono text-xs text-muted">{r.id}</span>
              <span className="flex gap-1">{r.source === "mock" && <SourceBadge source="mock" />}<StatusBadge status={e.status} /></span>
            </div>
            <p className="mt-2 leading-relaxed">{r.text}</p>
            {e.ok ? (
              <div className="mt-3 flex flex-wrap items-center gap-2 text-xs">
                <CategoryBadge id={e.category!.id} edited={e.category!.fromHuman} />
                <UrgencyBadge level={e.urgency!.level} label={e.urgency!.label} needsCheck={e.urgency!.needsCheck} edited={e.urgency!.fromHuman} />
                <span className="text-muted">정보 충분 {INFO_LABEL[e.info!.verdict]} · 신뢰도 {pct(e.overallConfidence)}</span>
              </div>
            ) : <p className="mt-2 text-sm text-rose-700">{r.error?.message}</p>}
          </button>
        ))}
        {!filtered.length && <p className="p-8 text-center text-muted">조건에 맞는 업무가 없습니다.</p>}
      </div>

      <p className="mt-6 text-xs leading-relaxed text-muted">
        신뢰도 기준(일반 검토 {pct(settings.highThreshold)} 이상 · 재확인 권장 {pct(settings.lowThreshold)}~{pct(settings.highThreshold)} · 사람 검토 필요 {pct(settings.lowThreshold)} 미만)은 이 앱의 초기 운영 기준이며,
        실제 데이터로 검증된 정확도 기준이 아닙니다. <Link to="/settings" className="font-semibold text-blue underline">기준 변경하기</Link>
      </p>

      {selected && <TaskDetail id={selected} onClose={() => setSelected(null)} />}
    </div>
  );
}

function ConfidenceCell({ value }: { value: number }) {
  const { settings } = useStore();
  const tone = value >= settings.highThreshold ? "bg-blue" : value >= settings.lowThreshold ? "bg-gold" : "bg-rose-500";
  return (
    <div className="w-24">
      <span className="font-semibold text-navy">{pct(value)}</span>
      <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-navy/10"><div className={`h-full rounded-full ${tone}`} style={{ width: `${value * 100}%` }} /></div>
    </div>
  );
}

function Select({ label, value, onChange, options }: { label: string; value: string; onChange: (v: string) => void; options: [string, string][] }) {
  return (
    <label>
      <select aria-label={label} value={value} onChange={(e) => onChange(e.target.value)} className="w-full rounded-xl border border-line bg-white px-3 py-2.5 text-sm focus:border-blue focus:outline-none">
        {options.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
      </select>
    </label>
  );
}
