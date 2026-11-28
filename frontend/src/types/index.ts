// 백엔드(FastAPI) 스키마와 1:1로 대응하는 타입

export type QuestionType = "noul" | "choice" | "score";

export interface NoulResult { type: "noul"; noul: number; confidence: number }
export interface ChoiceResult { type: "choice"; choice: string; probabilities: Record<string, number>; confidence: number }
export interface ScoreResult {
  type: "score";
  /** 확률 가중 연속 점수(Σ k·p_k). 정수가 아닙니다. */
  score: number;
  probabilities: Record<string, number>;
  legend: Record<string, string>;
  confidence: number;
}

export interface TaskAnswers {
  info_sufficient: NoulResult;
  deadline_or_impact_stated: NoulResult;
  ambiguous: NoulResult;
  sensitive_info: NoulResult;
  category: ChoiceResult;
  urgency: ScoreResult;
}

export interface TaskError { code: string; message: string; retryable: boolean }

export type Source = "gemini" | "mock";

export interface TaskResult {
  id: string;
  text: string;
  status: "ok" | "error";
  source: Source;
  answers?: TaskAnswers | null;
  error?: TaskError | null;
  model?: string | null;
  reference_date?: string | null;
  analyzed_at: string;
}

export interface TaskInput { id: string; text: string }

export interface Health {
  status: "ok";
  api_key_configured: boolean;
  demo_mode_enabled: boolean;
  auth_required: boolean;
  model: string;
  api_version: string;
  max_tasks_per_upload: number;
  max_task_length: number;
  max_upload_bytes: number;
}

export interface CriteriaCatalog {
  questions: Record<string, { type: QuestionType; title: string; instructions: string; criteria: unknown }>;
  categories: Record<string, string>;
  urgency_levels: string[];
}

export interface CsvParseResponse {
  tasks: TaskInput[];
  encoding: string;
  warnings: string[];
  /** '업무 내용' 열이 없어 열을 골라야 할 때 true */
  needs_column_choice?: boolean;
  headers?: string[];
  sample_rows?: string[][];
  suggested_columns?: string[];
  sensitive_columns?: string[];
}

/** 담당자의 수정 사항 — 모델의 원래 판단과 분리해서 보관합니다. */
export interface HumanOverride {
  category?: CategoryId;
  urgency?: 0 | 1 | 2 | 3;
  reviewed?: boolean;
  note?: string;
  updatedAt?: string;
}

export interface ReviewSettings {
  /** 이 값 이상이면 '일반 검토' */
  highThreshold: number;
  /** 이 값 미만이면 '사람 검토 필요' (사이 구간은 '재확인 권장') */
  lowThreshold: number;
  /** 민감정보 가능성 확률이 이 값 이상이면 사람 검토 */
  sensitiveThreshold: number;
}

export type CategoryId =
  | "dept_admin" | "course_admin" | "research_admin" | "student_support" | "facility_it" | "other_review";
