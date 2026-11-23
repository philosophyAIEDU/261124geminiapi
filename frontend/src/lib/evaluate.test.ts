import { describe, expect, it } from "vitest";
import { evaluate } from "./evaluate";
import { DEFAULT_SETTINGS } from "./constants";
import type { TaskAnswers, TaskResult } from "../types";

const base = (): TaskAnswers => ({
  info_sufficient: { type: "noul", noul: 0.9, confidence: 0.9 },
  deadline_or_impact_stated: { type: "noul", noul: 0.9, confidence: 0.9 },
  ambiguous: { type: "noul", noul: 0.1, confidence: 0.9 },
  sensitive_info: { type: "noul", noul: 0.05, confidence: 0.95 },
  category: { type: "choice", choice: "dept_admin", confidence: 0.9, probabilities: { dept_admin: 0.9, other_review: 0.1 } },
  urgency: { type: "score", score: 2.6, confidence: 0.85, probabilities: { "0": 0.01, "1": 0.04, "2": 0.1, "3": 0.85 }, legend: {} },
});
const res = (a: TaskAnswers): TaskResult => ({ id: "1", text: "t", status: "ok", source: "gemini", answers: a, analyzed_at: "" });

describe("evaluate", () => {
  it("high confidence, clear input → 일반 검토, 긴급", () => {
    const e = evaluate(res(base()), undefined, DEFAULT_SETTINGS);
    expect(e.status).toBe("normal");
    expect(e.isUrgent).toBe(true);
    expect(e.urgency?.score).toBe(2.6); // 연속 점수 그대로
  });

  it("confidence bands use configurable thresholds", () => {
    const a = base(); a.category.confidence = 0.7;
    expect(evaluate(res(a), undefined, DEFAULT_SETTINGS).status).toBe("recheck");
    a.category.confidence = 0.5;
    expect(evaluate(res(a), undefined, DEFAULT_SETTINGS).status).toBe("needs_review");
    expect(evaluate(res(a), undefined, { ...DEFAULT_SETTINGS, lowThreshold: 0.4, highThreshold: 0.45 }).status).toBe("normal");
  });

  it("forced human review regardless of confidence", () => {
    for (const mut of [
      (a: TaskAnswers) => { a.ambiguous.noul = 0.8; },
      (a: TaskAnswers) => { a.info_sufficient.noul = 0.2; a.info_sufficient.confidence = 0.8; },
      (a: TaskAnswers) => { a.sensitive_info.noul = 0.7; },
      (a: TaskAnswers) => { a.category.choice = "other_review"; },
    ]) {
      const a = base(); mut(a);
      expect(evaluate(res(a), undefined, DEFAULT_SETTINGS).needsHumanReview).toBe(true);
    }
  });

  it("high urgency without deadline evidence → 추가 확인 필요, not urgent", () => {
    const a = base(); a.deadline_or_impact_stated.noul = 0.2;
    const e = evaluate(res(a), undefined, DEFAULT_SETTINGS);
    expect(e.urgency?.label).toBe("추가 확인 필요");
    expect(e.isUrgent).toBe(false);
    expect(e.needsHumanReview).toBe(true);
  });

  it("human override is separate from AI judgement", () => {
    const a = base();
    const e = evaluate(res(a), { category: "research_admin", urgency: 1, reviewed: true }, DEFAULT_SETTINGS);
    expect(e.category?.id).toBe("research_admin");
    expect(e.category?.aiId).toBe("dept_admin");
    expect(e.urgency?.aiLevel).toBe(3);
    expect(e.urgency?.level).toBe(1);
    expect(e.status).toBe("done");
  });

  it("API error → needs review", () => {
    const e = evaluate({ id: "1", text: "t", status: "error", source: "gemini", analyzed_at: "", error: { code: "network", message: "m", retryable: true } }, undefined, DEFAULT_SETTINGS);
    expect(e.status).toBe("error");
    expect(e.needsHumanReview).toBe(true);
  });
});
