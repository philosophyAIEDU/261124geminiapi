import type { ReactNode } from "react";
import { CheckCircle2, Info, RotateCcw, UserPen } from "lucide-react";
import { useStore } from "../context/AppStore";
import { evaluate, pct, BAND_LABEL, INFO_LABEL } from "../lib/evaluate";
import { CATEGORY_IDS, CATEGORY_LABELS, URGENCY_LABELS } from "../lib/constants";
import { CONFIDENCE_HELP, METHOD_HELP } from "../lib/help";
import type { CategoryId, NoulResult, QuestionType } from "../types";
import { Alert, Button, HelpTip, Modal, ProbBar } from "./ui";
import { SourceBadge, StatusBadge } from "./Badges";

export default function TaskDetail({ id, onClose }: { id: string; onClose: () => void }) {
  const { results, overrides, settings, criteria, updateOverride, clearOverride, runAnalysis, progress } = useStore();
  const r = results.find((x) => x.id === id);
  if (!r) return null;
  const o = overrides[id];
  const e = evaluate(r, o, settings);
  const a = r.answers;
  const qInfo = (qid: string) => criteria?.questions[qid];

  return (
    <Modal open onClose={onClose} wide title={<span className="flex flex-wrap items-center gap-2">업무 {r.id} 상세 <SourceBadge source={r.source} /><StatusBadge status={e.status} /></span>}>
      <p className="rounded-xl bg-white p-4 leading-relaxed ring-1 ring-line">{r.text}</p>
      {r.reference_date && <p className="mt-2 text-xs text-muted">기준일 {r.reference_date} 로 분석했습니다. (업무에 적힌 날짜까지 남은 기간 판단에 사용)</p>}
      {r.source === "mock" && (
        <p className="mt-2 text-xs text-amber-800">이 결과는 키워드 규칙으로 만든 모의 결과입니다. 실제 Gemini Decisions API의 판단이 아닙니다.</p>
      )}

      {!e.ok || !a ? (
        <div className="mt-4 space-y-3">
          <Alert tone="error" title="이 업무는 분석하지 못했습니다.">{r.error?.message}</Alert>
          {r.error?.retryable !== false && (
            <Button variant="secondary" disabled={progress?.running} onClick={() => runAnalysis([{ id: r.id, text: r.text }], r.source)}>
              <RotateCcw className="h-4 w-4" />이 업무 다시 분석
            </Button>
          )}
        </div>
      ) : (
        <>
          <h3 className="mt-6 text-sm font-bold text-navy">AI 판단 결과 <span className="font-normal text-muted">{r.source === "mock" ? "(모의 값 — 실제 모델 응답 아님)" : "(모델이 반환한 값 그대로)"}</span></h3>
          <div className="mt-2 grid gap-3 md:grid-cols-2">
            <Section method="choice" title="업무 유형" right={`신뢰도 ${pct(a.category.confidence)}`}>
              <ul className="space-y-1.5">
                {Object.entries(a.category.probabilities).sort((x, y) => y[1] - x[1]).map(([cid, p]) => (
                  <li key={cid}>
                    <div className="flex justify-between text-sm">
                      <span className={cid === a.category.choice ? "font-semibold text-navy" : ""}>{CATEGORY_LABELS[cid as CategoryId] ?? cid}{cid === a.category.choice && " ✓"}</span>
                      <span className="tabular text-muted">{pct(p, 1)}</span>
                    </div>
                    <ProbBar value={p} tone={cid === a.category.choice ? "navy" : "blue"} />
                  </li>
                ))}
              </ul>
            </Section>

            <Section method="score" title="시급성" right={`신뢰도 ${pct(a.urgency.confidence)}`}>
              <p className="text-sm">연속 점수 <b className="text-lg text-navy tabular">{a.urgency.score.toFixed(2)}</b> <span className="text-muted">/ 3</span>
                <span className="ml-2 text-muted">· 가장 가능성 높은 단계: {e.urgency!.aiLevel}단계</span></p>
              <ul className="mt-2 space-y-1.5">
                {URGENCY_LABELS.map((l, i) => {
                  const p = a.urgency.probabilities[String(i)] ?? 0;
                  return (
                    <li key={i}>
                      <div className="flex justify-between text-sm"><span>{i}단계 · {l}</span><span className="tabular text-muted">{pct(p, 1)}</span></div>
                      <ProbBar value={p} tone={i === 3 ? "rose" : i === 2 ? "gold" : "blue"} />
                    </li>
                  );
                })}
              </ul>
              {e.urgency!.needsCheck && <p className="mt-2 text-xs text-amber-800">요청에 구체적인 기한·영향 정보가 부족하다고 판단되어, 높은 시급성을 확정하지 않고 ‘추가 확인 필요’로 표시합니다.</p>}
            </Section>
          </div>

          <div className="mt-3 grid gap-3 sm:grid-cols-2">
            <NoulRow qid="info_sufficient" title="정보 충분 여부" r={a.info_sufficient} extra={`판정: ${INFO_LABEL[e.info!.verdict]}`} />
            <NoulRow qid="deadline_or_impact_stated" title="구체적 기한·영향 정보" r={a.deadline_or_impact_stated} />
            <NoulRow qid="ambiguous" title="요청 내용이 모호함" r={a.ambiguous} warnAt={0.5} />
            <NoulRow qid="sensitive_info" title="민감정보 포함 가능성" r={a.sensitive_info} warnAt={settings.sensitiveThreshold}
              note="참고용입니다. 개인정보를 완벽하게 찾아내지 못합니다." />
          </div>

          <div className="mt-5 rounded-xl bg-white p-4 ring-1 ring-line">
            <p className="flex items-center gap-1.5 text-sm font-bold text-navy">
              검토 구분: {BAND_LABEL[e.band!]} · 종합 신뢰도 {pct(e.overallConfidence)}
              <HelpTip title="신뢰도란?">{CONFIDENCE_HELP}</HelpTip>
            </p>
            {e.reasons.length > 0 ? (
              <>
                <p className="mt-2 text-sm font-semibold">사람 검토가 필요한 이유 <span className="font-normal text-muted">(이 앱의 검토 규칙)</span></p>
                <ul className="mt-1 list-disc pl-5 text-sm text-ink">{e.reasons.map((x) => <li key={x}>{x}</li>)}</ul>
              </>
            ) : <p className="mt-2 text-sm text-muted">앱의 검토 규칙상 특별히 사람 검토가 필요한 항목은 없습니다.</p>}
            <p className="mt-3 flex gap-1.5 text-xs leading-relaxed text-muted">
              <Info className="mt-0.5 h-3.5 w-3.5 shrink-0" />
              Gemini Decisions API는 판단 이유를 글로 설명하지 않고 확률만 반환합니다. 위 내용은 모델의 설명이 아니라, 반환된 확률에 이 앱의 규칙을 적용한 결과입니다.
            </p>
          </div>

          {criteria && (
            <details className="mt-3 rounded-xl bg-white p-4 text-sm ring-1 ring-line">
              <summary className="cursor-pointer font-semibold text-navy">AI에게 전달한 판단 기준 보기</summary>
              <div className="mt-3 space-y-3 text-ink/90">
                <div><p className="font-semibold">업무 유형 (choice)</p><p className="text-muted">{qInfo("category")?.instructions}</p>
                  <ul className="mt-1 list-disc pl-5">{Object.values((qInfo("category")?.criteria ?? {}) as Record<string, string>).map((c) => <li key={c}>{c}</li>)}</ul></div>
                <div><p className="font-semibold">시급성 (score)</p><p className="text-muted">{qInfo("urgency")?.instructions}</p>
                  <ul className="mt-1 list-disc pl-5">{((qInfo("urgency")?.criteria ?? []) as string[]).map((c) => <li key={c}>{c}</li>)}</ul></div>
              </div>
            </details>
          )}
        </>
      )}

      {/* 담당자 검토 — AI 원래 판단과 분리 보관 */}
      <div className="mt-6 rounded-2xl bg-navy/[0.04] p-4 ring-1 ring-navy/10">
        <h3 className="flex items-center gap-2 font-bold text-navy"><UserPen className="h-5 w-5" />담당자 검토</h3>
        <p className="mt-1 text-xs text-muted">수정한 내용은 AI의 원래 판단과 따로 보관되며, CSV에도 별도 열로 저장됩니다.</p>
        <div className="mt-3 grid gap-3 sm:grid-cols-2">
          <label className="text-sm">
            <span className="font-semibold">업무 유형 {e.category && <span className="font-normal text-muted">(AI: {CATEGORY_LABELS[e.category.aiId]})</span>}</span>
            <select className="mt-1 w-full rounded-xl border border-line bg-white px-3 py-2.5"
              value={o?.category ?? ""} onChange={(ev) => ev.target.value ? updateOverride(id, { category: ev.target.value as CategoryId }) : clearOverride(id, "category")}>
              <option value="">AI 판단 그대로 두기</option>
              {CATEGORY_IDS.map((c) => <option key={c} value={c}>{CATEGORY_LABELS[c]}</option>)}
            </select>
          </label>
          <label className="text-sm">
            <span className="font-semibold">시급성 {e.urgency && <span className="font-normal text-muted">(AI: {e.urgency.aiLevel}단계, 점수 {e.urgency.score.toFixed(2)})</span>}</span>
            <select className="mt-1 w-full rounded-xl border border-line bg-white px-3 py-2.5"
              value={o?.urgency ?? ""} onChange={(ev) => ev.target.value ? updateOverride(id, { urgency: Number(ev.target.value) as 0 | 1 | 2 | 3 }) : clearOverride(id, "urgency")}>
              <option value="">AI 판단 그대로 두기</option>
              {URGENCY_LABELS.map((l, i) => <option key={i} value={i}>{i}단계 · {l}</option>)}
            </select>
          </label>
        </div>
        <label className="mt-3 block text-sm">
          <span className="font-semibold">메모</span>
          <textarea rows={2} maxLength={500} value={o?.note ?? ""} onChange={(ev) => updateOverride(id, { note: ev.target.value })}
            placeholder="예: 학과 사무실에 확인 완료" className="mt-1 w-full rounded-xl border border-line bg-white px-3 py-2" />
        </label>
        <label className="mt-3 flex cursor-pointer items-center gap-2 font-semibold text-navy">
          <input type="checkbox" className="h-5 w-5 accent-navy" checked={!!o?.reviewed} onChange={(ev) => updateOverride(id, { reviewed: ev.target.checked })} />
          <CheckCircle2 className="h-5 w-5 text-emerald-600" />검토 완료
        </label>
      </div>
      <div className="mt-4 flex justify-end"><Button onClick={onClose}>닫기</Button></div>
    </Modal>
  );
}

function Section({ method, title, right, children }: { method: QuestionType; title: string; right?: string; children: ReactNode }) {
  return (
    <div className="rounded-xl bg-white p-4 ring-1 ring-line">
      <div className="mb-3 flex items-center justify-between gap-2">
        <p className="flex items-center gap-1.5 text-sm font-bold text-navy">
          <span className="rounded-md bg-navy px-1.5 py-0.5 font-mono text-xs text-gold">{method}</span>{title}
          <HelpTip title={`${method} — ${METHOD_HELP[method].title}`}>{METHOD_HELP[method].body}</HelpTip>
        </p>
        {right && <span className="text-xs text-muted tabular">{right}</span>}
      </div>
      {children}
    </div>
  );
}

function NoulRow({ qid, title, r, extra, warnAt, note }: { qid: string; title: string; r: NoulResult; extra?: string; warnAt?: number; note?: string }) {
  const { criteria } = useStore();
  const warn = warnAt !== undefined && r.noul >= warnAt;
  const crit = criteria?.questions[qid]?.criteria as { true_description?: string; false_description?: string } | undefined;
  return (
    <div className={`rounded-xl bg-white p-4 ring-1 ${warn ? "ring-rose-300" : "ring-line"}`}>
      <p className="flex items-center gap-1.5 text-sm font-bold text-navy">
        <span className="rounded-md bg-navy px-1.5 py-0.5 font-mono text-xs text-gold">noul</span>{title}
        <HelpTip title="noul — 예/아니요 판단">{METHOD_HELP.noul.body}{crit?.true_description && <span className="mt-2 block text-muted">‘예’ 기준: {crit.true_description}</span>}</HelpTip>
      </p>
      <div className="mt-2 flex items-baseline justify-between text-sm">
        <span>예일 확률 <b className={`tabular ${warn ? "text-rose-700" : "text-navy"}`}>{pct(r.noul)}</b></span>
        <span className="text-xs text-muted tabular">신뢰도 {pct(r.confidence)}</span>
      </div>
      <div className="mt-1.5"><ProbBar value={r.noul} tone={warn ? "rose" : "blue"} /></div>
      {extra && <p className="mt-1.5 text-xs font-semibold text-ink">{extra}</p>}
      {note && <p className="mt-1.5 text-xs text-muted">{note}</p>}
    </div>
  );
}
