import type { QuestionType } from "../types";

export const METHOD_HELP: Record<QuestionType, { name: string; title: string; body: string; usedFor: string }> = {
  noul: {
    name: "noul",
    title: "예 또는 아니요로 판단하기",
    body: "어떤 조건이 충족되었는지를 '예일 확률'로 알려 줍니다. 예를 들어 0.85는 '예'일 가능성이 85%라는 뜻입니다.",
    usedFor: "이 앱에서는 정보 충분 여부, 기한·영향 정보 유무, 모호함, 민감정보 가능성을 판단합니다.",
  },
  choice: {
    name: "choice",
    title: "여러 선택지 중 하나 고르기",
    body: "미리 정해 둔 선택지마다 확률을 매기고, 가장 확률이 높은 선택지를 고릅니다. 모든 선택지의 확률을 합하면 100%입니다.",
    usedFor: "이 앱에서는 6가지 업무 유형 중 하나를 고릅니다.",
  },
  score: {
    name: "score",
    title: "정해진 기준에 따라 평가하기",
    body: "0~3단계 기준표의 각 단계에 확률을 매긴 뒤, 확률을 가중 평균한 연속 점수(예: 1.87)를 계산합니다. 그래서 점수가 정수가 아닐 수 있습니다.",
    usedFor: "이 앱에서는 업무의 시급성을 평가합니다. 화면의 '단계'는 확률이 가장 높은 단계입니다.",
  },
};

export const CONFIDENCE_HELP =
  "신뢰도는 AI가 고른 답의 보정된 확률입니다(예/아니요는 더 큰 쪽의 확률, 선택형·점수형은 가장 높은 확률). 정답률을 보장하는 수치가 아닙니다. 종합 신뢰도는 업무 유형·정보 충분·시급성 신뢰도 중 가장 낮은 값입니다.";
