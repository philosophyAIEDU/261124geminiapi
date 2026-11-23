import { useState } from "react";
import { Link } from "react-router-dom";
import { ArrowLeft, RotateCcw, Save } from "lucide-react";
import { useStore } from "../context/AppStore";
import { DEFAULT_SETTINGS } from "../lib/constants";
import { Alert, Button, Card, PageHeader } from "../components/ui";

export default function SettingsPage() {
  const { settings, setSettings } = useStore();
  const [draft, setDraft] = useState(settings);
  const [saved, setSaved] = useState(false);
  const invalid = draft.lowThreshold >= draft.highThreshold;

  const field = (key: keyof typeof draft, label: string, help: string) => (
    <label className="block">
      <div className="flex items-baseline justify-between">
        <span className="font-semibold text-navy">{label}</span>
        <span className="text-lg font-bold text-navy tabular">{Math.round(draft[key] * 100)}%</span>
      </div>
      <input type="range" min={0.05} max={0.95} step={0.05} value={draft[key]} className="mt-2 w-full accent-navy"
        onChange={(e) => { setSaved(false); setDraft({ ...draft, [key]: Number(e.target.value) }); }} />
      <p className="mt-1 text-sm text-muted">{help}</p>
    </label>
  );

  return (
    <div className="mx-auto max-w-3xl px-4 py-10 sm:px-6">
      <Link to="/results" className="mb-4 inline-flex items-center gap-1 text-sm font-semibold text-blue"><ArrowLeft className="h-4 w-4" />분석 결과로 돌아가기</Link>
      <PageHeader eyebrow="관리자 설정" title="검토 기준 설정" desc="AI 신뢰도에 따라 업무를 어떻게 구분할지 정합니다. 바꾼 기준은 이미 분석한 결과에도 바로 적용되며, 이 브라우저에만 저장됩니다." />
      <Alert tone="warn">기본값(80% / 60%)은 이 앱의 초기 운영 기준이며, 실제 데이터로 검증된 정확도 기준이 아닙니다. 기관의 실제 데이터로 정확도를 확인한 뒤 조정하는 것을 권장합니다.</Alert>

      <Card className="mt-5 space-y-7 p-6">
        {field("highThreshold", "일반 검토 기준", "종합 신뢰도가 이 값 이상이면 ‘일반 검토’로 표시합니다.")}
        {field("lowThreshold", "사람 검토 기준", "종합 신뢰도가 이 값 미만이면 ‘사람 검토 필요’로, 두 기준 사이면 ‘재확인 권장’으로 표시합니다.")}
        {field("sensitiveThreshold", "민감정보 경고 기준", "민감정보 포함 가능성(예일 확률)이 이 값 이상이면 신뢰도와 무관하게 ‘사람 검토 필요’로 표시합니다.")}
        <div className="rounded-xl bg-ivory p-4 text-sm leading-relaxed text-ink/85">
          다음 경우에는 신뢰도와 관계없이 항상 <b>사람 검토 필요</b>로 표시합니다: 입력 내용이 모호한 경우 · 필수 정보가 부족한 경우 · 민감정보 가능성이 있는 경우 · 업무 유형이 ‘기타·검토 필요’인 경우 · 기한·영향 근거 없이 높은 시급성이 나온 경우 · API 응답에 오류가 있는 경우
        </div>
        {invalid && <Alert tone="error">사람 검토 기준은 일반 검토 기준보다 낮아야 합니다.</Alert>}
        {saved && <Alert tone="success">저장했습니다.</Alert>}
        <div className="flex flex-wrap gap-2">
          <Button disabled={invalid} onClick={() => { setSettings(draft); setSaved(true); }}><Save className="h-4 w-4" />저장</Button>
          <Button variant="secondary" onClick={() => { setDraft(DEFAULT_SETTINGS); setSaved(false); }}><RotateCcw className="h-4 w-4" />기본값으로</Button>
        </div>
      </Card>
    </div>
  );
}
