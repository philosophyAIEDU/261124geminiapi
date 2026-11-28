/** 메모·회의록에서 복사한 여러 줄을 업무 목록으로 나눕니다(한 줄 = 업무 하나). */
export function splitTaskLines(raw: string): string[] {
  return raw
    .split(/\r?\n/)
    .map((l) =>
      l
        .replace(/^\s*(?:[-*•·▪▶☐☑✔✓□■○●◦]|\d{1,3}[.)]|[가-하][.)]|\(\d{1,3}\))\s*/u, "")
        .replace(/\t+/g, " / ") // 워드·엑셀 표에서 복사한 줄: 칸 사이를 ' / '로
        .replace(/\s{2,}/g, " ")
        .replace(/^(?:\s*\/\s*)+|(?:\s*\/\s*)+$/g, "")
        .trim(),
    )
    .filter((l) => l.length >= 2);
}
