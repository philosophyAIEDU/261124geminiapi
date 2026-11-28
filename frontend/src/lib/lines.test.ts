import { describe, expect, it } from "vitest";
import { splitTaskLines } from "./lines";

describe("splitTaskLines", () => {
  it("strips bullets/numbers and blank lines", () => {
    const raw = "- 연구재단 보고서 수요일 마감\n\n• 조교한테 출석부 정리 부탁\r\n1. 302호 프로젝터 또 안 됨\n가) 학과 MT 참석 여부 회신\n☐ 추천서 작성\n  ";
    expect(splitTaskLines(raw)).toEqual([
      "연구재단 보고서 수요일 마감", "조교한테 출석부 정리 부탁", "302호 프로젝터 또 안 됨", "학과 MT 참석 여부 회신", "추천서 작성",
    ]);
  });
  it("turns table cells copied from Word/Excel into ' / '", () => {
    expect(splitTaskLines("시간강사 배정안 교무처 협의\t학과장\t12월 4일\n\t\t\n담당 교과목 개편 의견서 작성\t전체 교수\t1월 29일\t"))
      .toEqual(["시간강사 배정안 교무처 협의 / 학과장 / 12월 4일", "담당 교과목 개편 의견서 작성 / 전체 교수 / 1월 29일"]);
  });
  it("keeps negative numbers / dates inside text", () => {
    expect(splitTaskLines("12월 2일까지 제출")).toEqual(["12월 2일까지 제출"]);
  });
});
