import type { CategoryId, ReviewSettings } from "../types";

export const CATEGORY_LABELS: Record<CategoryId, string> = {
  dept_admin: "학과 행정",
  course_admin: "수업 행정",
  research_admin: "연구 행정",
  student_support: "학생 지원",
  facility_it: "시설·IT",
  other_review: "기타·검토 필요",
};
export const CATEGORY_IDS = Object.keys(CATEGORY_LABELS) as CategoryId[];

export const CATEGORY_STYLE: Record<CategoryId, string> = {
  dept_admin: "bg-blue-50 text-navy ring-blue/25",
  course_admin: "bg-emerald-50 text-emerald-800 ring-emerald-600/20",
  research_admin: "bg-violet-50 text-violet-800 ring-violet-600/20",
  student_support: "bg-gold-50 text-amber-800 ring-gold/40",
  facility_it: "bg-slate-100 text-slate-700 ring-slate-400/30",
  other_review: "bg-rose-50 text-rose-700 ring-rose-500/25",
};

export const URGENCY_LABELS = ["여유 있음", "일반 업무", "빠른 확인 필요", "긴급 검토 필요"] as const;

export const DEFAULT_SETTINGS: ReviewSettings = {
  highThreshold: 0.8,
  lowThreshold: 0.6,
  sensitiveThreshold: 0.5,
};

export const OFFICIAL_DOCS_URL = "https://aistudio.google.com/docs/decisions-api";
export const AI_STUDIO_URL = "https://aistudio.google.com/";

/** 실습용 가상 업무 데이터 (실제 인물·기관 정보 아님) */
export const SAMPLE_TASKS = [
  { id: "001", text: "다음 주 수요일까지 학과 회의 자료를 제출해야 하는데 연구실별 자료가 취합되지 않았습니다." },
  { id: "002", text: "연구비 지출 증빙자료에 누락된 영수증이 있어 보완 요청을 받았습니다." },
  { id: "003", text: "내일 오전 강의에서 사용할 프로젝터가 작동하지 않습니다." },
  { id: "004", text: "다음 학기 강의계획서를 정해진 기한까지 제출해야 합니다." },
  { id: "005", text: "학생으로부터 수강신청 오류에 대한 문의가 들어왔습니다." },
  { id: "006", text: "다음 달 학과 행사 참석 여부를 조사해야 합니다." },
  { id: "007", text: "공동연구 협약과 관련된 서류 검토 요청을 받았습니다." },
  { id: "008", text: "현재 진행 중인 온라인 수업에서 LMS 동영상 재생 오류가 발생했습니다." },
  { id: "009", text: "졸업 요건을 확인하고 싶다는 학생 문의가 접수되었습니다." },
  { id: "010", text: "중요한 자료를 최대한 빨리 확인해 달라는 요청이 들어왔지만 구체적인 설명은 없습니다." },
];
