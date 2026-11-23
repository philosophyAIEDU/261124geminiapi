"""실제 Gemini Decisions API 연결 점검 스크립트.

사용법 (backend 폴더에서):
    .venv/bin/python scripts/check_real_api.py

GEMINI_API_KEY 가 없으면 '실행하지 않음'으로 종료합니다(성공으로 표시하지 않음).
가상 업무 3건만 보냅니다. 소량의 API 사용 요금이 발생할 수 있습니다.
"""

import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import load_settings  # noqa: E402
from app.decisions import DecisionsService  # noqa: E402
from app.sample_data import SAMPLE_TASKS  # noqa: E402
from app.schemas import TaskIn  # noqa: E402


async def main() -> int:
    s = load_settings()
    if not s.api_key_configured:
        print("[실행하지 않음] GEMINI_API_KEY 가 설정되지 않아 실제 API 테스트를 건너뜁니다.")
        return 2
    svc = DecisionsService(s)
    picks = [SAMPLE_TASKS[i] for i in (0, 2, 9)]  # 가상 데이터 3건
    results = await svc.analyze_many([TaskIn(**t) for t in picks])
    ok = True
    for r in results:
        print(f"\n── {r.id} [{r.status}] {r.text}")
        if r.status != "ok":
            ok = False
            print("   오류:", r.error.code, r.error.message)
            continue
        a = r.answers
        print("   noul  정보 충분 P(예) =", a.info_sufficient.noul, "conf", a.info_sufficient.confidence)
        print("   noul  민감정보 P(예)  =", a.sensitive_info.noul)
        print("   choice 유형 =", a.category.choice, json.dumps(a.category.probabilities, ensure_ascii=False))
        print("   score 시급성 =", a.urgency.score, json.dumps(a.urgency.probabilities))
    print("\n[결과]", "실제 API 호출 성공" if ok else "일부 실패 — 위 오류 확인")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
