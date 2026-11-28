import type { HumanOverride, ReviewSettings, TaskResult } from "../types";
import { CATEGORY_LABELS, URGENCY_LABELS } from "./constants";
import { BAND_LABEL, INFO_LABEL, STATUS_LABEL, evaluate } from "./evaluate";

/** 내보내기 행: AI 원래 판단 열과 담당자 수정 열을 분리합니다. */
export function toExportRows(results: TaskResult[], overrides: Record<string, HumanOverride>, s: ReviewSettings) {
  return results.map((r) => {
    const o = overrides[r.id];
    const e = evaluate(r, o, s);
    const a = r.answers;
    return {
      id: r.id,
      text: r.text,
      source: r.source === "mock" ? "모의 분석(실제 AI 판단 아님)" : `Gemini Decisions API (${r.model ?? ""})`,
      status: r.status === "ok" ? "성공" : "실패",
      reference_date: r.reference_date ?? "",
      ai_category: a ? CATEGORY_LABELS[e.category!.aiId] : "",
      ai_category_confidence: a?.category.confidence ?? null,
      ai_info_sufficient: e.info ? INFO_LABEL[e.info.verdict] : "",
      ai_info_probability: a?.info_sufficient.noul ?? null,
      ai_urgency_score: a?.urgency.score ?? null,
      ai_urgency_level: e.urgency
        ? `${e.urgency.aiLevel}단계 ${URGENCY_LABELS[e.urgency.aiLevel]}${e.urgency.needsCheck ? " (추가 확인 필요)" : ""}`
        : "",
      ai_urgency_confidence: a?.urgency.confidence ?? null,
      ai_sensitive_probability: a?.sensitive_info.noul ?? null,
      overall_confidence: e.overallConfidence ?? null,
      review_band: e.band ? BAND_LABEL[e.band] : STATUS_LABEL[e.status],
      review_reasons: e.reasons.join(" / "),
      human_category: o?.category ? CATEGORY_LABELS[o.category] : "",
      human_urgency: o?.urgency !== undefined ? `${o.urgency}단계 ${URGENCY_LABELS[o.urgency]}` : "",
      human_reviewed: o?.reviewed ? "완료" : "미완료",
      human_note: o?.note ?? "",
      error_message: r.error?.message ?? "",
    };
  });
}
