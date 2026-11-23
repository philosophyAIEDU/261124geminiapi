import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, Download, FileSpreadsheet, KeyRound, PencilLine, Sparkles, Eye } from "lucide-react";
import { Card, PageHeader } from "../components/ui";

function Mock({ children }: { children: ReactNode }) {
  return (
    <div className="relative rounded-xl bg-ivory p-4 ring-1 ring-line" aria-hidden>
      <span className="absolute right-2 top-2 rounded-md bg-white px-1.5 py-0.5 text-[10px] font-semibold text-muted ring-1 ring-line">예시 화면 · 설명용 그림</span>
      <div className="pointer-events-none select-none pt-4">{children}</div>
    </div>
  );
}

const Pill = ({ c, children }: { c: string; children: ReactNode }) => <span className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ring-1 ring-inset ${c}`}>{children}</span>;

const STEPS: { n: number; title: string; body: ReactNode; mock: ReactNode }[] = [
  {
    n: 1, title: "행정업무 입력",
    body: <>상단 메뉴의 <b>AI 업무 분석</b>을 누르고, 텍스트를 직접 입력하거나 CSV 파일을 업로드합니다. 처음이라면 <b>예시 데이터</b> 탭의 가상 업무 10건으로 연습해 보세요.</>,
    mock: (
      <>
        <div className="flex gap-1 rounded-lg bg-navy/5 p-1 text-xs font-semibold">
          <span className="flex-1 rounded-md bg-white py-1.5 text-center text-navy shadow-sm"><PencilLine className="mr-1 inline h-3 w-3" />직접 입력</span>
          <span className="flex-1 py-1.5 text-center text-muted"><FileSpreadsheet className="mr-1 inline h-3 w-3" />CSV 업로드</span>
          <span className="flex-1 py-1.5 text-center text-muted">예시 데이터</span>
        </div>
        <div className="mt-2 rounded-lg border border-line bg-white p-2.5 text-xs leading-relaxed text-ink">다음 주 수요일까지 학과 회의 자료를 제출해야 합니다…</div>
      </>
    ),
  },
  {
    n: 2, title: "AI 분석 실행",
    body: <>개인정보 주의 안내를 읽고 확인란에 체크한 뒤 <b>AI로 업무 분석하기</b> 버튼을 누르면, Gemini Decisions API가 업무를 평가합니다. 진행 상황이 막대로 표시됩니다.</>,
    mock: (
      <>
        <span className="inline-flex items-center gap-1.5 rounded-lg bg-navy px-3 py-2 text-xs font-semibold text-white"><Sparkles className="h-3.5 w-3.5" />AI로 업무 분석하기</span>
        <div className="mt-3 flex justify-between text-[11px] font-semibold text-navy"><span>AI가 업무를 분석하고 있습니다…</span><span>6 / 10건</span></div>
        <div className="mt-1 h-2 rounded-full bg-navy/10"><div className="h-full w-3/5 rounded-full bg-blue" /></div>
      </>
    ),
  },
  {
    n: 3, title: "결과 확인",
    body: <><b>분석 결과</b> 메뉴에서 업무 유형, 정보 충분 여부, 시급성, 신뢰도를 표로 확인합니다. 행을 누르면 후보별 확률과 판단 기준을 볼 수 있습니다.</>,
    mock: (
      <div className="overflow-hidden rounded-lg bg-white text-[11px] ring-1 ring-line">
        <div className="grid grid-cols-[2.5rem_1fr_auto_auto] gap-2 bg-ivory px-2 py-1.5 font-semibold text-navy"><span>ID</span><span>업무 내용</span><span>유형</span><span>신뢰도</span></div>
        <div className="grid grid-cols-[2.5rem_1fr_auto_auto] items-center gap-2 border-t border-line px-2 py-1.5"><span>001</span><span className="truncate">학과 회의 자료 제출…</span><Pill c="bg-blue-50 text-navy ring-blue/25">학과 행정</Pill><span>○○%</span></div>
        <div className="grid grid-cols-[2.5rem_1fr_auto_auto] items-center gap-2 border-t border-line px-2 py-1.5"><span>003</span><span className="truncate">프로젝터 작동 안 함…</span><Pill c="bg-slate-100 text-slate-700 ring-slate-300">시설·IT</Pill><span>○○%</span></div>
      </div>
    ),
  },
  {
    n: 4, title: "필요한 업무 검토",
    body: <>AI가 <b>사람 검토 필요</b>로 표시한 업무를 확인합니다. 상세 화면에서 업무 유형과 시급성을 직접 고치고 <b>검토 완료</b>에 체크할 수 있습니다. 수정 내용은 AI 원래 판단과 따로 보관됩니다.</>,
    mock: (
      <>
        <Pill c="bg-rose-50 text-rose-700 ring-rose-300">사람 검토 필요</Pill>
        <p className="mt-2 text-[11px] text-muted">사람 검토가 필요한 이유 (이 앱의 검토 규칙)</p>
        <ul className="list-disc pl-4 text-[11px]"><li>입력 내용이 모호함</li><li>필수 정보 부족 가능성</li></ul>
        <div className="mt-2 flex items-center gap-1.5 text-xs font-semibold text-navy"><span className="h-3.5 w-3.5 rounded border-2 border-navy bg-navy" />검토 완료</div>
      </>
    ),
  },
  {
    n: 5, title: "CSV 다운로드",
    body: <>분석 결과 화면의 <b>CSV 다운로드</b> 버튼으로 결과를 저장하고 필요한 업무에 활용합니다. 엑셀에서 한글이 깨지지 않는 형식(UTF-8 BOM)으로 저장됩니다. 결과는 새로고침하면 사라지니 꼭 저장해 두세요.</>,
    mock: <span className="inline-flex items-center gap-1.5 rounded-lg bg-navy px-3 py-2 text-xs font-semibold text-white"><Download className="h-3.5 w-3.5" />CSV 다운로드</span>,
  },
];

export default function GuidePage() {
  return (
    <div className="mx-auto max-w-5xl px-4 py-10 sm:px-6">
      <PageHeader eyebrow="이용 방법" title="다섯 단계면 충분합니다." desc="설명서를 따로 읽지 않아도 아래 순서대로 따라 하시면 됩니다. 오른쪽 그림은 실제 화면을 단순화한 설명용 그림이며, 숫자는 실제 결과가 아닙니다." />

      <ol className="space-y-4">
        {STEPS.map((s) => (
          <li key={s.n}>
            <Card className="grid gap-5 p-5 sm:p-6 md:grid-cols-[1fr_20rem] md:items-center">
              <div className="flex gap-4">
                <span className="grid h-11 w-11 shrink-0 place-items-center rounded-full bg-navy text-lg font-bold text-gold">{s.n}</span>
                <div>
                  <h2 className="text-lg font-bold text-navy">{s.n}단계. {s.title}</h2>
                  <p className="mt-1.5 leading-relaxed text-ink/85">{s.body}</p>
                </div>
              </div>
              <Mock>{s.mock}</Mock>
            </Card>
          </li>
        ))}
      </ol>

      <div className="mt-8 flex flex-col gap-3 sm:flex-row">
        <Link to="/analyze" className="inline-flex items-center justify-center gap-2 rounded-xl bg-navy px-6 py-3.5 font-semibold text-white hover:bg-navy-700">지금 시작하기 <ArrowRight className="h-5 w-5" /></Link>
        <Link to="/learn" className="inline-flex items-center justify-center gap-2 rounded-xl bg-white px-6 py-3.5 font-semibold text-navy ring-1 ring-inset ring-navy/20 hover:bg-blue-50"><Eye className="h-5 w-5" />판단 방식 먼저 알아보기</Link>
      </div>

      <Card className="mt-12 p-6">
        <h2 className="flex items-center gap-2 text-lg font-bold text-navy"><KeyRound className="h-5 w-5 text-gold" />관리자용: 실제 AI 분석을 켜려면</h2>
        <ol className="mt-3 list-decimal space-y-1.5 pl-5 leading-relaxed text-ink/85">
          <li><a className="font-semibold text-blue underline" href="https://aistudio.google.com/apikey" target="_blank" rel="noopener noreferrer">Google AI Studio</a>에 로그인해 API 키를 발급받습니다.</li>
          <li>서버(backend 폴더)의 <code className="rounded bg-ivory px-1">.env</code> 파일에 <code className="rounded bg-ivory px-1">GEMINI_API_KEY=발급받은키</code>를 적습니다. 키는 웹 화면이나 프런트엔드 코드에 넣지 않습니다.</li>
          <li>서버를 다시 시작하면 ‘API 키가 설정되지 않았습니다’ 안내가 사라지고 실제 분석을 사용할 수 있습니다.</li>
        </ol>
        <p className="mt-3 text-sm text-muted">자세한 설치·배포 방법은 프로젝트의 README 문서를 참고하세요. API 사용량에 따라 요금이 발생할 수 있습니다.</p>
      </Card>
    </div>
  );
}
