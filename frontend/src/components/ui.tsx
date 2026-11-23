import { useEffect, useId, useRef, useState, type ButtonHTMLAttributes, type ReactNode } from "react";
import { CircleHelp, X } from "lucide-react";

type Variant = "primary" | "secondary" | "ghost" | "gold" | "danger";
const VARIANTS: Record<Variant, string> = {
  primary: "bg-navy text-white hover:bg-navy-700 shadow-sm",
  secondary: "bg-white text-navy ring-1 ring-inset ring-navy/20 hover:bg-blue-50",
  ghost: "text-navy hover:bg-navy/5",
  gold: "bg-gold text-navy hover:brightness-105 shadow-sm",
  danger: "bg-white text-rose-700 ring-1 ring-inset ring-rose-300 hover:bg-rose-50",
};

export function Button({
  variant = "primary", size = "md", className = "", children, ...rest
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant; size?: "sm" | "md" | "lg" }) {
  const sz = size === "lg" ? "px-6 py-3.5 text-base" : size === "sm" ? "px-3 py-1.5 text-sm" : "px-4 py-2.5 text-[15px]";
  return (
    <button
      className={`inline-flex items-center justify-center gap-2 rounded-xl font-semibold transition-colors disabled:cursor-not-allowed disabled:opacity-50 ${sz} ${VARIANTS[variant]} ${className}`}
      {...rest}
    >
      {children}
    </button>
  );
}

export function Card({ className = "", children }: { className?: string; children: ReactNode }) {
  return <div className={`rounded-2xl bg-white ring-1 ring-line shadow-[0_1px_2px_rgba(23,59,96,0.04)] ${className}`}>{children}</div>;
}

export function Badge({ className = "", children }: { className?: string; children: ReactNode }) {
  return (
    <span className={`inline-flex items-center gap-1 whitespace-nowrap rounded-full px-2.5 py-0.5 text-xs font-semibold ring-1 ring-inset ${className}`}>
      {children}
    </span>
  );
}

export function PageHeader({ eyebrow, title, desc, children }: { eyebrow?: string; title: string; desc?: ReactNode; children?: ReactNode }) {
  return (
    <div className="mb-8 flex flex-col gap-4 md:flex-row md:items-end md:justify-between">
      <div>
        {eyebrow && <p className="mb-2 text-sm font-semibold tracking-wide text-blue">{eyebrow}</p>}
        <h1 className="text-2xl font-bold text-navy md:text-3xl">{title}</h1>
        {desc && <p className="mt-2 max-w-3xl text-muted leading-relaxed">{desc}</p>}
      </div>
      {children && <div className="flex flex-wrap gap-2">{children}</div>}
    </div>
  );
}

/** 클릭하면 쉬운 설명을 보여주는 도움말 */
export function HelpTip({ title, children, label = "도움말" }: { title: string; children: ReactNode; label?: string }) {
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLSpanElement>(null);
  const id = useId();
  useEffect(() => {
    if (!open) return;
    const close = (e: MouseEvent | KeyboardEvent) => {
      if (e instanceof KeyboardEvent ? e.key === "Escape" : !ref.current?.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener("mousedown", close);
    document.addEventListener("keydown", close);
    return () => { document.removeEventListener("mousedown", close); document.removeEventListener("keydown", close); };
  }, [open]);
  return (
    <span ref={ref} className="relative inline-flex align-middle">
      <button
        type="button"
        aria-label={`${title} ${label}`}
        aria-expanded={open}
        aria-controls={id}
        onClick={(e) => { e.stopPropagation(); setOpen((v) => !v); }}
        className="rounded-full p-0.5 text-blue/80 hover:text-navy"
      >
        <CircleHelp className="h-4 w-4" />
      </button>
      {open && (
        <span
          id={id}
          role="dialog"
          onClick={(e) => e.stopPropagation()}
          className="absolute left-1/2 top-7 z-40 w-72 max-w-[80vw] -translate-x-1/2 rounded-xl bg-white p-4 text-left text-sm font-normal leading-relaxed text-ink shadow-xl ring-1 ring-line"
        >
          <span className="mb-1 block font-semibold text-navy">{title}</span>
          {children}
        </span>
      )}
    </span>
  );
}

export function Modal({ open, onClose, title, children, wide }: { open: boolean; onClose: () => void; title: ReactNode; children: ReactNode; wide?: boolean }) {
  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    document.addEventListener("keydown", onKey);
    const prev = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => { document.removeEventListener("keydown", onKey); document.body.style.overflow = prev; };
  }, [open, onClose]);
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center bg-navy/40 p-0 sm:items-center sm:p-4" onClick={onClose}>
      <div
        role="dialog"
        aria-modal="true"
        className={`max-h-[92vh] w-full overflow-y-auto rounded-t-2xl bg-ivory shadow-2xl sm:rounded-2xl ${wide ? "sm:max-w-3xl" : "sm:max-w-lg"}`}
        onClick={(e) => e.stopPropagation()}
      >
        <div className="sticky top-0 z-10 flex items-start justify-between gap-4 border-b border-line bg-ivory/95 px-5 py-4 backdrop-blur">
          <div className="text-lg font-bold text-navy">{title}</div>
          <button onClick={onClose} aria-label="닫기" className="rounded-lg p-1 text-muted hover:bg-navy/5"><X className="h-5 w-5" /></button>
        </div>
        <div className="px-5 py-5">{children}</div>
      </div>
    </div>
  );
}

export function ProbBar({ value, tone = "blue" }: { value: number; tone?: "blue" | "gold" | "navy" | "rose" }) {
  const color = { blue: "bg-blue", gold: "bg-gold", navy: "bg-navy", rose: "bg-rose-500" }[tone];
  return (
    <div className="h-2 w-full overflow-hidden rounded-full bg-navy/8" role="presentation">
      <div className={`h-full rounded-full ${color}`} style={{ width: `${Math.max(1, Math.min(100, value * 100))}%` }} />
    </div>
  );
}

export function Alert({ tone = "info", icon, title, children }: { tone?: "info" | "warn" | "error" | "success"; icon?: ReactNode; title?: ReactNode; children?: ReactNode }) {
  const styles = {
    info: "bg-blue-50 ring-blue/20 text-navy",
    warn: "bg-gold-50 ring-gold/40 text-[#6b4f12]",
    error: "bg-rose-50 ring-rose-300 text-rose-800",
    success: "bg-emerald-50 ring-emerald-300 text-emerald-800",
  }[tone];
  return (
    <div className={`flex gap-3 rounded-xl px-4 py-3 text-sm leading-relaxed ring-1 ${styles}`} role={tone === "error" ? "alert" : "status"}>
      {icon && <span className="mt-0.5 shrink-0">{icon}</span>}
      <div className="min-w-0">
        {title && <p className="font-semibold">{title}</p>}
        {children && <div className={title ? "mt-0.5" : ""}>{children}</div>}
      </div>
    </div>
  );
}
