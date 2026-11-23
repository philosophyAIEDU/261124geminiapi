import { AlertTriangle, CheckCircle2, FlaskConical, ShieldAlert, XCircle } from "lucide-react";
import type { CategoryId, Source } from "../types";
import { CATEGORY_LABELS, CATEGORY_STYLE } from "../lib/constants";
import { STATUS_LABEL, type ReviewStatus } from "../lib/evaluate";
import { Badge } from "./ui";

export function CategoryBadge({ id, edited }: { id: CategoryId; edited?: boolean }) {
  return <Badge className={CATEGORY_STYLE[id]}>{CATEGORY_LABELS[id]}{edited && <span className="font-normal opacity-70">· 수정</span>}</Badge>;
}

const STATUS_STYLE: Record<ReviewStatus, string> = {
  done: "bg-emerald-50 text-emerald-700 ring-emerald-600/25",
  error: "bg-rose-50 text-rose-700 ring-rose-500/30",
  needs_review: "bg-rose-50 text-rose-700 ring-rose-500/25",
  recheck: "bg-gold-50 text-amber-800 ring-gold/50",
  normal: "bg-blue-50 text-navy ring-blue/25",
};
const STATUS_ICON: Record<ReviewStatus, typeof CheckCircle2> = {
  done: CheckCircle2, error: XCircle, needs_review: ShieldAlert, recheck: AlertTriangle, normal: CheckCircle2,
};

export function StatusBadge({ status }: { status: ReviewStatus }) {
  const Icon = STATUS_ICON[status];
  return <Badge className={STATUS_STYLE[status]}><Icon className="h-3.5 w-3.5" />{STATUS_LABEL[status]}</Badge>;
}

const URG_STYLE = [
  "bg-slate-50 text-slate-600 ring-slate-300",
  "bg-blue-50 text-navy ring-blue/25",
  "bg-gold-50 text-amber-800 ring-gold/50",
  "bg-rose-50 text-rose-700 ring-rose-500/30",
];
export function UrgencyBadge({ level, label, needsCheck, edited }: { level: number; label: string; needsCheck?: boolean; edited?: boolean }) {
  if (needsCheck) return <Badge className="bg-white text-amber-800 ring-gold border-dashed">{label}</Badge>;
  return <Badge className={URG_STYLE[level] ?? URG_STYLE[1]}>{level}단계 · {label}{edited && <span className="font-normal opacity-70">· 수정</span>}</Badge>;
}

export function SourceBadge({ source }: { source: Source }) {
  if (source === "mock")
    return <Badge className="bg-gold-50 text-amber-900 ring-gold"><FlaskConical className="h-3.5 w-3.5" />모의 결과</Badge>;
  return <Badge className="bg-navy/5 text-navy ring-navy/20">Gemini</Badge>;
}
