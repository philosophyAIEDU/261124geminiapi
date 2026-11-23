import { Link } from "react-router-dom";
import { ArrowRight, BookOpen, FolderKanban, Gauge, UserCheck, ShieldCheck } from "lucide-react";
import { Card } from "../components/ui";

const FEATURES = [
  { icon: FolderKanban, title: "업무 자동 분류", body: "학과 행정, 수업 행정, 연구 행정, 학생 지원 등 다양한 업무 요청을 AI가 유형별로 분류합니다." },
  { icon: Gauge, title: "처리 우선순위 판단", body: "요청 내용과 기한을 바탕으로 업무의 시급성을 평가하여 확인이 필요한 업무를 찾도록 도와드립니다." },
  { icon: UserCheck, title: "사람의 최종 검토", body: "AI의 판단 결과와 신뢰도를 확인하고, 중요한 업무는 담당자가 직접 검토할 수 있습니다." },
];

export default function HomePage() {
  return (
    <>
      <section className="relative overflow-hidden border-b border-line">
        <div aria-hidden className="pointer-events-none absolute -right-32 -top-40 h-[28rem] w-[28rem] rounded-full bg-gold/12 blur-3xl" />
        <div aria-hidden className="pointer-events-none absolute -bottom-40 -left-24 h-[24rem] w-[24rem] rounded-full bg-blue/10 blur-3xl" />
        <div className="relative mx-auto max-w-7xl px-4 py-16 sm:px-6 md:py-24">
          <p className="mb-5 inline-flex items-center gap-2 rounded-full bg-white px-3.5 py-1.5 text-sm font-medium text-navy ring-1 ring-line">
            <span className="h-2 w-2 rounded-full bg-gold" /> 반복적인 행정업무, AI가 분류하고 판단을 도와드립니다.
          </p>
          <h1 className="max-w-4xl text-[2rem] font-bold leading-tight text-navy sm:text-5xl sm:leading-[1.15]">
            교수님들의 반복적인 행정업무,<br className="hidden sm:block" /> <span className="text-blue">AI가 도와드립니다.</span>
          </h1>
          <p className="mt-6 max-w-2xl text-lg leading-relaxed text-ink/80">
            학과 업무부터 연구 행정, 학생 지원 업무까지. Gemini Decisions API가 요청 내용을 분류하고 처리 우선순위를 판단하여 교수님의 업무 부담을 줄여드립니다.
          </p>
          <div className="mt-9 flex flex-col gap-3 sm:flex-row">
            <Link to="/analyze" className="inline-flex items-center justify-center gap-2 rounded-xl bg-navy px-6 py-3.5 text-base font-semibold text-white shadow-sm hover:bg-navy-700">
              AI 업무 분석 시작하기 <ArrowRight className="h-5 w-5" />
            </Link>
            <Link to="/learn" className="inline-flex items-center justify-center gap-2 rounded-xl bg-white px-6 py-3.5 text-base font-semibold text-navy ring-1 ring-inset ring-navy/20 hover:bg-blue-50">
              <BookOpen className="h-5 w-5" /> Gemini Decisions API 알아보기
            </Link>
          </div>
        </div>
      </section>

      <section className="mx-auto max-w-7xl px-4 py-14 sm:px-6">
        <div className="grid gap-5 md:grid-cols-3">
          {FEATURES.map(({ icon: Icon, title, body }) => (
            <Card key={title} className="p-7">
              <span className="grid h-12 w-12 place-items-center rounded-xl bg-navy text-gold"><Icon className="h-6 w-6" /></span>
              <h2 className="mt-5 text-xl font-bold text-navy">{title}</h2>
              <p className="mt-2 leading-relaxed text-muted">{body}</p>
            </Card>
          ))}
        </div>

        <div className="mt-10 flex flex-col gap-5 rounded-2xl bg-navy p-8 text-white md:flex-row md:items-center md:justify-between">
          <div className="flex gap-4">
            <ShieldCheck className="mt-1 h-7 w-7 shrink-0 text-gold" />
            <div>
              <p className="text-lg font-bold">AI는 결정을 대신하지 않습니다.</p>
              <p className="mt-1 leading-relaxed text-white/80">
                반복적인 판단과 분류를 도와, 교수님이 교육과 연구에 더 집중할 수 있도록 합니다. 최종 결정은 언제나 담당자의 몫입니다.
              </p>
            </div>
          </div>
          <Link to="/guide" className="inline-flex shrink-0 items-center justify-center gap-2 rounded-xl bg-gold px-5 py-3 font-semibold text-navy hover:brightness-105">
            이용 방법 보기 <ArrowRight className="h-4 w-4" />
          </Link>
        </div>
      </section>
    </>
  );
}
