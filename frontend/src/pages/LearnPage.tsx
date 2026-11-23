import { useEffect, useState, type ReactNode } from "react";
import { Link, useLocation } from "react-router-dom";
import {
  ArrowRight, BarChart3, CheckSquare, ChevronDown, ExternalLink, FileInput, Gauge, Layers, ListChecks,
  ListFilter, Scale, ShieldCheck, Sparkles, UserCheck, Zap, FileStack, Cpu,
} from "lucide-react";
import { Card } from "../components/ui";
import { AI_STUDIO_URL, OFFICIAL_DOCS_URL } from "../lib/constants";

const FAQ: [string, ReactNode][] = [
  ["Gemini Decisions API는 일반 Gemini와 어떻게 다른가요?", "일반 Gemini는 다양한 내용을 생성할 수 있지만, Decisions API는 미리 정의한 선택지와 평가 기준을 바탕으로 판단하는 데 특화되어 있습니다."],
  ["코딩을 몰라도 사용할 수 있나요?", "네. 이 웹앱에서는 코딩 없이 업무 내용을 입력하고 분석 결과를 확인할 수 있습니다."],
  ["AI 판단은 항상 정확한가요?", "아닙니다. AI의 판단이 잘못될 수 있으므로 중요한 업무는 담당자가 확인해야 합니다."],
  ["실제 학생 정보를 입력해도 되나요?", "실제 학생 개인정보나 비공개 자료는 입력하지 마세요. 기관의 규정과 개인정보 보호 원칙을 확인해야 합니다. 입력한 내용은 분석을 위해 Google의 서버로 전송됩니다."],
  ["사용 비용이 발생하나요?", "Gemini Decisions API는 사용량에 따라 비용이 발생할 수 있습니다. 무료 이용 범위와 실제 요금은 Google의 최신 안내를 확인해 주세요."],
  ["AI가 행정업무를 직접 처리하나요?", "이번 앱은 행정업무의 유형과 시급성을 판단하고 정리하는 도구입니다. 실제 이메일 발송, 결재, 승인 등의 업무를 자동으로 수행하지 않습니다."],
  ["한 번에 업무 1,000개를 판단할 수 있나요?", "API에서 지원하는 ‘최대 1,000개의 질문’은 하나의 공유 입력에 대한 판단 질문 수입니다. 서로 다른 업무 1,000건은 별도의 처리 로직이 필요합니다. 이 앱은 업무 한 건마다 별도의 요청을 보내며, 한 번에 최대 100건까지 차례로 분석합니다."],
];

export default function LearnPage() {
  const { hash } = useLocation();
  useEffect(() => {
    if (hash) setTimeout(() => document.querySelector(hash)?.scrollIntoView({ behavior: "smooth", block: "start" }), 50);
  }, [hash]);

  return (
    <div>
      <section className="border-b border-line bg-gradient-to-b from-white to-ivory">
        <div className="mx-auto max-w-5xl px-4 py-14 text-center sm:px-6 md:py-20">
          <p className="text-sm font-semibold tracking-wide text-blue">Gemini Decisions API 알아보기</p>
          <h1 className="mt-3 text-3xl font-bold text-navy md:text-4xl">Gemini Decisions API란 무엇인가요?</h1>
          <p className="mx-auto mt-4 max-w-2xl text-lg leading-relaxed text-ink/80">AI가 글을 작성하는 것을 넘어, 정해진 기준에 따라 판단하도록 도와주는 기술입니다.</p>
        </div>
      </section>

      <div className="mx-auto max-w-5xl space-y-16 px-4 py-14 sm:px-6">
        {/* 10-1 */}
        <section aria-labelledby="what">
          <H2 id="what" icon={Sparkles}>쉽게 이해하기</H2>
          <Card className="p-6 leading-relaxed sm:p-8">
            <p>우리가 평소 사용하는 ChatGPT나 Gemini는 질문에 답하거나 글을 작성하는 데 익숙합니다.</p>
            <p className="mt-3">그런데 대학에서는 글을 작성하는 일만큼이나 다양한 자료를 <b>확인하고, 분류하고, 평가하는 일</b>이 많습니다. 예를 들어 다음과 같은 업무입니다.</p>
            <ul className="mt-4 grid gap-2 sm:grid-cols-2">
              {["접수된 행정 요청을 유형별로 나누기", "제출된 서류에 필요한 정보가 있는지 확인하기", "여러 업무의 시급성 평가하기", "연구자료와 설문 응답 분류하기"].map((t) => (
                <li key={t} className="flex items-start gap-2 rounded-xl bg-ivory px-4 py-3"><CheckSquare className="mt-0.5 h-5 w-5 shrink-0 text-blue" />{t}</li>
              ))}
            </ul>
            <p className="mt-5">Gemini Decisions API는 이러한 판단을 도와주는 AI 기술입니다.</p>
            <p className="mt-4 rounded-xl border-l-4 border-gold bg-gold-50 px-5 py-4 text-lg font-semibold text-navy">
              쉽게 말하면, 정해진 기준표를 가지고 여러 자료를 판단하는 AI 분류 도우미입니다.
            </p>
          </Card>
        </section>

        {/* 10-2 */}
        <section aria-labelledby="diff">
          <H2 id="diff" icon={Scale}>일반 Gemini와 Decisions API의 차이</H2>
          <Card className="overflow-hidden">
            <table className="w-full text-left">
              <thead><tr className="bg-navy text-white"><th className="px-5 py-3.5 font-semibold">일반 Gemini</th><th className="px-5 py-3.5 font-semibold text-gold">Gemini Decisions API</th></tr></thead>
              <tbody className="divide-y divide-line">
                {[["질문에 답변", "정해진 기준에 따라 판단"], ["글 작성과 요약", "분류와 점수 평가"], ["설명과 아이디어 생성", "선택지별 확률과 판단 결과 제공"]].map(([a, b]) => (
                  <tr key={a}><td className="px-5 py-4">{a}</td><td className="px-5 py-4 font-semibold text-navy">{b}</td></tr>
                ))}
              </tbody>
            </table>
          </Card>
          <p className="mt-5 rounded-2xl bg-navy px-6 py-5 text-center text-lg font-semibold leading-relaxed text-white">
            “일반 Gemini가 글을 잘 작성하는 AI 비서라면,<br className="hidden sm:block" /> Gemini Decisions API는 정해진 기준을 가지고 자료를 분류하고 판단하는 AI 도우미입니다.”
          </p>
          <p className="mt-2 text-center text-xs text-muted">기능의 차이를 쉽게 설명하기 위한 비유이며, 두 기술의 모든 사용 범위를 제한하는 설명은 아닙니다.</p>
        </section>

        {/* 10-3 */}
        <section aria-labelledby="methods" id="methods" className="scroll-mt-24">
          <H2 id="methods-h" icon={Layers}>세 가지 판단 방식</H2>
          <div className="grid gap-5 md:grid-cols-3">
            <MethodCard tag="noul" icon={CheckSquare} title="예 또는 아니요로 판단하기" desc="어떤 조건이 충족되었는지 확인합니다."
              question="이 행정 요청에는 업무 처리에 필요한 정보가 충분히 포함되어 있나요?"
              example={<><p className="text-sm text-muted">결과 예시</p><p className="text-2xl font-bold text-navy">예일 확률 85%</p><div className="mt-2 h-2 rounded-full bg-navy/10"><div className="h-full w-[85%] rounded-full bg-blue" /></div></>}
              practice="이 앱에서는 ‘정보 충분 여부’와 ‘민감정보 가능성’ 등을 noul로 판단합니다." />
            <MethodCard tag="choice" icon={ListFilter} title="여러 선택지 중 하나 고르기" desc="미리 정한 항목 중 가장 적절한 유형을 선택합니다."
              question="이 요청은 어떤 종류의 업무인가요?"
              example={<><p className="text-sm text-muted">선택지</p>
                <div className="mt-1 flex flex-wrap gap-1.5">{["학과 행정", "연구 행정", "수업 행정", "학생 지원", "시설·IT"].map((c, i) => <span key={c} className={`rounded-full px-2.5 py-1 text-xs font-semibold ${i === 0 ? "bg-navy text-white" : "bg-ivory text-ink ring-1 ring-line"}`}>{c}</span>)}</div>
                <p className="mt-3 text-sm text-muted">결과 예시</p><p className="text-2xl font-bold text-navy">학과 행정</p></>}
              practice="이 앱에서는 6가지 업무 유형 중 하나를 choice로 고릅니다." />
            <MethodCard tag="score" icon={BarChart3} title="정해진 기준에 따라 평가하기" desc="기준표를 이용해 자료의 수준이나 정도를 평가합니다."
              question="이 업무는 얼마나 시급한가요?"
              example={<><ul className="space-y-1 text-sm">{["0: 여유 있음", "1: 일반 업무", "2: 빠른 확인 필요", "3: 긴급 검토 필요"].map((l) => <li key={l} className="rounded-lg bg-ivory px-3 py-1.5">{l}</li>)}</ul>
                <p className="mt-3 text-sm leading-relaxed">AI는 각 수준에 대한 확률을 바탕으로 점수를 계산합니다. 그래서 점수가 <b>1.87</b>처럼 소수일 수 있습니다.</p></>}
              practice="이 앱에서는 업무의 시급성을 score로 평가합니다." />
          </div>
          <p className="mt-3 text-center text-xs text-muted">카드 속 수치는 설명을 위한 가상 예시입니다.</p>
        </section>

        {/* 10-4 */}
        <section aria-labelledby="flow">
          <H2 id="flow" icon={ListChecks}>이 사이트에서는 어떻게 사용하나요?</H2>
          <ol className="flex flex-col gap-3 md:flex-row md:items-stretch">
            {[
              { icon: FileInput, t: "① 업무 입력", d: "행정업무 요청을 입력하거나 CSV 파일을 업로드합니다." },
              { icon: Cpu, t: "② AI 분석", d: "AI가 업무 유형, 정보 충분 여부, 시급성을 판단합니다." },
              { icon: Gauge, t: "③ 결과 확인", d: "분석 결과와 신뢰도를 표로 확인합니다." },
              { icon: UserCheck, t: "④ 교수님 최종 검토", d: "중요한 업무는 담당자가 판단하고 처리합니다." },
            ].map(({ icon: Icon, t, d }, i, arr) => (
              <li key={t} className="flex flex-1 flex-col items-center md:flex-row">
                <Card className="w-full flex-1 p-5 text-center md:h-full">
                  <span className="mx-auto grid h-12 w-12 place-items-center rounded-full bg-navy text-gold"><Icon className="h-6 w-6" /></span>
                  <p className="mt-3 font-bold text-navy">{t}</p>
                  <p className="mt-1 text-sm leading-relaxed text-muted">{d}</p>
                </Card>
                {i < arr.length - 1 && <ArrowRight aria-hidden className="my-1 h-6 w-6 rotate-90 text-gold md:mx-1 md:my-0 md:rotate-0" />}
              </li>
            ))}
          </ol>
        </section>

        {/* 10-5 */}
        <section aria-labelledby="pros">
          <H2 id="pros" icon={Zap}>Gemini Decisions API의 장점</H2>
          <div className="grid gap-4 sm:grid-cols-2">
            <Pro icon={Zap} t="빠른 판단" d="여러 판단 질문을 하나의 요청으로 처리하도록 설계되었습니다." />
            <Pro icon={FileStack} t="다양한 자료 활용" d="텍스트, 이미지, 음성, 동영상, PDF 등 다양한 자료를 분석할 수 있습니다." note="단, 현재 이 앱은 텍스트와 CSV 입력을 중심으로 지원합니다." />
            <Pro icon={Layers} t="여러 기준 적용" d="하나의 요청에 업무 유형, 정보 충분 여부, 시급성 등 여러 판단 기준을 적용할 수 있습니다." note="이 앱은 업무 한 건마다 6개의 판단 질문을 한 번에 보냅니다." />
            <Pro icon={ShieldCheck} t="신뢰도 제공" d="AI가 제공하는 신뢰도 정보를 참고하여 사람이 재검토할 대상을 구분할 수 있습니다." note="신뢰도는 정답률을 보장하는 수치가 아닙니다." />
          </div>
        </section>

        {/* 10-6 */}
        <section aria-labelledby="faq">
          <H2 id="faq" icon={ListChecks}>자주 묻는 질문</H2>
          <div className="space-y-2">{FAQ.map(([q, a], i) => <FaqItem key={q} n={i + 1} q={q} a={a} />)}</div>
        </section>

        {/* 10-7 / 10-8 / 11 */}
        <section className="space-y-6">
          <div className="rounded-3xl bg-navy px-6 py-10 text-center text-white sm:px-12">
            <p className="mx-auto max-w-3xl text-xl font-semibold leading-relaxed md:text-2xl">
              “AI 시대에 중요한 것은 모든 판단을 AI에 맡기는 것이 아니라, AI가 도울 수 있는 일과 사람이 책임져야 하는 일을 구분하는 것입니다.”
            </p>
            <Link to="/analyze" className="mt-8 inline-flex items-center gap-2 rounded-xl bg-gold px-6 py-3.5 font-semibold text-navy hover:brightness-105">
              직접 AI 업무 분석해 보기 <ArrowRight className="h-5 w-5" />
            </Link>
            <div className="mt-10 border-t border-white/15 pt-6">
              <p className="font-bold text-gold">필로소피 AI 교육</p>
              <p className="mt-1 text-white/80">“AI로 성장하고, 그 성장을 나눕니다.”</p>
            </div>
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            <ExtLink href={OFFICIAL_DOCS_URL} t="Gemini Decisions API 공식 문서" />
            <ExtLink href={AI_STUDIO_URL} t="Google AI Studio" />
          </div>
        </section>
      </div>
    </div>
  );
}

function H2({ id, icon: Icon, children }: { id: string; icon: typeof Sparkles; children: ReactNode }) {
  return <h2 id={id} className="mb-5 flex items-center gap-2.5 text-2xl font-bold text-navy"><Icon className="h-6 w-6 text-gold" />{children}</h2>;
}

function MethodCard({ tag, icon: Icon, title, desc, question, example, practice }: { tag: string; icon: typeof Sparkles; title: string; desc: string; question: string; example: ReactNode; practice: string }) {
  return (
    <Card className="flex flex-col p-6">
      <div className="flex items-center gap-2">
        <span className="grid h-10 w-10 place-items-center rounded-xl bg-navy text-gold"><Icon className="h-5 w-5" /></span>
        <span className="rounded-md bg-navy/8 px-2 py-0.5 font-mono text-sm font-bold text-navy">{tag}</span>
      </div>
      <h3 className="mt-4 text-lg font-bold text-navy">{title}</h3>
      <p className="mt-1 text-muted">{desc}</p>
      <p className="mt-4 text-sm font-semibold text-blue">예시 질문</p>
      <p className="mt-1 rounded-xl bg-blue-50 px-4 py-3 text-sm leading-relaxed">“{question}”</p>
      <div className="mt-4 flex-1">{example}</div>
      <div className="mt-5 border-t border-line pt-4">
        <p className="text-sm leading-relaxed text-ink/80">{practice}</p>
        <Link to="/analyze" className="mt-2 inline-flex items-center gap-1 text-sm font-semibold text-blue hover:text-navy">실습해 보기 <ArrowRight className="h-4 w-4" /></Link>
      </div>
    </Card>
  );
}

function Pro({ icon: Icon, t, d, note }: { icon: typeof Sparkles; t: string; d: string; note?: string }) {
  return (
    <Card className="flex gap-4 p-6">
      <span className="grid h-11 w-11 shrink-0 place-items-center rounded-xl bg-gold-50 text-navy ring-1 ring-gold/40"><Icon className="h-5 w-5" /></span>
      <div>
        <p className="font-bold text-navy">{t}</p>
        <p className="mt-1 leading-relaxed text-ink/80">{d}</p>
        {note && <p className="mt-2 text-sm text-muted">{note}</p>}
      </div>
    </Card>
  );
}

function FaqItem({ n, q, a }: { n: number; q: string; a: ReactNode }) {
  const [open, setOpen] = useState(false);
  return (
    <Card className="overflow-hidden">
      <button className="flex w-full items-center justify-between gap-4 px-5 py-4 text-left font-semibold text-navy hover:bg-ivory/60" aria-expanded={open} onClick={() => setOpen((v) => !v)}>
        <span><span className="mr-2 text-gold">Q{n}.</span>{q}</span>
        <ChevronDown className={`h-5 w-5 shrink-0 transition-transform ${open ? "rotate-180" : ""}`} />
      </button>
      {open && <div className="border-t border-line bg-ivory/50 px-5 py-4 leading-relaxed text-ink/90">{a}</div>}
    </Card>
  );
}

function ExtLink({ href, t }: { href: string; t: string }) {
  return (
    <a href={href} target="_blank" rel="noopener noreferrer" className="flex items-center justify-between gap-3 rounded-2xl bg-white px-5 py-4 ring-1 ring-line hover:ring-blue/40">
      <span><span className="block font-semibold text-navy">{t}</span><span className="text-xs text-muted break-all">{href}</span></span>
      <ExternalLink className="h-5 w-5 shrink-0 text-blue" />
    </a>
  );
}
