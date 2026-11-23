import { useEffect, useState } from "react";
import { NavLink, Outlet, useLocation } from "react-router-dom";
import { Menu, X, GraduationCap } from "lucide-react";

const NAV = [
  { to: "/", label: "홈", end: true },
  { to: "/analyze", label: "AI 업무 분석" },
  { to: "/results", label: "분석 결과" },
  { to: "/learn", label: "Gemini Decisions API 알아보기" },
  { to: "/guide", label: "이용 방법" },
];

export default function Layout() {
  const [open, setOpen] = useState(false);
  const { pathname } = useLocation();
  useEffect(() => { setOpen(false); window.scrollTo(0, 0); }, [pathname]);

  const link = ({ isActive }: { isActive: boolean }) =>
    `rounded-lg px-3 py-2 text-[15px] font-medium transition-colors ${isActive ? "bg-navy/8 text-navy" : "text-ink/80 hover:bg-navy/5 hover:text-navy"}`;

  return (
    <div className="flex min-h-screen flex-col">
      <a href="#main" className="sr-only focus:not-sr-only focus:fixed focus:left-2 focus:top-2 focus:z-50 focus:rounded focus:bg-white focus:p-2">본문으로 건너뛰기</a>
      <header className="sticky top-0 z-30 border-b border-line bg-ivory/90 backdrop-blur">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between gap-4 px-4 sm:px-6">
          <NavLink to="/" className="flex items-center gap-2.5 font-bold text-navy">
            <span className="grid h-9 w-9 place-items-center rounded-xl bg-navy text-gold"><GraduationCap className="h-5 w-5" /></span>
            <span className="text-[17px] sm:text-lg">교수님 AI 행정 도우미</span>
          </NavLink>
          <nav className="hidden items-center gap-1 lg:flex" aria-label="주 메뉴">
            {NAV.map((n) => <NavLink key={n.to} to={n.to} end={n.end} className={link}>{n.label}</NavLink>)}
          </nav>
          <div className="flex items-center gap-2">
            <span className="hidden text-xs font-semibold tracking-wide text-gold sm:inline">필로소피 AI 교육</span>
            <button className="rounded-lg p-2 text-navy hover:bg-navy/5 lg:hidden" onClick={() => setOpen((v) => !v)} aria-label={open ? "메뉴 닫기" : "메뉴 열기"} aria-expanded={open}>
              {open ? <X className="h-6 w-6" /> : <Menu className="h-6 w-6" />}
            </button>
          </div>
        </div>
        {open && (
          <nav className="border-t border-line bg-ivory px-4 py-3 lg:hidden" aria-label="모바일 메뉴">
            <div className="flex flex-col gap-1">
              {NAV.map((n) => <NavLink key={n.to} to={n.to} end={n.end} className={link}>{n.label}</NavLink>)}
              <span className="px-3 pt-2 text-xs font-semibold text-gold">필로소피 AI 교육</span>
            </div>
          </nav>
        )}
      </header>

      <main id="main" className="flex-1"><Outlet /></main>

      <footer className="mt-16 border-t border-line bg-navy text-white/80">
        <div className="mx-auto grid max-w-7xl gap-6 px-4 py-10 sm:px-6 md:grid-cols-2">
          <div>
            <p className="font-bold text-white">교수님 AI 행정 도우미</p>
            <p className="mt-2 text-sm leading-relaxed">AI가 결정을 대신하는 것이 아니라, 반복적인 판단과 분류를 도와 교수님이 교육과 연구에 더 집중할 수 있도록 합니다.</p>
          </div>
          <div className="md:text-right">
            <p className="font-bold text-gold">필로소피 AI 교육</p>
            <p className="mt-2 text-sm">AI로 성장하고, 그 성장을 나눕니다.</p>
            <p className="mt-4 text-xs text-white/50">실제 학생 개인정보나 비공개 자료는 입력하지 마세요. 입력한 내용은 분석을 위해 Google Gemini API로 전송됩니다.</p>
          </div>
        </div>
      </footer>
    </div>
  );
}
