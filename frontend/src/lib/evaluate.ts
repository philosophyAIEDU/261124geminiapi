import type { CategoryId, HumanOverride, ReviewSettings, TaskResult } from "../types";
import { CATEGORY_LABELS, URGENCY_LABELS } from "./constants";

export type ReviewBand = "normal" | "recheck" | "human";
export type ReviewStatus = "done" | "error" | "needs_review" | "recheck" | "normal";
export type InfoVerdict = "yes" | "no" | "review";

export interface Evaluation {
  ok: boolean;
  category?: { id: CategoryId; label: string; confidence: number; fromHuman: boolean; aiId: CategoryId };
  info?: { verdict: InfoVerdict; probability: number; confidence: number };
  urgency?: {
    score: number;            // AI 연속 점수
    aiLevel: number;          // 확률이 가장 높은 단계
    level: number;            // 최종(담당자 수정 반영) 단계
    label: string;
    confidence: number;
    deadlineStated: boolean;
    needsCheck: boolean;      // 근거 부족으로 높은 시급성을 확정하지 않음
    fromHuman: boolean;
  };
  sensitiveProbability?: number;
  ambiguousProbability?: number;
  overallConfidence?: number;
  band?: ReviewBand;
  reasons: string[];
  needsHumanReview: boolean;
  status: ReviewStatus;
  isUrgent: boolean;
}

export const BAND_LABEL: Record<ReviewBand, string> = {
  normal: "일반 검토",
  recheck: "재확인 권장",
  human: "사람 검토 필요",
};

export const STATUS_LABEL: Record<ReviewStatus, string> = {
  done: "검토 완료",
  error: "분석 실패",
  needs_review: "사람 검토 필요",
  recheck: "재확인 권장",
  normal: "일반 검토",
};

export const INFO_LABEL: Record<InfoVerdict, string> = { yes: "예", no: "아니요", review: "검토 필요" };

export function argmaxLevel(probabilities: Record<string, number>): number {
  let best = 0;
  let bestP = -1;
  for (const [k, p] of Object.entries(probabilities)) {
    if (p > bestP) { bestP = p; best = Number(k); }
  }
  return best;
}

export function bandFor(confidence: number, s: ReviewSettings): ReviewBand {
  if (confidence >= s.highThreshold) return "normal";
  if (confidence >= s.lowThreshold) return "recheck";
  return "human";
}

/**
 * AI 응답(원래 판단) + 담당자 수정 + 검토 정책 → 화면에 보여줄 평가.
 * 원래 판단 값은 바꾸지 않고, 정책은 '앱의 초기 운영 기준'으로만 적용합니다.
 */
export function evaluate(r: TaskResult, o: HumanOverride | undefined, s: ReviewSettings): Evaluation {
  const reviewed = !!o?.reviewed;
  if (r.status !== "ok" || !r.answers) {
    return {
      ok: false,
      reasons: ["API 응답 오류"],
      needsHumanReview: true,
      status: reviewed ? "done" : "error",
      isUrgent: o?.urgency === 3,
    };
  }
  const a = r.answers;
  const reasons: string[] = [];

  const aiCat = (a.category.choice in CATEGORY_LABELS ? a.category.choice : "other_review") as CategoryId;
  const catId = o?.category ?? aiCat;

  const infoP = a.info_sufficient.noul;
  let infoVerdict: InfoVerdict = infoP >= 0.5 ? "yes" : "no";
  if (a.info_sufficient.confidence < s.lowThreshold) infoVerdict = "review";

  const deadlineStated = a.deadline_or_impact_stated.noul >= 0.5;
  const aiLevel = argmaxLevel(a.urgency.probabilities);
  const level = o?.urgency ?? aiLevel;
  const needsCheck = o?.urgency === undefined && !deadlineStated && aiLevel >= 2;

  const overall = Math.min(a.category.confidence, a.info_sufficient.confidence, a.urgency.confidence);
  const band = bandFor(overall, s);

  if (a.ambiguous.noul >= 0.5) reasons.push("입력 내용이 모호함");
  if (infoVerdict !== "yes") reasons.push("필수 정보 부족 가능성");
  if (a.sensitive_info.noul >= s.sensitiveThreshold) reasons.push("민감정보 포함 가능성");
  if (aiCat === "other_review") reasons.push("업무 유형이 '기타·검토 필요'");
  if (needsCheck) reasons.push("기한·영향 근거 부족 (시급성 추가 확인 필요)");
  if (band === "human") reasons.push(`신뢰도 ${(overall * 100).toFixed(0)}% (기준 ${(s.lowThreshold * 100).toFixed(0)}% 미만)`);

  const needsHumanReview = reasons.length > 0;
  const status: ReviewStatus = reviewed ? "done" : needsHumanReview ? "needs_review" : band === "recheck" ? "recheck" : "normal";

  return {
    ok: true,
    category: { id: catId, label: CATEGORY_LABELS[catId], confidence: a.category.confidence, fromHuman: o?.category !== undefined, aiId: aiCat },
    info: { verdict: infoVerdict, probability: infoP, confidence: a.info_sufficient.confidence },
    urgency: {
      score: a.urgency.score,
      aiLevel,
      level,
      label: needsCheck ? "추가 확인 필요" : URGENCY_LABELS[level] ?? "-",
      confidence: a.urgency.confidence,
      deadlineStated,
      needsCheck,
      fromHuman: o?.urgency !== undefined,
    },
    sensitiveProbability: a.sensitive_info.noul,
    ambiguousProbability: a.ambiguous.noul,
    overallConfidence: overall,
    band,
    reasons,
    needsHumanReview,
    status,
    isUrgent: level === 3 && !needsCheck,
  };
}

export const pct = (v: number | undefined, digits = 0) =>
  v === undefined || Number.isNaN(v) ? "-" : `${(v * 100).toFixed(digits)}%`;
