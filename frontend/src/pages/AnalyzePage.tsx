import { useMemo, useRef, useState, type DragEvent } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight, CalendarDays, CheckCircle2, ClipboardPaste, Download, Eraser, FileSpreadsheet, FlaskConical, Info, ListPlus, Loader2,
  PencilLine, Plus, RotateCcw, ShieldAlert, Sparkles, Square, Trash2, Upload, XCircle,
} from "lucide-react";
import { useStore } from "../context/AppStore";
import { api, ApiError } from "../services/api";
import { SAMPLE_TASKS } from "../lib/constants";
import { splitTaskLines } from "../lib/lines";
import type { CsvParseResponse, Source, TaskInput } from "../types";
import StatusBanner from "../components/StatusBanner";
import ColumnPicker from "../components/ColumnPicker";
import { todayIso } from "../context/AppStore";
import { Alert, Button, Card, PageHeader } from "../components/ui";

type Tab = "direct" | "csv" | "sample";
const EXAMPLE = "다음 주 수요일까지 학과 회의 자료를 제출해야 합니다. 아직 연구실별 자료가 모두 취합되지 않았습니다.";

export default function AnalyzePage() {
  const { health, results, progress, runAnalysis, retryFailed, cancel, privacyAcknowledged, setPrivacyAcknowledged, referenceDate, setReferenceDate } = useStore();
  const [tab, setTab] = useState<Tab>("direct");
  const [drafts, setDrafts] = useState<string[]>([""]);
  const [csvTasks, setCsvTasks] = useState<TaskInput[] | null>(null);
  const [csvInfo, setCsvInfo] = useState<{ name: string; encoding: string; warnings: string[] } | null>(null);
  const [csvError, setCsvError] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);
  const [dragging, setDragging] = useState(false);
  const [append, setAppend] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);
  const [pasteOpen, setPasteOpen] = useState(false);
  const [pasteText, setPasteText] = useState("");
  const [csvFile, setCsvFile] = useState<File | null>(null);
  const [columnChoice, setColumnChoice] = useState<CsvParseResponse | null>(null);
  const fileRef = useRef<HTMLInputElement>(null);

  const maxLen = health?.max_task_length ?? 2000;
  const maxTasks = health?.max_tasks_per_upload ?? 100;
  const running = !!progress?.running;
  const failedCount = results.filter((r) => r.status === "error").length;

  const tasks: TaskInput[] = useMemo(() => {
    if (tab === "direct")
      return drafts.map((t) => t.trim()).filter(Boolean).map((text, i) => ({ id: `M${String(i + 1).padStart(3, "0")}`, text }));
    if (tab === "csv") return csvTasks ?? [];
    return SAMPLE_TASKS;
  }, [tab, drafts, csvTasks]);

  async function handleFile(file: File | undefined) {
    if (!file) return;
    setCsvError(null); setCsvTasks(null); setCsvInfo(null); setColumnChoice(null); setCsvFile(null);
    if (!file.name.toLowerCase().endsWith(".csv")) { setCsvError("CSV 파일(.csv)만 올릴 수 있습니다. 엑셀 파일은 'CSV UTF-8'로 저장한 뒤 올려 주세요."); return; }
    if (file.size === 0) { setCsvError("빈 파일입니다. 업무 내용이 들어 있는 CSV 파일을 올려 주세요."); return; }
    if (health && file.size > health.max_upload_bytes) { setCsvError(`파일이 너무 큽니다. ${Math.floor(health.max_upload_bytes / 1024)}KB 이하의 파일을 올려 주세요.`); return; }
    setUploading(true);
    try {
      const r = await api.parseCsv(file);
      if (r.needs_column_choice) { setCsvFile(file); setColumnChoice(r); return; }
      setCsvTasks(r.tasks);
      setCsvInfo({ name: file.name, encoding: r.encoding, warnings: r.warnings });
    } catch (e) {
      setCsvError((e as ApiError).message);
    } finally {
      setUploading(false);
      if (fileRef.current) fileRef.current.value = "";
    }
  }

  async function loadWithColumns(columns: string[]) {
    if (!csvFile) return;
    setUploading(true); setCsvError(null);
    try {
      const r = await api.parseCsv(csvFile, columns);
      setCsvTasks(r.tasks);
      setCsvInfo({ name: csvFile.name, encoding: r.encoding, warnings: r.warnings });
      setColumnChoice(null);
    } catch (e) {
      setCsvError((e as ApiError).message);
    } finally {
      setUploading(false);
    }
  }

  function applyPaste() {
    const lines = splitTaskLines(pasteText).slice(0, maxTasks);
    if (!lines.length) return;
    setDrafts((p) => [...p.filter((d) => d.trim()), ...lines].slice(0, maxTasks));
    setPasteText(""); setPasteOpen(false);
  }

  function onDrop(e: DragEvent) {
    e.preventDefault(); setDragging(false);
    handleFile(e.dataTransfer.files?.[0]);
  }

  async function start(mode: Source) {
    setFormError(null);
    if (!tasks.length) { setFormError("분석할 업무를 한 건 이상 입력해 주세요."); return; }
    if (tasks.length > maxTasks) { setFormError(`한 번에 최대 ${maxTasks}건까지 분석할 수 있습니다.`); return; }
    const tooLong = tasks.find((t) => t.text.length > maxLen);
    if (tooLong) { setFormError(`업무 내용은 ${maxLen.toLocaleString()}자 이하로 입력해 주세요.`); return; }
    if (!privacyAcknowledged) { setFormError("개인정보 주의 안내를 확인하고 체크해 주세요."); return; }

    let list = tasks;
    if (append) {
      // 기존 결과와 ID가 겹치지 않도록 조정
      const used = new Set(results.map((r) => r.id));
      list = tasks.map((t) => {
        let id = t.id, n = 2;
        while (used.has(id)) id = `${t.id}-${n++}`;
        used.add(id);
        return { ...t, id };
      });
    }
    await runAnalysis(list, mode, { replace: !append });
  }

  const canGemini = !!health?.api_key_configured;
  const canMock = !!health?.demo_mode_enabled;
  const pctDone = progress ? Math.round((progress.done / Math.max(1, progress.total)) * 100) : 0;

  const tabBtn = (t: Tab, label: string, Icon: typeof PencilLine) => (
    <button
      role="tab" aria-selected={tab === t} onClick={() => setTab(t)}
      className={`flex flex-1 items-center justify-center gap-2 rounded-lg px-3 py-2.5 text-sm font-semibold transition-colors sm:text-[15px] ${tab === t ? "bg-white text-navy shadow-sm ring-1 ring-line" : "text-muted hover:text-navy"}`}
    >
      <Icon className="h-4 w-4" />{label}
    </button>
  );

  return (
    <div className="mx-auto max-w-5xl px-4 py-10 sm:px-6">
      <PageHeader eyebrow="AI 업무 분석" title="분석할 행정업무를 입력해 주세요."
        desc="학과 회의, 연구비 처리, 강의계획서 제출, 학생 문의 등 다양한 행정업무 내용을 입력할 수 있습니다.">
        <Link to="/learn#methods" className="inline-flex items-center gap-1.5 text-sm font-semibold text-blue hover:text-navy">
          <Info className="h-4 w-4" /> 이 AI는 어떻게 판단하나요?
        </Link>
      </PageHeader>

      <div className="mb-6"><StatusBanner /></div>

      <div role="tablist" aria-label="입력 방식" className="mb-5 flex gap-1 rounded-xl bg-navy/5 p-1">
        {tabBtn("direct", "직접 입력", PencilLine)}
        {tabBtn("csv", "CSV 업로드", FileSpreadsheet)}
        {tabBtn("sample", "예시 데이터", ListPlus)}
      </div>

      {tab === "direct" && (
        <Card className="p-5 sm:p-6">
          <div className="space-y-4">
            {drafts.map((d, i) => (
              <div key={i}>
                <div className="mb-1.5 flex items-center justify-between">
                  <label htmlFor={`task-${i}`} className="text-sm font-semibold text-navy">업무 {i + 1}</label>
                  <span className={`text-xs tabular ${d.length > maxLen ? "text-rose-600" : "text-muted"}`}>{d.length.toLocaleString()} / {maxLen.toLocaleString()}자</span>
                </div>
                <textarea
                  id={`task-${i}`} value={d} rows={3} disabled={running}
                  onChange={(e) => setDrafts((p) => p.map((x, j) => (j === i ? e.target.value : x)))}
                  placeholder={`예: ${EXAMPLE}`}
                  className="w-full resize-y rounded-xl border border-line bg-ivory/50 px-4 py-3 leading-relaxed placeholder:text-muted/70 focus:border-blue focus:bg-white focus:outline-none"
                />
                <div className="mt-1.5 flex justify-end gap-1">
                  {d && <Button size="sm" variant="ghost" onClick={() => setDrafts((p) => p.map((x, j) => (j === i ? "" : x)))}><Eraser className="h-4 w-4" />입력 내용 삭제</Button>}
                  {drafts.length > 1 && <Button size="sm" variant="ghost" onClick={() => setDrafts((p) => p.filter((_, j) => j !== i))}><Trash2 className="h-4 w-4" />이 업무 빼기</Button>}
                </div>
              </div>
            ))}
          </div>
          <div className="mt-2 flex flex-wrap gap-2 border-t border-line pt-4">
            <Button variant="secondary" size="sm" disabled={drafts.length >= maxTasks || running} onClick={() => setDrafts((p) => [...p, ""])}><Plus className="h-4 w-4" />다른 업무 추가</Button>
            <Button variant="secondary" size="sm" disabled={running} onClick={() => setDrafts((p) => (p.length === 1 && !p[0] ? [EXAMPLE] : [...p, EXAMPLE]))}><Sparkles className="h-4 w-4" />예시 업무 불러오기</Button>
            <Button variant="secondary" size="sm" disabled={running} onClick={() => setPasteOpen((v) => !v)} aria-expanded={pasteOpen}><ClipboardPaste className="h-4 w-4" />여러 줄 한꺼번에 붙여넣기</Button>
          </div>
          {pasteOpen && (
            <div className="mt-4 rounded-xl bg-ivory p-4 ring-1 ring-line">
              <label htmlFor="paste-lines" className="text-sm font-semibold text-navy">메모·회의록·메신저에서 복사한 내용을 붙여 넣으세요</label>
              <p className="mt-0.5 text-xs text-muted">한 줄이 업무 하나가 됩니다. 줄 앞의 ‘-’, ‘•’, ‘1.’ 같은 기호는 알아서 지웁니다. 사람 이름·연락처는 붙여 넣기 전에 지워 주세요.</p>
              <textarea id="paste-lines" rows={6} value={pasteText} onChange={(e) => setPasteText(e.target.value)}
                placeholder={"- 연구재단 중간보고서 수요일 마감\n- 302호 프로젝터 또 안 됨\n- 학과 송년회 참석 여부 회신"}
                className="mt-2 w-full resize-y rounded-xl border border-line bg-white px-3 py-2 text-sm leading-relaxed focus:border-blue focus:outline-none" />
              <div className="mt-2 flex items-center gap-2">
                <Button size="sm" onClick={applyPaste} disabled={!splitTaskLines(pasteText).length}>업무 {splitTaskLines(pasteText).length}건으로 나누기</Button>
                <Button size="sm" variant="ghost" onClick={() => { setPasteOpen(false); setPasteText(""); }}>닫기</Button>
              </div>
            </div>
          )}
        </Card>
      )}

      {tab === "csv" && (
        <Card className="p-5 sm:p-6">
          <div
            onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
            onDragLeave={() => setDragging(false)}
            onDrop={onDrop}
            className={`flex flex-col items-center justify-center rounded-2xl border-2 border-dashed px-6 py-10 text-center transition-colors ${dragging ? "border-blue bg-blue-50" : "border-line bg-ivory/60"}`}
          >
            {uploading ? <Loader2 className="h-10 w-10 animate-spin text-blue" /> : <Upload className="h-10 w-10 text-blue" />}
            <p className="mt-3 font-semibold text-navy">CSV 파일을 이곳에 끌어다 놓으세요</p>
            <p className="mt-1 text-sm text-muted">또는 아래 버튼으로 파일을 선택하세요 · 최대 {maxTasks}건 · ‘업무 내용’ 열이 없으면 쓸 열을 고를 수 있어요</p>
            <p className="mt-1 text-xs text-muted">메일함·LMS 게시판·공문 목록을 내려받은 CSV도 그대로 올릴 수 있습니다. 엑셀(.xlsx)은 ‘CSV UTF-8’로 저장해 주세요.</p>
            <input ref={fileRef} type="file" accept=".csv,text/csv" className="hidden" onChange={(e) => handleFile(e.target.files?.[0])} />
            <div className="mt-4 flex flex-wrap justify-center gap-2">
              <Button onClick={() => fileRef.current?.click()} disabled={uploading || running}><FileSpreadsheet className="h-4 w-4" />CSV 파일 선택</Button>
              <a href={api.sampleCsvUrl} download className="inline-flex items-center gap-2 rounded-xl bg-white px-4 py-2.5 text-[15px] font-semibold text-navy ring-1 ring-inset ring-navy/20 hover:bg-blue-50">
                <Download className="h-4 w-4" />CSV 예시 파일 다운로드
              </a>
            </div>
          </div>

          <div className="mt-4 overflow-x-auto rounded-xl ring-1 ring-line">
            <table className="w-full text-sm">
              <caption className="bg-ivory px-3 py-2 text-left text-xs font-semibold text-muted">CSV 형식 예시 (첫 줄은 머리글, ID는 없으면 자동 생성)</caption>
              <thead className="bg-navy/5 text-left text-navy"><tr><th className="px-3 py-2">ID</th><th className="px-3 py-2">업무 내용</th></tr></thead>
              <tbody className="divide-y divide-line">
                <tr><td className="px-3 py-2">001</td><td className="px-3 py-2">학과 회의 자료 제출 요청</td></tr>
                <tr><td className="px-3 py-2">002</td><td className="px-3 py-2">연구비 증빙자료 확인 요청</td></tr>
                <tr><td className="px-3 py-2">003</td><td className="px-3 py-2">강의실 프로젝터 고장 신고</td></tr>
              </tbody>
            </table>
          </div>

          {csvError && <div className="mt-4"><Alert tone="error" icon={<XCircle className="h-5 w-5" />} title="파일을 읽지 못했습니다.">{csvError}</Alert></div>}
          {columnChoice && csvFile && (
            <ColumnPicker fileName={csvFile.name} info={columnChoice} busy={uploading}
              onConfirm={loadWithColumns} onCancel={() => { setColumnChoice(null); setCsvFile(null); }} />
          )}
          {csvInfo && csvTasks && (
            <div className="mt-5">
              <Alert tone="success" icon={<CheckCircle2 className="h-5 w-5" />} title={`${csvInfo.name} — ${csvTasks.length}건을 불러왔습니다.`}>
                인코딩: {csvInfo.encoding}
                {csvInfo.warnings.map((w) => <p key={w}>· {w}</p>)}
              </Alert>
              <TaskPreview tasks={csvTasks} />
              <Button size="sm" variant="ghost" className="mt-2" onClick={() => { setCsvTasks(null); setCsvInfo(null); }}><Trash2 className="h-4 w-4" />업로드 취소</Button>
            </div>
          )}
        </Card>
      )}

      {tab === "sample" && (
        <Card className="p-5 sm:p-6">
          <Alert tone="warn" icon={<FlaskConical className="h-5 w-5" />} title="실습용 가상 데이터입니다.">
            실제 인물·학생·기관의 정보가 아닙니다. 다양한 업무 유형과 시급성, 모호한 요청(010번)이 섞여 있습니다.
          </Alert>
          <TaskPreview tasks={SAMPLE_TASKS} />
        </Card>
      )}

      {/* 개인정보 안내 + 실행 */}
      <Card className="mt-6 p-5 sm:p-6">
        <div className="flex gap-3 rounded-xl bg-gold-50 p-4 text-sm leading-relaxed text-[#5b4410] ring-1 ring-gold/40">
          <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0" />
          <div>
            <p className="font-semibold">분석 전에 꼭 확인해 주세요</p>
            <ul className="mt-1 list-disc space-y-0.5 pl-4">
              <li>입력한 업무 내용은 분석을 위해 <b>Google Gemini API(외부 서버)로 전송</b>됩니다.</li>
              <li>이 앱 서버는 내용을 저장하지 않지만, 그것만으로 개인정보가 완전히 보호되는 것은 아닙니다.</li>
              <li>실제 학생 이름·학번·연락처·성적, 비공개 연구자료는 입력하지 말고, 필요하면 먼저 익명화해 주세요.</li>
              <li>AI의 민감정보 판단은 참고용이며, 개인정보를 완벽하게 찾아내는 보안 장치가 아닙니다.</li>
            </ul>
            <label className="mt-3 flex cursor-pointer items-start gap-2 font-semibold">
              <input type="checkbox" className="mt-1 h-4 w-4 accent-navy" checked={privacyAcknowledged} onChange={(e) => setPrivacyAcknowledged(e.target.checked)} />
              실제 개인정보나 비공개 자료가 포함되지 않았음을 확인했습니다.
            </label>
          </div>
        </div>

        <div className="mt-4 flex flex-col gap-2 rounded-xl bg-white p-4 ring-1 ring-line sm:flex-row sm:items-center">
          <label htmlFor="ref-date" className="flex items-center gap-2 text-sm font-semibold text-navy"><CalendarDays className="h-4 w-4 text-blue" />기준일(오늘 날짜)</label>
          <input id="ref-date" type="date" value={referenceDate} onChange={(e) => setReferenceDate(e.target.value)} disabled={running}
            className="rounded-lg border border-line bg-white px-3 py-1.5 text-sm" />
          {referenceDate !== todayIso() && <button type="button" className="text-xs font-semibold text-blue underline" onClick={() => setReferenceDate(todayIso())}>오늘로</button>}
          <p className="text-xs leading-relaxed text-muted sm:ml-2">‘12월 2일까지’처럼 날짜가 적힌 업무는 AI가 오늘이 며칠인지 알아야 시급성을 판단할 수 있어요. 이 날짜를 함께 보냅니다.</p>
        </div>

        {results.length > 0 && !running && (
          <label className="mt-4 flex items-center gap-2 text-sm text-ink">
            <input type="checkbox" className="h-4 w-4 accent-navy" checked={append} onChange={(e) => setAppend(e.target.checked)} />
            기존 분석 결과({results.length}건)에 이어서 추가하기 <span className="text-muted">(체크하지 않으면 기존 결과를 새 결과로 바꿉니다)</span>
          </label>
        )}

        {formError && <div className="mt-4"><Alert tone="error">{formError}</Alert></div>}

        <div className="mt-5 flex flex-col gap-3 sm:flex-row sm:items-center">
          {running ? (
            <Button variant="danger" onClick={cancel}><Square className="h-4 w-4" />분석 중지</Button>
          ) : (
            <>
              <Button size="lg" onClick={() => start("gemini")} disabled={!canGemini || !tasks.length} title={!canGemini ? "서버에 API 키가 설정되어야 합니다" : undefined}>
                <Sparkles className="h-5 w-5" />AI로 업무 분석하기 {tasks.length > 0 && <span className="rounded-md bg-white/15 px-1.5 text-sm tabular">{tasks.length}건</span>}
              </Button>
              {canMock && (
                <Button size="lg" variant="secondary" onClick={() => start("mock")} disabled={!tasks.length}>
                  <FlaskConical className="h-5 w-5" />모의 분석으로 체험하기
                </Button>
              )}
            </>
          )}
          <Link to="/learn#methods" className="text-sm font-semibold text-blue hover:text-navy sm:ml-auto">이 AI는 어떻게 판단하나요? →</Link>
        </div>
        {canMock && !running && (
          <p className="mt-2 text-xs text-muted">모의 분석은 간단한 키워드 규칙으로 만든 연습용 결과이며 실제 AI 판단이 아닙니다. 결과에 ‘모의 결과’로 표시됩니다.</p>
        )}

        {progress && (
          <div className="mt-6 rounded-xl bg-ivory p-4 ring-1 ring-line" aria-live="polite">
            <div className="flex items-center justify-between text-sm font-semibold text-navy">
              <span className="flex items-center gap-2">
                {progress.running ? <Loader2 className="h-4 w-4 animate-spin" /> : <CheckCircle2 className="h-4 w-4 text-emerald-600" />}
                {progress.running ? "AI가 업무를 분석하고 있습니다…" : progress.cancelled ? "분석을 중지했습니다." : "분석이 끝났습니다."}
              </span>
              <span className="tabular">{progress.done} / {progress.total}건</span>
            </div>
            <div className="mt-3 h-2.5 overflow-hidden rounded-full bg-navy/10"><div className="h-full rounded-full bg-blue transition-all" style={{ width: `${pctDone}%` }} /></div>
            {!progress.running && (
              <div className="mt-4 flex flex-wrap items-center gap-2">
                <Link to="/results" className="inline-flex items-center gap-2 rounded-xl bg-navy px-4 py-2.5 text-[15px] font-semibold text-white hover:bg-navy-700">분석 결과 보기 <ArrowRight className="h-4 w-4" /></Link>
                {failedCount > 0 && (
                  <>
                    <span className="text-sm text-rose-700">일부 업무를 분석하지 못했습니다({failedCount}건). 실패한 업무만 다시 시도할 수 있습니다.</span>
                    <Button size="sm" variant="secondary" onClick={retryFailed}><RotateCcw className="h-4 w-4" />실패한 업무만 다시 시도</Button>
                  </>
                )}
              </div>
            )}
          </div>
        )}
      </Card>
    </div>
  );
}

function TaskPreview({ tasks }: { tasks: TaskInput[] }) {
  return (
    <div className="mt-4 max-h-80 overflow-auto rounded-xl ring-1 ring-line">
      <table className="w-full text-sm">
        <thead className="sticky top-0 bg-ivory text-left text-navy"><tr><th className="w-20 px-3 py-2">ID</th><th className="px-3 py-2">업무 내용 미리보기</th></tr></thead>
        <tbody className="divide-y divide-line bg-white">
          {tasks.map((t) => <tr key={t.id}><td className="px-3 py-2 font-mono text-xs text-muted">{t.id}</td><td className="px-3 py-2 leading-relaxed">{t.text}</td></tr>)}
        </tbody>
      </table>
    </div>
  );
}
