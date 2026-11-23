import { useState } from "react";
import { KeyRound, PlugZap, FlaskConical, Lock } from "lucide-react";
import { useStore } from "../context/AppStore";
import { setAccessCode, getAccessCode } from "../services/api";
import { Alert, Button } from "./ui";

/** 서버·API 키·접속 코드 상태를 쉬운 말로 알려 줍니다. */
export default function StatusBanner() {
  const { health, healthError, refreshHealth } = useStore();
  const [code, setCode] = useState(getAccessCode());

  if (healthError)
    return (
      <Alert tone="error" icon={<PlugZap className="h-5 w-5" />} title="분석 서버에 연결하지 못했습니다.">
        <p>{healthError}</p>
        <Button size="sm" variant="secondary" className="mt-2" onClick={refreshHealth}>다시 연결</Button>
      </Alert>
    );
  if (!health) return null;

  return (
    <div className="space-y-3">
      {!health.api_key_configured && (
        <Alert tone="warn" icon={<KeyRound className="h-5 w-5" />} title="아직 Gemini API 키가 설정되지 않았습니다.">
          실제 AI 분석을 하려면 관리자가 서버의 <code className="rounded bg-white/70 px-1">GEMINI_API_KEY</code>를 설정해야 합니다(이용 방법 페이지 참고).
          {health.demo_mode_enabled && (
            <span className="mt-1 flex items-center gap-1"><FlaskConical className="h-4 w-4" />그동안 <b>모의 분석</b>으로 화면을 체험해 볼 수 있습니다. 모의 결과는 실제 AI 판단이 아닙니다.</span>
          )}
        </Alert>
      )}
      {health.auth_required && (
        <Alert tone="info" icon={<Lock className="h-5 w-5" />} title="이 서버는 접속 코드가 필요합니다.">
          <form className="mt-2 flex flex-wrap gap-2" onSubmit={(e) => { e.preventDefault(); setAccessCode(code.trim()); }}>
            <input type="password" value={code} onChange={(e) => setCode(e.target.value)} placeholder="관리자에게 받은 접속 코드" aria-label="접속 코드"
              className="min-w-0 flex-1 rounded-lg border border-line bg-white px-3 py-2 text-sm" />
            <Button size="sm" type="submit">저장</Button>
          </form>
        </Alert>
      )}
    </div>
  );
}
