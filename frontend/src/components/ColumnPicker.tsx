import { useState } from "react";
import { Columns3, ShieldAlert } from "lucide-react";
import type { CsvParseResponse } from "../types";
import { Alert, Button } from "./ui";

/**
 * 메일·LMS·공문 목록처럼 '업무 내용' 열이 없는 파일에서
 * 업무 내용으로 쓸 열을 고르게 합니다. 개인정보가 담겼을 법한 열은 표시하고 기본 선택에서 뺍니다.
 */
export default function ColumnPicker({
  fileName, info, busy, onConfirm, onCancel,
}: {
  fileName: string;
  info: CsvParseResponse;
  busy: boolean;
  onConfirm: (columns: string[]) => void;
  onCancel: () => void;
}) {
  const headers = info.headers ?? [];
  const sensitive = new Set(info.sensitive_columns ?? []);
  const [picked, setPicked] = useState<string[]>(info.suggested_columns ?? []);
  const toggle = (h: string) => setPicked((p) => (p.includes(h) ? p.filter((x) => x !== h) : [...p, h]));
  const ordered = headers.filter((h) => picked.includes(h));
  const pickedSensitive = ordered.filter((h) => sensitive.has(h));
  const sample = info.sample_rows?.[0] ?? [];

  const preview = ordered
    .map((h) => [h, sample[headers.indexOf(h)] ?? ""] as const)
    .filter(([, v]) => v)
    .map(([h, v]) => (ordered.length > 1 ? `${h}: ${v}` : v))
    .join(" / ");

  return (
    <div className="mt-5 rounded-2xl bg-white p-5 ring-1 ring-blue/30">
      <p className="flex items-center gap-2 font-bold text-navy"><Columns3 className="h-5 w-5 text-blue" />업무 내용으로 쓸 열을 골라 주세요</p>
      <p className="mt-1 text-sm leading-relaxed text-muted">
        <b>{fileName}</b>에는 ‘업무 내용’ 열이 없어요. 메일·LMS·공문 목록처럼 내려받은 파일 그대로 쓸 수 있도록,
        어떤 열을 AI에게 보낼지 직접 고르시면 됩니다. 여러 개를 고르면 ‘열 이름: 값’으로 이어 붙여 보냅니다.
      </p>

      <ul className="mt-4 grid gap-2 sm:grid-cols-2">
        {headers.map((h, i) => {
          const isSensitive = sensitive.has(h);
          const on = picked.includes(h);
          return (
            <li key={h}>
              <label className={`flex cursor-pointer items-start gap-3 rounded-xl px-3 py-2.5 ring-1 ${on ? (isSensitive ? "bg-rose-50 ring-rose-300" : "bg-blue-50 ring-blue/40") : "bg-ivory/60 ring-line"}`}>
                <input type="checkbox" className="mt-1 h-4 w-4 accent-navy" checked={on} onChange={() => toggle(h)} />
                <span className="min-w-0">
                  <span className="flex flex-wrap items-center gap-1.5 text-sm font-semibold text-ink">
                    {h}
                    {isSensitive && <span className="inline-flex items-center gap-0.5 rounded-full bg-rose-100 px-1.5 text-[11px] font-semibold text-rose-700"><ShieldAlert className="h-3 w-3" />개인정보 주의</span>}
                  </span>
                  <span className="block truncate text-xs text-muted">{sample[i] ? `예: ${sample[i]}` : "(첫 줄이 비어 있음)"}</span>
                </span>
              </label>
            </li>
          );
        })}
      </ul>

      {pickedSensitive.length > 0 && (
        <div className="mt-3">
          <Alert tone="error" icon={<ShieldAlert className="h-5 w-5" />} title="개인정보가 들어 있을 수 있는 열을 골랐습니다.">
            {pickedSensitive.join(", ")} 열은 이름·주소·학번 같은 개인정보일 수 있어요. 업무 판단에 꼭 필요하지 않다면 빼 주세요. 고른 열의 내용은 Google Gemini API로 전송됩니다.
          </Alert>
        </div>
      )}

      {preview && (
        <div className="mt-3 rounded-xl bg-ivory p-3 text-sm">
          <p className="text-xs font-semibold text-muted">첫 줄이 AI에게 이렇게 전달됩니다</p>
          <p className="mt-1 leading-relaxed">{preview}</p>
        </div>
      )}

      <div className="mt-4 flex flex-wrap gap-2">
        <Button onClick={() => onConfirm(ordered)} disabled={!ordered.length || busy}>이 열로 불러오기</Button>
        <Button variant="ghost" onClick={onCancel} disabled={busy}>취소</Button>
      </div>
    </div>
  );
}
