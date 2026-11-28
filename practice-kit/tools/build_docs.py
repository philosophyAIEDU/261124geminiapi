"""실습 워크북과 촬영 큐시트(.docx)를 만듭니다.

실행:  python3 practice-kit/tools/build_docs.py
필요:  pip install python-docx
"""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

KIT = Path(__file__).resolve().parent.parent
IMG = KIT / "images"

GOLD = RGBColor(0xC1, 0x89, 0x00)
BROWN = RGBColor(0x34, 0x33, 0x2C)
RED = RGBColor(0xC0, 0x1C, 0x1C)
GRAY = RGBColor(0x6B, 0x6A, 0x63)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
FONT = "210 디딤고딕"

# ─────────────────────────── 공통 도우미 ───────────────────────────


def _font(run, size=10.5, bold=False, color=BROWN, italic=False):
    run.font.name = FONT
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rfonts.set(qn(attr), FONT)
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color
    return run


def _shade(cell, hex_fill):
    tcpr = cell._element.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_fill)
    tcpr.append(shd)


def _cell_borders(cell, color="D9D4C3", left=None):
    tcpr = cell._element.get_or_add_tcPr()
    borders = OxmlElement("w:tcBorders")
    for side in ("top", "left", "bottom", "right"):
        el = OxmlElement(f"w:{side}")
        if side == "left" and left:
            el.set(qn("w:val"), "single"); el.set(qn("w:sz"), "36"); el.set(qn("w:color"), left)
        else:
            el.set(qn("w:val"), "single"); el.set(qn("w:sz"), "4"); el.set(qn("w:color"), color)
        borders.append(el)
    tcpr.append(borders)


def _cell_margins(cell, top=80, bottom=80, left=120, right=120):
    tcpr = cell._element.get_or_add_tcPr()
    mar = OxmlElement("w:tcMar")
    for side, v in (("top", top), ("bottom", bottom), ("start", left), ("end", right)):
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:w"), str(v)); el.set(qn("w:type"), "dxa")
        mar.append(el)
    tcpr.append(mar)


def _keep_header_row(row):
    trpr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader"); el.set(qn("w:val"), "true")
    trpr.append(el)


def _fix_layout(t, widths_cm):
    """LibreOffice/Word 모두에서 열 너비가 지켜지도록 고정 레이아웃과 grid 너비를 씁니다."""
    tblpr = t._tbl.tblPr
    lay = OxmlElement("w:tblLayout"); lay.set(qn("w:type"), "fixed"); tblpr.append(lay)
    tw = OxmlElement("w:tblW"); tw.set(qn("w:w"), str(int(sum(widths_cm) * 567))); tw.set(qn("w:type"), "dxa")
    for old in tblpr.findall(qn("w:tblW")):
        tblpr.remove(old)
    tblpr.append(tw)
    grid = t._tbl.tblGrid
    for gc, w in zip(grid.findall(qn("w:gridCol")), widths_cm):
        gc.set(qn("w:w"), str(int(w * 567)))
    for i, w in enumerate(widths_cm):
        for cell in t.columns[i].cells:
            cell.width = Cm(w)


def _no_split(row):
    trpr = row._tr.get_or_add_trPr()
    trpr.append(OxmlElement("w:cantSplit"))


class Doc:
    def __init__(self, header_text: str, landscape=False):
        self.d = Document()
        st = self.d.styles["Normal"]
        st.font.name = FONT
        st.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
        st.font.size = Pt(10.5)
        st.font.color.rgb = BROWN
        pf = st.paragraph_format
        pf.line_spacing = 1.4
        pf.space_after = Pt(4)
        for name in ("Heading 1", "Heading 2", "Heading 3"):
            hs = self.d.styles[name]
            hs.font.name = FONT
            hs.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
        sec = self.d.sections[0]
        if landscape:
            sec.orientation = WD_ORIENT.LANDSCAPE
            sec.page_width, sec.page_height = Cm(29.7), Cm(21.0)
        else:
            sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
        sec.top_margin = sec.bottom_margin = Cm(2.2)
        sec.left_margin = sec.right_margin = Cm(1.9)
        self.width_cm = (29.7 if landscape else 21.0) - 3.8
        self._header_footer(header_text)

    def _header_footer(self, text):
        sec = self.d.sections[0]
        sec.different_first_page_header_footer = True
        hp = sec.header.paragraphs[0]
        hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        _font(hp.add_run(text), 8.5, color=GOLD)
        fp = sec.footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        _font(fp.add_run("필로소피 AI 교육  ·  "), 8.5, color=GRAY)
        run = fp.add_run()
        for tag, txt in (("begin", None), (None, "PAGE"), ("end", None)):
            if tag:
                el = OxmlElement("w:fldChar"); el.set(qn("w:fldCharType"), tag); run._r.append(el)
            else:
                el = OxmlElement("w:instrText"); el.set(qn("xml:space"), "preserve"); el.text = txt; run._r.append(el)
        _font(run, 8.5, color=GRAY)

    # 텍스트 ----------------------------------------------------------
    def p(self, text="", size=10.5, bold=False, color=BROWN, align=None, after=4, before=0, italic=False):
        para = self.d.add_paragraph()
        para.paragraph_format.space_after = Pt(after)
        para.paragraph_format.space_before = Pt(before)
        if align:
            para.alignment = align
        self._rich(para, text, size, bold, color, italic)
        return para

    def _rich(self, para, text, size=10.5, bold=False, color=BROWN, italic=False):
        """**굵게** 표기를 지원합니다."""
        parts = text.split("**")
        for i, part in enumerate(parts):
            if part:
                _font(para.add_run(part), size, bold or (i % 2 == 1), color, italic)

    def h1(self, text, eyebrow=None):
        if eyebrow:
            self.p(eyebrow, 9.5, True, GOLD, after=0, before=6)
        para = self.d.add_heading(level=1)
        para.paragraph_format.space_before = Pt(2 if eyebrow else 12)
        para.paragraph_format.space_after = Pt(4)
        _font(para.add_run(text), 19, True, BROWN)
        # 금색 밑줄
        ppr = para._p.get_or_add_pPr()
        bdr = OxmlElement("w:pBdr"); b = OxmlElement("w:bottom")
        b.set(qn("w:val"), "single"); b.set(qn("w:sz"), "12"); b.set(qn("w:space"), "4"); b.set(qn("w:color"), "C18900")
        bdr.append(b); ppr.append(bdr)
        return para

    def h2(self, text):
        para = self.d.add_heading(level=2)
        para.paragraph_format.space_before = Pt(12)
        para.paragraph_format.space_after = Pt(4)
        para.paragraph_format.keep_with_next = True
        _font(para.add_run("■ "), 12.5, True, GOLD)
        _font(para.add_run(text), 12.5, True, BROWN)
        return para

    def h3(self, text):
        para = self.d.add_heading(level=3)
        para.paragraph_format.space_before = Pt(8)
        para.paragraph_format.space_after = Pt(2)
        para.paragraph_format.keep_with_next = True
        _font(para.add_run(text), 11, True, GOLD)
        return para

    def bullets(self, items, size=10.5, mark="•"):
        for it in items:
            para = self.d.add_paragraph()
            para.paragraph_format.left_indent = Cm(0.6)
            para.paragraph_format.first_line_indent = Cm(-0.4)
            para.paragraph_format.space_after = Pt(2)
            _font(para.add_run(f"{mark} "), size, True, GOLD)
            self._rich(para, it, size)

    def checks(self, items, size=10.5):
        self.bullets(items, size, mark="☐")

    def steps(self, items, start=1):
        for i, it in enumerate(items, start):
            para = self.d.add_paragraph()
            para.paragraph_format.left_indent = Cm(0.8)
            para.paragraph_format.first_line_indent = Cm(-0.8)
            para.paragraph_format.space_after = Pt(3)
            _font(para.add_run(f" {i} "), 10, True, WHITE)
            rpr = para.runs[-1]._element.get_or_add_rPr()
            shd = OxmlElement("w:shd"); shd.set(qn("w:val"), "clear"); shd.set(qn("w:fill"), "C18900"); rpr.append(shd)
            _font(para.add_run("  "), 10.5)
            self._rich(para, it)

    # 상자 ------------------------------------------------------------
    def box(self, title, lines, kind="tip"):
        fill, edge, tcolor = {
            "tip": ("FBF4E3", "C18900", GOLD),
            "warn": ("FDECEC", "C01C1C", RED),
            "info": ("F3F2EE", "8A877C", BROWN),
            "goal": ("FFFFFF", "C18900", GOLD),
        }[kind]
        t = self.d.add_table(rows=1, cols=1)
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        c = t.rows[0].cells[0]
        c.width = Cm(self.width_cm)
        _shade(c, fill); _cell_borders(c, "E8E2CF" if kind != "warn" else "F2C4C4", left=edge); _cell_margins(c, 110, 110, 200, 160)
        _no_split(t.rows[0])
        para = c.paragraphs[0]
        para.paragraph_format.space_after = Pt(2)
        _font(para.add_run(title), 10.5, True, tcolor)
        for ln in lines:
            q = c.add_paragraph(); q.paragraph_format.space_after = Pt(1)
            self._rich(q, ln, 10)
        _fix_layout(t, [self.width_cm])
        self.d.add_paragraph().paragraph_format.space_after = Pt(2)

    def table(self, headers, rows, widths=None, size=9.5, header_fill="C18900", blank_height=None, center_cols=()):
        t = self.d.add_table(rows=1, cols=len(headers))
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = False
        widths = widths or [self.width_cm / len(headers)] * len(headers)
        hdr = t.rows[0]
        _keep_header_row(hdr)
        for i, h in enumerate(headers):
            c = hdr.cells[i]; c.width = Cm(widths[i])
            _shade(c, header_fill); _cell_borders(c, header_fill); _cell_margins(c)
            para = c.paragraphs[0]; para.paragraph_format.space_after = Pt(0)
            para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            _font(para.add_run(h), size, True, WHITE)
        for ri, row in enumerate(rows):
            r = t.add_row(); _no_split(r)
            if blank_height:
                r.height = Cm(blank_height)
            for i, val in enumerate(row):
                c = r.cells[i]; c.width = Cm(widths[i])
                _cell_borders(c); _cell_margins(c)
                if ri % 2 == 1:
                    _shade(c, "FAF8F2")
                para = c.paragraphs[0]; para.paragraph_format.space_after = Pt(0)
                para.paragraph_format.line_spacing = 1.25
                if i in center_cols:
                    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
                self._rich(para, str(val), size)
        _fix_layout(t, widths)
        self.d.add_paragraph().paragraph_format.space_after = Pt(2)
        return t

    def image(self, name, width_cm=None, caption=None):
        para = self.d.add_paragraph()
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        para.paragraph_format.space_after = Pt(1)
        para.paragraph_format.keep_with_next = bool(caption)
        para.add_run().add_picture(str(IMG / name), width=Cm(width_cm or self.width_cm))
        if caption:
            self.p(caption, 8.5, color=GRAY, align=WD_ALIGN_PARAGRAPH.CENTER, after=8, italic=True)

    def page_break(self):
        self.d.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    def save(self, path):
        self.d.save(str(path))
        print("saved", path)


MOCK_NOTE = "화면 예시 — ‘모의 분석’ 모드로 찍은 그림입니다. 실제 AI 분석에서는 ‘모의 결과’ 표시가 없고 숫자도 다릅니다."


def cover(doc: Doc, title, subtitle, kind):
    doc.p("", after=30)
    para = doc.d.add_paragraph(); para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    para.add_run().add_picture(str(IMG / "logo.jpg"), width=Cm(4.2))
    doc.p(kind, 11, True, GOLD, WD_ALIGN_PARAGRAPH.CENTER, after=6, before=18)
    doc.p(title, 26, True, BROWN, WD_ALIGN_PARAGRAPH.CENTER, after=8)
    doc.p(subtitle, 13, False, GRAY, WD_ALIGN_PARAGRAPH.CENTER, after=60)
    doc.p("필로소피 AI 교육", 13, True, GOLD, WD_ALIGN_PARAGRAPH.CENTER, after=2)
    doc.p("AI로 성장하고, 그 성장을 나눕니다.", 10.5, False, GRAY, WD_ALIGN_PARAGRAPH.CENTER, after=2)
    doc.p("유튜브 채널: 필로소피 AI 교육", 10, False, GRAY, WD_ALIGN_PARAGRAPH.CENTER, after=2)
    doc.p("2026. 11.", 10, False, GRAY, WD_ALIGN_PARAGRAPH.CENTER)
    doc.page_break()


# ─────────────────────────── 실습 워크북 ───────────────────────────


def build_workbook():
    doc = Doc("교수님 AI 행정 도우미 · 실습 워크북")
    cover(doc, "교수님 AI 행정 도우미\n실습 워크북", "Gemini Decisions API로 행정업무를 분류하고 판단해 보기", "영상과 함께 따라 하는 실습 자료")

    # 0. 안내 ------------------------------------------------------------
    doc.h1("이 워크북에 대하여", "시작하기")
    doc.p("이 워크북은 ‘교수님 AI 행정 도우미’ 사이트를 영상과 함께 직접 실습하기 위한 자료입니다. 코딩을 전혀 몰라도 따라 할 수 있도록 클릭 순서대로 정리했습니다.")
    doc.box("오늘의 학습 목표", [
        "① noul · choice · score 세 가지 판단 방식의 차이를 설명할 수 있다.",
        "② 행정업무를 직접 입력하거나 CSV 파일로 올려 AI 분석을 실행할 수 있다.",
        "③ 신뢰도와 검토 사유를 보고, 사람이 꼭 확인해야 할 업무를 골라낼 수 있다.",
        "④ AI가 도울 수 있는 일과 사람이 책임져야 하는 일을 구분할 수 있다.",
    ], "goal")
    doc.h2("실습 구성 (약 60~70분)")
    doc.table(["실습", "내용", "사용 자료", "시간"], [
        ["실습 1", "업무 한 건 직접 분석하기", "직접 입력", "10분"],
        ["실습 2", "AI보다 먼저 판단해 보기", "예시 데이터 10건 (사이트 내장)", "10분"],
        ["실습 3", "CSV로 여러 업무 한 번에 분석하기", "practice3_week_tasks.csv (15건)", "10분"],
        ["실습 4", "사람이 검토하고 수정하기", "실습 3 결과", "10분"],
        ["실습 5", "AI가 헷갈리는 요청 살펴보기", "practice5_edge_cases.csv (8건)", "10분"],
        ["실습 6", "민감정보 판단과 익명화", "practice6_privacy_fake.csv (4건)", "10분"],
        ["실습 7", "검토 기준 바꿔 보기", "설정 화면", "5분"],
        ["실습 8", "CSV로 내려받아 활용하기", "분석 결과", "5분"],
    ], [1.8, 6.5, 6.3, 2.6], center_cols=(0, 3))
    doc.h2("준비물")
    doc.bullets([
        "인터넷이 연결된 컴퓨터와 웹 브라우저 (크롬 또는 엣지 권장)",
        "사이트 주소 — 강사(관리자)가 안내합니다. 접속 코드가 필요한 경우 함께 받으세요.",
        "실습 파일 폴더 **실습파일** — 아래 파일이 들어 있습니다. (자세한 안내: 00_파일안내.txt)",
    ])
    doc.table(["파일", "용도", "건수"], [
        ["practice1_direct_input.txt", "직접 입력에 복사해 쓸 문장 모음 (실습 1, 실습 5 고쳐 쓰기)", "—"],
        ["practice2_sample_10.csv", "사이트에 내장된 예시 데이터와 같은 내용 (실습 2 참고용)", "10"],
        ["practice3_week_tasks.csv", "‘우리 학과의 한 주’ 가상 업무 (실습 3·4)", "15"],
        ["practice5_edge_cases.csv", "모호하거나 판단이 까다로운 요청 (실습 5)", "8"],
        ["practice6_privacy_fake.csv", "가상 개인정보가 들어 있는 요청 (실습 6)", "4"],
        ["template_my_tasks.xlsx / .csv", "내 업무를 적어 보는 빈 양식 (엑셀 → CSV UTF-8 저장 연습)", "—"],
        ["practice_cp949_encoding.csv", "예전 엑셀 형식(CP949)으로 저장한 파일 — 그래도 잘 읽히는지 확인", "2"],
        ["practice_no_text_column.csv", "‘업무 내용’ 열이 없는 파일 — 열 고르기 화면 체험", "2"],
        ["practice_error_*.csv / .xlsx", "일부러 틀리게 만든 파일 3개 — 빈 파일, 엑셀 파일, 101건 (오류 안내 체험)", "—"],
    ], [6.2, 9.0, 2.0], center_cols=(2,))
    doc.box("꼭 기억해 주세요", [
        "• 실습 파일은 모두 **가상 데이터**입니다. 실제 학생·교직원 정보는 절대 입력하지 마세요.",
        "• 입력한 내용은 분석을 위해 **Google Gemini API(외부 서버)로 전송**됩니다.",
        "• AI 판단은 확률에 기반하므로 **실행할 때마다, 사람마다 결과가 조금씩 다를 수 있습니다.** 이 워크북에는 ‘정답’을 적지 않았습니다.",
        "• 워크북의 화면 그림은 ‘모의 분석’ 모드로 찍은 예시라서, 실제 분석 결과의 숫자와 다릅니다.",
    ], "warn")

    # 1. 개념 -----------------------------------------------------------
    doc.h1("시작 전 5분 개념 정리", "개념")
    doc.p("Gemini Decisions API는 글을 쓰는 AI가 아니라, **정해진 기준표를 가지고 자료를 판단하는 AI 분류 도우미**입니다. 판단 방식은 세 가지입니다.")
    doc.table(["판단 방식", "하는 일", "결과 모양", "이 사이트에서 쓰는 곳"], [
        ["**noul**", "예 / 아니요 판단", "‘예’일 확률 (예: 85%)", "정보 충분 여부, 기한·영향 정보, 모호함, 민감정보 가능성"],
        ["**choice**", "여러 선택지 중 하나 고르기", "선택지별 확률 → 가장 높은 것 선택", "6가지 업무 유형"],
        ["**score**", "기준표로 정도 평가", "0~3 사이 연속 점수 (예: 1.87) + 단계별 확률", "시급성"],
    ], [2.4, 3.8, 5.0, 6.0])
    doc.image("s15_learn_methods.png", 12, "사이트의 ‘Gemini Decisions API 알아보기’ 메뉴에서도 같은 내용을 볼 수 있습니다.")
    doc.h2("업무 유형 6가지 (choice)")
    doc.table(["업무 유형", "해당하는 업무 예시"], [
        ["학과 행정", "학과 회의, 학과 행사, 학과 운영 문서, 학과 구성원 간 행정 요청"],
        ["수업 행정", "강의계획서, 수업 일정, 강의 운영 자료, 교육과정 관련 서류"],
        ["연구 행정", "연구비 증빙, 연구 과제 서류, 연구 협약, 연구 보고서 제출"],
        ["학생 지원", "수강신청, 졸업 요건, 학적 관련 문의, 학생 지원 요청"],
        ["시설·IT", "강의실 시설, 컴퓨터·프로젝터, 네트워크, LMS 기술 문제"],
        ["기타·검토 필요", "분류가 모호하거나, 여러 유형에 걸치거나, 내용이 부족한 요청"],
    ], [3.4, 13.8])
    doc.h2("시급성 4단계 (score)")
    doc.table(["단계", "이름", "기준"], [
        ["0", "여유 있음", "즉시 처리할 필요 없음, 기한이 충분히 남음, 지연 영향이 작음"],
        ["1", "일반 업무", "통상적인 일정에 따라 처리 가능"],
        ["2", "빠른 확인 필요", "비교적 가까운 기한, 수업·연구 일정에 영향 가능"],
        ["3", "긴급 검토 필요", "기한 임박 또는 지남, 수업·학과 업무 중단 가능성"],
    ], [1.4, 3.4, 12.4], center_cols=(0,))
    doc.p("score는 ‘단계별 확률 × 단계 번호’를 더한 **연속 점수**라서 2가 아니라 1.87처럼 나올 수 있습니다. 화면의 ‘단계’는 확률이 가장 높은 단계입니다.", 10)
    doc.h2("신뢰도와 검토 구분")
    doc.p("신뢰도는 AI가 고른 답의 확률입니다. **정답률을 보장하는 숫자가 아닙니다.** 이 사이트는 업무 유형·정보 충분·시급성 신뢰도 중 **가장 낮은 값**을 종합 신뢰도로 씁니다.")
    doc.table(["종합 신뢰도", "검토 구분"], [
        ["80% 이상", "일반 검토"], ["60% 이상 ~ 80% 미만", "재확인 권장"], ["60% 미만", "사람 검토 필요"],
    ], [8.6, 8.6], center_cols=(0, 1))
    doc.box("신뢰도와 상관없이 ‘사람 검토 필요’가 되는 경우", [
        "입력이 모호할 때 · 필요한 정보가 부족할 때 · 민감정보 가능성이 있을 때 · 업무 유형이 ‘기타·검토 필요’일 때 · "
        "구체적인 기한·영향 근거 없이 높은 시급성이 나왔을 때(→ ‘추가 확인 필요’) · 분석 오류가 났을 때",
        "※ 80% / 60%는 이 사이트의 초기 운영 기준이며, 실제 데이터로 검증된 정확도 기준이 아닙니다.",
    ], "info")
    doc.page_break()

    # 실습 1 -----------------------------------------------------------
    doc.h1("업무 한 건 직접 분석하기", "실습 1 · 10분")
    doc.p("입력 → 분석 → 결과 확인의 흐름을 한 번 경험해 봅니다.")
    doc.steps([
        "화면 위쪽 메뉴에서 **AI 업무 분석**을 누릅니다.",
        "**직접 입력** 탭에서 **예시 업무 불러오기**를 누르거나 아래 문장을 그대로 입력합니다.",
    ])
    doc.box("입력할 문장", ["다음 주 수요일까지 학과 회의 자료를 제출해야 합니다. 아직 연구실별 자료가 모두 취합되지 않았습니다."], "info")
    doc.image("s03_direct_input.png", 8.5)
    doc.steps(start=3, items=[
        "아래쪽 **분석 전에 꼭 확인해 주세요** 안내를 읽고 확인란에 체크합니다.",
        "**AI로 업무 분석하기** 버튼을 누릅니다. 진행 막대가 끝까지 차면 **분석 결과 보기**를 누릅니다.",
        "결과 표에서 업무를 한 번 눌러 **상세 화면**을 엽니다.",
    ])
    doc.image("s04_privacy_run.png", 9, MOCK_NOTE)
    doc.box("버튼이 회색이라 눌리지 않아요", [
        "서버에 API 키가 아직 설정되지 않은 상태입니다. 강사(관리자)에게 알려 주세요.",
        "화면만 체험하려면 **모의 분석으로 체험하기**를 누르세요. 결과에 ‘모의 결과’가 표시되며, 실제 AI 판단이 아닙니다.",
    ], "tip")
    doc.h2("기록해 보세요")
    doc.table(["항목", "AI 결과", "내 생각과 같나요?"], [
        ["업무 유형 (choice)", "", ""], ["정보 충분 여부 (noul)", "", ""], ["시급성 점수와 단계 (score)", "", ""],
        ["종합 신뢰도", "", ""], ["검토 상태", "", ""],
    ], [5.6, 6.0, 5.6], blank_height=0.9)
    doc.checks(["시급성 점수가 정수가 아니라 소수로 나오는 것을 확인했다.", "상세 화면에서 업무 유형 후보별 확률을 확인했다."])
    doc.page_break()

    # 실습 2 -----------------------------------------------------------
    doc.h1("AI보다 먼저 판단해 보기", "실습 2 · 10분")
    doc.p("AI 결과를 보기 전에 **내 판단을 먼저 적는 것**이 이 실습의 핵심입니다. 그래야 AI와 내가 다른 부분이 보입니다.")
    doc.steps([
        "분석하기 전에 아래 표의 **내 예상** 두 칸을 먼저 채웁니다. (유형은 줄임말로: 학과·수업·연구·학생·시설·기타)",
        "**AI 업무 분석 → 예시 데이터** 탭을 열고 확인란 체크 후 분석합니다.",
        "결과 표를 보며 **AI** 두 칸을 채우고, 일치 여부를 ○ / △ / × 로 표시합니다.",
    ])
    sample = [
        ("001", "학과 회의 자료 제출(다음 주 수요일), 연구실 자료 미취합"), ("002", "연구비 증빙 영수증 누락, 보완 요청"),
        ("003", "내일 오전 강의 프로젝터 고장"), ("004", "다음 학기 강의계획서 기한 내 제출"),
        ("005", "학생 수강신청 오류 문의"), ("006", "다음 달 학과 행사 참석 여부 조사"),
        ("007", "공동연구 협약 서류 검토 요청"), ("008", "진행 중 온라인 수업 LMS 동영상 재생 오류"),
        ("009", "학생 졸업 요건 확인 문의"), ("010", "‘중요한 자료 빨리 확인’ — 구체적 설명 없음"),
    ]
    doc.table(["ID", "업무 요약", "내 예상\n유형", "내 예상\n시급성", "AI\n유형", "AI\n시급성", "일치"],
              [[i, s, "", "", "", "", ""] for i, s in sample], [1.2, 6.6, 1.9, 1.9, 1.9, 1.9, 1.8], size=9, blank_height=0.85, center_cols=(0,))
    doc.h2("생각해 보기")
    doc.bullets([
        "010번 요청을 AI는 어떻게 처리했나요? 사람이라면 어떻게 처리할까요?",
        "나와 AI의 판단이 달랐던 업무는 무엇인가요? 누구의 판단이 더 적절하다고 생각하나요? 그 이유는?",
        "같은 학과 동료와 ‘내 예상’ 칸을 비교해 보세요. 사람끼리도 판단이 다를 수 있습니다.",
    ])
    doc.box("정답표가 없는 이유", ["행정업무의 분류와 시급성은 학과 사정에 따라 달라집니다. 이 실습의 목적은 정답 맞히기가 아니라 **AI와 내 판단이 다른 지점을 찾는 것**입니다."], "tip")
    doc.page_break()

    # 실습 3 -----------------------------------------------------------
    doc.h1("CSV로 여러 업무 한 번에 분석하기", "실습 3 · 10분")
    doc.p("가상의 ‘우리 학과의 한 주’ 업무 15건을 한 번에 분석하고, 결과 대시보드를 읽어 봅니다.")
    doc.h2("A. CSV 파일 형식 알아보기")
    doc.bullets([
        "첫 줄(머리글)에 **업무 내용** 열이 있으면 바로 읽습니다. 없으면 **업무 내용으로 쓸 열을 고르는 화면**이 나옵니다. **ID** 열은 없어도 됩니다(자동 생성).",
        "엑셀에서 만들었다면 **다른 이름으로 저장 → ‘CSV UTF-8(쉼표로 분리)’** 로 저장하세요.",
        "한 번에 최대 **100건**, 업무 한 건은 **2,000자** 이하, 파일 크기는 **1MB** 이하입니다.",
        "사이트의 **CSV 예시 파일 다운로드** 버튼으로 양식을 받을 수 있습니다.",
    ])
    doc.h2("B. 업로드하고 분석하기")
    doc.steps([
        "**AI 업무 분석 → CSV 업로드** 탭을 엽니다.",
        "**practice3_week_tasks.csv** 파일을 점선 상자에 끌어다 놓거나 **CSV 파일 선택**으로 고릅니다.",
        "‘15건을 불러왔습니다’와 미리보기 표를 확인합니다.",
        "확인란 체크 후 **AI로 업무 분석하기** → **분석 결과 보기**.",
    ])
    doc.image("s05_csv_upload.png", 7.5)
    doc.h2("C. 대시보드 읽기")
    doc.image("s07_stats.png", 17, MOCK_NOTE)
    doc.table(["카드", "의미", "내 결과(건)"], [
        ["전체 업무", "분석한 전체 건수", ""], ["학과 행정", "최종 업무 유형이 학과 행정인 건수", ""],
        ["연구·수업 행정", "연구 행정 + 수업 행정", ""], ["긴급 검토 필요", "최종 시급성 3단계이고 기한·영향 근거가 확인된 건수", ""],
        ["사람 검토 필요", "사람 검토가 필요한데 아직 검토 완료하지 않은 건수 (카드를 누르면 목록이 열립니다)", ""],
    ], [3.4, 10.8, 3.0], blank_height=0.75)
    doc.h2("D. 필터·검색·정렬 연습")
    doc.image("s09_table.png", 14.5, MOCK_NOTE)
    doc.checks([
        "**업무 유형** 필터에서 ‘시설·IT’만 골라 보기 → ____ 건",
        "**시급성** 필터에서 ‘추가 확인 필요’만 골라 보기 → ____ 건",
        "검색창에 ‘연구’를 입력해 보기 → ____ 건",
        "표 머리글의 **신뢰도**를 눌러 신뢰도가 낮은 업무부터 정렬하기 → 가장 낮은 업무 ID: ____",
        "행을 눌러 상세 화면 열어 보기",
    ])
    doc.h2("E. (선택) ‘업무 내용’ 열이 없는 파일 올려 보기")
    doc.p("**practice_no_text_column.csv**를 올려 보세요. ‘업무 내용’ 열이 없으면 오류 대신 **업무 내용으로 쓸 열을 고르는 화면**이 나옵니다. 메일함·LMS·공문 목록을 내려받은 파일을 그대로 쓸 때 이 화면을 씁니다. 아래 그림은 메일함 파일을 올렸을 때의 모습입니다(자세한 내용은 ‘교수님 자료 활용 가이드’).")
    doc.image("r02_column_picker_mail.png", 11)
    doc.p("그 밖에 **practice_error_empty.csv**(빈 파일), **practice_error_excel_file.xlsx**(엑셀 파일), **practice_error_101_rows.csv**(100건 초과)를 올리면 각각 쉬운 오류 안내가 나옵니다.", 10)
    doc.page_break()

    # 실습 4 -----------------------------------------------------------
    doc.h1("사람이 검토하고 수정하기", "실습 4 · 10분")
    doc.p("AI는 분류를 **제안**할 뿐입니다. 최종 판단과 책임은 담당자에게 있습니다. 실습 3의 결과로 이어서 진행합니다.")
    doc.steps([
        "결과 화면에서 **검토 필요 목록** 탭을 누릅니다.",
        "업무 하나를 눌러 상세 화면을 엽니다. 아래 네 가지를 차례로 살펴봅니다.",
    ])
    doc.image("s10a_quicktabs.png", 17)
    doc.table(["상세 화면 영역", "볼 것"], [
        ["choice · 업무 유형", "후보별 확률 막대 — 1등과 2등의 차이가 크면 확신, 비슷하면 애매한 요청"],
        ["score · 시급성", "연속 점수와 0~3단계별 확률"],
        ["noul 4개", "정보 충분, 기한·영향 정보, 모호함, 민감정보 가능성 — 각각 ‘예’일 확률"],
        ["사람 검토가 필요한 이유", "반환된 확률에 **이 사이트의 규칙**을 적용한 결과 (AI가 쓴 설명이 아님)"],
    ], [5.0, 12.2])
    doc.image("s11_detail.png", 11.5, MOCK_NOTE)
    doc.steps(start=3, items=[
        "**담당자 검토** 영역에서 필요하면 업무 유형과 시급성을 직접 고칩니다.",
        "메모를 남기고 **검토 완료**에 체크합니다.",
        "창을 닫고, 그 업무의 상태가 **검토 완료**로 바뀌고 ‘사람 검토 필요’ 카드 숫자가 줄었는지 확인합니다.",
    ])
    doc.image("s13_human_review.png", 10)
    doc.box("AI의 원래 판단은 지워지지 않습니다", [
        "고친 값에는 ‘· 수정’ 표시가 붙고, AI의 원래 판단은 따로 보관됩니다. CSV로 내려받으면 **AI 판단 열**과 **담당자 수정 열**이 나뉘어 저장됩니다.",
        "Gemini Decisions API는 판단 이유를 글로 주지 않고 확률만 돌려줍니다. 그래서 이 사이트는 설명을 지어내지 않습니다.",
    ], "tip")
    doc.h2("검토 기록표")
    doc.table(["ID", "AI 판단 (유형 / 시급성)", "내가 바꾼 내용", "바꾼 이유"], [["", "", "", ""]] * 3, [1.6, 5.0, 4.6, 6.0], blank_height=1.1)
    doc.page_break()

    # 실습 5 -----------------------------------------------------------
    doc.h1("AI가 헷갈리는 요청 살펴보기", "실습 5 · 10분")
    doc.p("**practice5_edge_cases.csv**(8건)를 업로드해 분석합니다. 새로 분석하면 기존 결과가 바뀌니, 이전 결과를 남기려면 먼저 CSV로 내려받거나 ‘기존 분석 결과에 이어서 추가하기’에 체크하세요.")
    doc.table(["ID", "요청", "살펴볼 점", "내가 본 결과"], [
        ["E01", "어제까지였던 연구 실적 보고서 제출을 놓쳤습니다. 늦게라도 제출할 수 있는지 확인이 필요합니다.", "기한이 이미 지났을 때 시급성은?", ""],
        ["E02", "학과 회의에서 연구비 집행 지침 변경, 강의실 배정 문제, 학생 장학금 추천을 함께 논의해야 합니다.", "여러 유형이 섞이면 확률이 어떻게 나뉘나?", ""],
        ["E03", "확인 부탁드립니다.", "내용이 거의 없을 때 정보 충분·모호함은?", ""],
        ["E04", "내년 2학기 교육과정 개편안 초안을 내년 3월까지 준비해야 합니다.", "기한이 먼 업무의 시급성은?", ""],
        ["E05", "지금 진행 중인 온라인 강의에서 화상회의 링크가 열리지 않는다는 학생 메시지가 계속 오고 있습니다.", "진행 중인 수업 장애 — 유형과 시급성은?", ""],
        ["E06", "그 건 어떻게 되었나요? 지난번에 말씀드린 그 자료요.", "맥락이 없는 요청은?", ""],
        ["E07", "학생 상담 일정을 잡아야 합니다.", "대상·기한이 없을 때 정보 충분은?", ""],
        ["E08", "급합니다!!! 지금 바로 확인해 주세요!!!", "근거 없는 ‘급함’ — ‘추가 확인 필요’가 나오나?", ""],
    ], [1.2, 7.4, 4.6, 4.0], size=9, center_cols=(0,))
    doc.h2("고쳐 쓰기 연습")
    doc.p("AI가 확실하게 판단하지 못한 요청은 사람에게도 불친절한 요청입니다. E03이나 E06을 **무엇을 · 누가 · 언제까지 · 안 하면 어떤 영향**이 드러나게 고쳐 쓴 뒤, **직접 입력**으로 다시 분석해 신뢰도를 비교해 보세요.")
    doc.table(["", "요청 문장", "종합 신뢰도", "검토 상태"], [
        ["원래 문장", "", "", ""], ["고쳐 쓴 문장", "", "", ""],
    ], [2.6, 9.0, 2.8, 2.8], blank_height=1.4)
    doc.box("좋은 요청문의 네 가지", ["**무엇을**(업무 내용) · **누가/누구에게**(대상) · **언제까지**(기한) · **안 하면 어떤 영향**(중요도)"], "tip")

    # 실습 6 -----------------------------------------------------------
    doc.h1("민감정보 판단과 익명화", "실습 6 · 10분")
    doc.box("이 실습 파일의 개인정보는 모두 가짜입니다", [
        "‘김가상’, 학번 2099-000000, 010-0000-0000, ‘연구 참여자 A씨’는 존재하지 않는 가상 값입니다.",
        "실제 학생·연구 참여자의 정보로 이 실습을 하지 마세요.",
    ], "warn")
    doc.steps([
        "**practice6_privacy_fake.csv**(4건)를 업로드해 분석합니다.",
        "각 업무의 상세 화면에서 **noul · 민감정보 포함 가능성**의 ‘예일 확률’을 비교합니다.",
        "P01과 P04(P01을 익명화한 문장), P02와 P03을 짝지어 비교합니다.",
    ])
    doc.table(["ID", "요청 (가상)", "민감정보 ‘예일 확률’", "검토 상태"], [
        ["P01", "학생 김가상(학번 2099-000000)이 성적 정정을 요청했습니다. 연락처는 010-0000-0000입니다.", "", ""],
        ["P02", "연구 참여자 A씨의 건강 설문 원자료 파일을 공유해 달라는 요청을 받았습니다.", "", ""],
        ["P03", "학생 한 명이 수강신청 관련 문의를 남겼습니다.", "", ""],
        ["P04", "한 학생이 성적 정정 절차를 문의했습니다.", "", ""],
    ], [1.2, 9.4, 3.6, 3.0], size=9, center_cols=(0,))
    doc.box("가장 중요한 사실", [
        "분석 버튼을 누르는 순간 내용은 이미 외부(Google) 서버로 전송된 뒤입니다. AI의 민감정보 판단은 **사후 참고용**이며, 개인정보를 완벽하게 찾아내는 보안 장치가 아닙니다.",
        "개인정보 보호는 **입력하기 전에 익명화하는 것**에서 시작합니다. 기관의 개인정보 보호 규정도 꼭 확인하세요.",
    ], "warn")
    doc.h2("익명화 연습 (가상 문장)")
    doc.p("이름은 ‘한 학생’으로, 번호는 지우고, 점수는 ‘성적’으로, 원자료는 ‘자료 공유 요청’처럼 바꿔 보세요.", 10)
    doc.table(["원래 문장 (가상)", "익명화한 문장"], [
        ["가상대학교 홍길동 학생(학번 2099-111111)이 장학금 서류를 아직 내지 않았습니다.", ""],
        ["연구 참여자 B씨의 인터뷰 녹취록 원본을 보내 달라는 요청입니다.", ""],
        ["김가상 학생의 중간고사 점수 87점을 정정해 달라는 요청입니다.", ""],
    ], [8.6, 8.6], blank_height=1.2)
    doc.page_break()

    # 실습 7 -----------------------------------------------------------
    doc.h1("검토 기준 바꿔 보기", "실습 7 · 5분")
    doc.p("신뢰도 몇 % 이상이면 믿고, 몇 % 미만이면 사람이 볼지는 **기관이 정하는 정책**입니다. 기준을 바꾸면 결과가 어떻게 달라지는지 확인해 봅니다.")
    doc.steps([
        "분석 결과 화면 오른쪽 위 **검토 기준 설정**을 누릅니다.",
        "**사람 검토 기준**을 60% → 70%로 바꾸고 **저장**합니다.",
        "**분석 결과로 돌아가기** → ‘사람 검토 필요’ 카드 숫자를 기록합니다.",
        "다른 값으로도 해 본 뒤, 마지막에 **기본값으로 → 저장**을 눌러 원래대로 돌려 둡니다.",
    ])
    doc.image("s14_settings.png", 10.5)
    doc.table(["설정", "일반 검토 기준", "사람 검토 기준", "‘사람 검토 필요’ 건수"], [
        ["기본값", "80%", "60%", ""], ["변경 1", "80%", "70%", ""], ["변경 2", "90%", "75%", ""],
    ], [3.4, 4.4, 4.4, 5.0], blank_height=0.8, center_cols=(0, 1, 2, 3))
    doc.h2("생각해 보기")
    doc.bullets([
        "기준을 높이면 검토할 업무는 늘고 놓치는 실수는 줄어듭니다. 우리 학과에 맞는 균형점은 어디일까요?",
        "기준값은 실제 데이터로 정확도를 확인한 뒤 정하는 것이 바람직합니다. 어떤 데이터를 모으면 좋을까요?",
    ])

    # 실습 8 -----------------------------------------------------------
    doc.h1("CSV로 내려받아 활용하기", "실습 8 · 5분")
    doc.steps([
        "분석 결과 화면에서 **CSV 다운로드**를 누릅니다.",
        "내려받은 파일을 엑셀에서 엽니다. (한글이 깨지지 않는 UTF-8 BOM 형식입니다)",
        "엑셀의 **필터** 기능으로 ‘검토 완료 = 미완료’만 골라 봅니다.",
    ])
    doc.table(["열 묶음", "들어 있는 열"], [
        ["원본", "ID, 업무 내용"], ["분석 정보", "분석 방식(Gemini 또는 모의), 분석 상태"],
        ["AI 판단 (원래 값)", "AI 업무 유형·신뢰도, 정보 충분 여부·확률, 시급성 점수·단계·신뢰도, 민감정보 가능성, 종합 신뢰도"],
        ["검토", "검토 구분, 검토 사유(앱 규칙)"], ["담당자", "수정 업무 유형, 수정 시급성, 검토 완료, 메모"], ["오류", "오류 안내"],
    ], [4.2, 13.0])
    doc.box("알아 두면 좋아요", [
        "• 분석 결과는 서버에 저장되지 않아 **새로고침하면 사라집니다.** 꼭 CSV로 저장하세요.",
        "• ‘=’, ‘+’, ‘-’, ‘@’로 시작하는 칸 앞에 작은따옴표(')가 붙어 있을 수 있습니다. 엑셀 수식이 몰래 실행되지 않도록 한 안전 처리입니다.",
        "• 활용 예: 주간 업무 회의 전에 ‘사람 검토 필요’ 업무만 모아 함께 검토하기",
    ], "tip")
    doc.page_break()

    # 마무리 ------------------------------------------------------------
    doc.h1("돌아보기", "마무리")
    doc.h2("함께 이야기해 볼 질문")
    for i, q in enumerate([
        "오늘 AI 판단 중 가장 믿을 만했던 것과 가장 의심스러웠던 것은 무엇이었나요?",
        "신뢰도가 높았는데도 내 생각과 달랐던 업무가 있었나요? 그때 누구의 판단을 따라야 할까요?",
        "우리 학과에는 6가지 업무 유형이 잘 맞나요? 바꾸거나 더하고 싶은 유형이 있나요?",
        "AI 분류를 거치지 않고 처음부터 사람이 처리해야 하는 업무는 어떤 것일까요?",
        "AI의 판단 결과를 학생이나 동료에게 그대로 전달해도 될까요?",
    ], 1):
        doc.p(f"Q{i}. {q}", 10.5, True, after=1, before=4)
        doc.p("______________________________________________________________________________", 10, color=RGBColor(0xC8, 0xC4, 0xB5), after=2)
    doc.box("", ["“AI 시대에 중요한 것은 모든 판단을 AI에 맡기는 것이 아니라, AI가 도울 수 있는 일과 사람이 책임져야 하는 일을 구분하는 것입니다.”"], "goal")
    doc.h2("문제가 생겼을 때")
    doc.table(["이런 안내가 보이면", "이렇게 하세요"], [
        ["분석 서버에 연결하지 못했습니다", "인터넷 연결을 확인하고, 계속되면 강사(관리자)에게 알려 주세요."],
        ["API 키가 설정되지 않았습니다", "관리자가 서버에 API 키를 설정해야 합니다. 그동안은 모의 분석으로 체험할 수 있습니다."],
        ["일부 업무를 분석하지 못했습니다", "성공한 결과는 그대로 남아 있습니다. **실패한 업무만 다시 시도**를 누르세요."],
        ["사용 한도에 도달했습니다", "1분 정도 기다린 뒤 실패한 업무만 다시 시도하세요."],
        ["업무 내용으로 쓸 열을 골라 주세요", "오류가 아닙니다. 내 파일에서 업무 내용이 담긴 열(제목·본문 등)을 고르세요. ‘개인정보 주의’ 열은 빼세요."],
        ["한글이 깨져요 / 인코딩 오류", "엑셀에서 ‘CSV UTF-8(쉼표로 분리)’로 다시 저장하세요."],
    ], [6.4, 10.8])
    doc.h2("실습 완료 체크리스트")
    doc.checks([
        "noul · choice · score의 차이를 내 말로 설명할 수 있다.",
        "업무를 직접 입력해 분석하고 결과를 읽을 수 있다.",
        "CSV 파일을 올려 여러 업무를 한 번에 분석할 수 있다.",
        "필터·검색·정렬로 원하는 업무를 찾을 수 있다.",
        "검토 필요 목록에서 업무를 검토·수정하고 검토 완료 처리할 수 있다.",
        "신뢰도가 정답률이 아니라는 점을 이해했다.",
        "민감정보는 입력 전에 익명화해야 한다는 점을 이해했다.",
        "검토 기준을 바꾸면 결과가 어떻게 달라지는지 확인했다.",
        "분석 결과를 CSV로 내려받아 엑셀에서 열 수 있다.",
    ])
    doc.p("")
    doc.p("필로소피 AI 교육  ·  AI로 성장하고, 그 성장을 나눕니다.", 10, True, GOLD, WD_ALIGN_PARAGRAPH.CENTER, before=10)
    doc.save(KIT / "교수님_AI행정도우미_실습워크북.docx")


# ─────────────────────────── 촬영 큐시트 ───────────────────────────


def build_cue_sheet():
    doc = Doc("교수님 AI 행정 도우미 · 실습 영상 촬영 큐시트", landscape=True)
    cover(doc, "실습 영상 촬영 큐시트", "‘교수님 AI 행정 도우미’ 실습 영상 제작용 진행표", "촬영자용 자료")

    doc.h1("영상 개요", "기획")
    doc.table(["항목", "내용"], [
        ["대상", "코딩 경험이 없는 대학 교수님, 학과 행정 담당자"],
        ["목표 길이", "약 25~30분 (챕터로 나누어 필요한 부분만 볼 수 있게)"],
        ["함께 배포할 자료", "교수님AI행정도우미_실습자료.zip (실습 워크북 + 실습파일 폴더)"],
        ["핵심 메시지", "AI는 분류와 판단을 ‘제안’하고, 최종 결정과 책임은 사람이 진다."],
        ["제목 후보", "① 반복 행정업무, AI가 분류해 드립니다 — Gemini Decisions API 실습\n"
                   "② 코딩 없이 따라 하는 ‘교수님 AI 행정 도우미’ 실습 (noul·choice·score)\n"
                   "③ AI가 할 일, 사람이 할 일 — 행정업무 자동 분류 직접 해 보기"],
    ], [4.0, 21.9])

    doc.h1("촬영 전 체크리스트", "준비")
    doc.table(["구분", "확인할 것", "✔"], [
        ["API", "**실제 API 키로 촬영하는 것을 권장합니다.** 모의 분석으로 찍으면 화면 곳곳에 ‘모의 결과’ 배지가 보이므로, 그 경우 반드시 말과 자막으로 ‘연습용 모의 결과’라고 밝혀 주세요.", "☐"],
        ["보안", "**API 키가 화면에 절대 나오지 않게 하세요.** .env 파일을 여는 장면, AI Studio의 키 발급 화면은 녹화를 멈추거나 편집에서 가립니다.", "☐"],
        ["서버", "백엔드·프런트엔드를 미리 켜 두고, ‘AI 업무 분석’ 화면에 노란색 ‘API 키가 설정되지 않았습니다’ 안내가 없는지 확인합니다.", "☐"],
        ["초기화", "녹화 직전 브라우저를 새로고침해 이전 결과를 지웁니다. 검토 기준 설정은 ‘기본값으로 → 저장’.", "☐"],
        ["브라우저", "게스트(또는 시크릿) 창, 화면 확대 125%, 북마크바 숨김, 알림 끄기, 창 크기 1920×1080.", "☐"],
        ["파일", "실습 CSV 파일을 바탕화면의 ‘실습자료’ 폴더에 미리 모아 둡니다. 파일 탐색기 경로에 개인 이름이 보이지 않게 합니다.", "☐"],
        ["리허설", "전체 흐름을 한 번 돌려 실제 결과를 미리 확인합니다. **AI 결과는 실행할 때마다 조금씩 다를 수 있으니** 대본에 숫자를 고정하지 말고, 녹화 때 보이는 결과를 읽어 주세요.", "☐"],
        ["비용", "전체 실습 1회에 약 38회 API 요청(1+10+15+8+4)이 발생합니다. 리허설·재촬영을 포함한 사용량과 요금을 미리 확인하세요.", "☐"],
    ], [2.6, 21.8, 1.5], center_cols=(2,))

    doc.h1("장면별 큐시트", "진행")
    doc.table(["#", "장면", "화면", "동작", "핵심 멘트 포인트", "시간"], [
        ["1", "오프닝", "홈", "사이트 첫 화면 천천히 보여 주기", "반복 행정업무를 AI가 ‘분류하고 판단을 돕는’ 도구. AI가 대신 결정하지 않는다는 철학 소개.", "1:00"],
        ["2", "개념", "Gemini Decisions API 알아보기", "비교표 → 세 판단 방식 카드 → 흐름도 순서로 스크롤", "일반 Gemini는 ‘글쓰기 비서’, Decisions API는 ‘기준표로 판단하는 도우미’. noul·choice·score를 한 문장씩.", "3:00"],
        ["3", "실습 1", "AI 업무 분석 → 직접 입력", "예시 업무 불러오기 → 확인란 체크 → 분석 → 결과 → 상세", "개인정보 안내를 반드시 읽어 주기. 시급성이 소수(연속 점수)로 나오는 이유 설명.", "3:00"],
        ["4", "실습 2", "예시 데이터 탭", "분석 전 ‘내 예상’ 몇 개 말로 먼저 말하기 → 분석 → 비교", "내 판단을 먼저 세우고 AI와 비교하는 습관. 010번이 어떻게 처리되는지 주목.", "3:00"],
        ["5", "실습 3", "CSV 업로드 → 결과", "practice3 파일 끌어놓기 → 미리보기 → 분석 → 대시보드 → 필터·검색·정렬", "CSV 필수 열은 ‘업무 내용’ 하나. 카드 5개의 의미. 신뢰도 낮은 순 정렬로 먼저 볼 업무 찾기.", "4:00"],
        ["6", "실습 4", "검토 필요 목록 → 상세", "후보별 확률 → 단계별 확률 → 검토 사유 → 담당자 수정 → 검토 완료", "AI는 이유를 글로 주지 않는다(확률만). 수정해도 AI 원래 판단은 따로 남는다.", "4:00"],
        ["7", "실습 5", "practice5 업로드", "E03·E08 상세 보기 → E03 고쳐 쓰기 → 직접 입력으로 재분석", "모호한 요청은 사람에게도 불친절하다. 근거 없는 ‘급함’은 ‘추가 확인 필요’로.", "3:00"],
        ["8", "실습 6", "practice6 업로드", "P01과 P04 민감정보 확률 비교", "자막 필수: ‘가상 정보’. 분석 버튼을 누르면 이미 외부로 전송됨 → 입력 전 익명화가 핵심.", "2:30"],
        ["9", "실습 7", "검토 기준 설정", "사람 검토 기준 60→70% → 카드 숫자 변화 → 기본값 복원", "기준은 기관이 정하는 정책. 기본값은 검증된 정확도 기준이 아님.", "1:30"],
        ["10", "실습 8", "CSV 다운로드 → 엑셀", "다운로드 → 엑셀에서 열기 → 필터", "AI 판단 열과 담당자 수정 열이 분리. 결과는 저장되지 않으니 꼭 내려받기.", "1:30"],
        ["11", "마무리", "알아보기 페이지 하단", "마무리 문구 화면 → ‘직접 AI 업무 분석해 보기’ 버튼", "AI가 도울 일과 사람이 책임질 일을 구분하는 것이 핵심. 워크북 안내.", "1:00"],
    ], [0.9, 2.0, 4.2, 6.6, 10.2, 1.4], size=9, center_cols=(0, 5))

    doc.h1("자막·화면 표시 권장 문구", "편집")
    doc.bullets([
        "“이 영상의 모든 실습 데이터는 가상 데이터입니다.” (영상 시작, 실습 6)",
        "“AI 판단 결과는 실행할 때마다 다를 수 있습니다.” (첫 분석 결과 화면)",
        "“신뢰도는 정답률이 아닙니다.” (신뢰도 설명 장면)",
        "“실제 학생 개인정보는 입력하지 마세요. 입력 내용은 Google Gemini API로 전송됩니다.” (분석 버튼 누르기 전)",
        "“모의 결과는 실제 AI 판단이 아닙니다.” (모의 분석으로 촬영한 경우 해당 장면 전체)",
    ])
    doc.h1("정확하게 말하기", "주의")
    doc.table(["피해야 할 표현", "대신 이렇게"], [
        ["AI가 업무를 정확하게 분류해 줍니다.", "AI가 업무 유형을 제안하고, 얼마나 확신하는지 확률로 보여 줍니다."],
        ["AI가 개인정보를 걸러 줍니다.", "AI의 민감정보 판단은 참고용이고, 개인정보는 입력 전에 직접 익명화해야 합니다."],
        ["서버에 저장하지 않으니 안전합니다.", "이 사이트 서버에는 저장하지 않지만, 분석을 위해 Google 서버로 전송됩니다."],
        ["신뢰도 80%면 80% 맞는다는 뜻입니다.", "신뢰도는 AI가 고른 답의 확률이며, 정답률을 보장하지 않습니다."],
        ["한 번에 업무 1,000개를 판단할 수 있습니다.", "API의 1,000개는 한 입력에 대한 질문 수입니다. 이 사이트는 업무 한 건마다 따로 분석하며 한 번에 최대 100건입니다."],
        ["AI가 알아서 처리해 줍니다.", "이 사이트는 분류와 정리까지만 합니다. 메일 발송이나 결재는 하지 않습니다."],
    ], [11.0, 14.9])
    doc.h1("돌발 상황 대응", "현장")
    doc.table(["상황", "대응"], [
        ["분석 버튼이 회색", "API 키가 서버에 적용되지 않은 상태. 서버를 다시 시작하거나, 모의 분석으로 진행하고 그 사실을 밝힌다."],
        ["일부 업무만 실패", "오히려 좋은 교육 장면. ‘성공한 결과는 남아 있다’를 보여 주고 ‘실패한 업무만 다시 시도’를 누른다."],
        ["분석이 오래 걸림", "진행 막대를 보여 주며 ‘업무 한 건마다 따로 분석한다’는 원리를 설명한다. 편집에서 속도를 올려도 된다."],
        ["결과가 예상과 다름", "숨기지 말고 활용한다. ‘바로 이럴 때 사람이 검토해야 한다’로 실습 4와 연결한다."],
        ["사용 한도 오류", "1분 정도 기다린 뒤 다시 시도. 리허설 직후 바로 녹화하지 않도록 여유를 둔다."],
    ], [5.0, 20.9])
    doc.save(KIT / "실습영상_촬영큐시트.docx")


# ─────────────────────────── 교수님 자료 활용 가이드 ───────────────────────────


def build_materials_guide():
    doc = Doc("교수님 AI 행정 도우미 · 내 자료 활용 가이드")
    cover(doc, "내 자료로 써 보는\n교수님 AI 행정 도우미", "메일함 · 공문 · LMS 게시판 · 메모 · 회의록을 그대로 활용하는 방법", "교수님 자료 활용 가이드")

    doc.h1("이 가이드에 대하여", "시작하기")
    doc.p("연습용 문장이 아니라, 교수님 컴퓨터에 이미 있는 자료로 AI 행정 도우미를 쓰는 방법을 안내합니다. "
          "가상의 ‘OO대학교 교육학과’ 교수 한 분의 **2026년 11월 마지막 주** 자료 다섯 가지를 예시로 준비했습니다. "
          "형식은 실제와 같지만, 사람 이름·학번·메일 주소는 모두 가상입니다.")
    doc.table(["#", "예시 자료", "교수님이 실제로 갖고 계신 것", "앱에 넣는 길"], [
        ["1", "01_메일함_내보내기_11월마지막주.csv (20통)", "학교 메일함", "CSV 업로드 → 열 고르기"],
        ["2", "02_전자결재_공문수신함_목록.xlsx (12건)", "그룹웨어 공문 수신함 목록", "엑셀 → CSV 저장 → 업로드 → 열 고르기"],
        ["3", "03_LMS_질문게시판_내보내기.csv (12건)", "LMS 질문 게시판", "CSV 업로드 → 열 고르기"],
        ["4", "04_이번주_할일_메모.txt (12줄)", "휴대폰 메모, 메신저 ‘나에게 보내기’", "직접 입력 → 여러 줄 붙여넣기"],
        ["5", "05_학과교수회의_회의록_11월.docx", "회의록의 후속 조치 표", "표 복사 → 여러 줄 붙여넣기"],
    ], [0.8, 6.6, 5.0, 4.8], size=9, center_cols=(0,))
    doc.h2("자료가 앱으로 들어가는 세 가지 길")
    doc.table(["자료 형태", "이렇게 넣으세요", "앱의 기능"], [
        ["내려받은 CSV (메일, LMS)", "‘CSV 업로드’ 탭에 그대로 올립니다.", "‘업무 내용’ 열이 없으면 **열 고르기 화면**이 나옵니다. 개인정보가 담겼을 법한 열은 ‘개인정보 주의’로 표시되고 처음부터 빠져 있습니다."],
        ["엑셀 파일 (.xlsx)", "엑셀에서 **다른 이름으로 저장 → CSV UTF-8(쉼표로 분리)** 로 저장한 뒤 올립니다.", "올린 뒤에는 CSV와 같습니다."],
        ["글 (메모, 회의록, 메신저)", "‘직접 입력’ 탭의 **여러 줄 한꺼번에 붙여넣기**에 붙여 넣습니다.", "한 줄이 업무 하나가 됩니다. ‘-’, ‘•’, ‘1.’ 같은 기호는 지우고, 표에서 복사한 칸은 ‘ / ’로 이어 줍니다."],
    ], [4.0, 6.6, 6.6], size=9)
    doc.box("꼭 먼저: 기준일(오늘 날짜) 맞추기", [
        "메일·공문에는 ‘12월 2일까지’처럼 **날짜**가 적혀 있습니다. AI는 오늘이 며칠인지 모르기 때문에, 앱이 분석할 때 기준일을 함께 보냅니다.",
        "평소에는 오늘 날짜 그대로 두시면 됩니다. **이 가이드의 예시 자료로 실습할 때는 기준일을 2026-11-30(월)으로 바꿔 주세요.** 자료가 그 주를 기준으로 만들어졌기 때문입니다.",
    ], "tip")
    doc.image("r01_reference_date.png", 15, "분석 버튼 위에 있는 기준일 입력칸")
    doc.box("내 자료를 쓸 때의 개인정보 점검 3단계", [
        "① **개인정보 열은 고르지 않기** — 보낸 사람, 메일 주소, 작성자, 학번 같은 열은 업무 판단에 필요 없습니다.",
        "② **본문 속 이름·학번 지우기** — 본문에 섞인 개인정보는 열을 빼도 함께 전송됩니다. 엑셀의 ‘찾기 및 바꾸기’(Windows: Ctrl+H)로 지우거나 ‘한 학생’처럼 바꾸세요.",
        "③ **민감정보 경고 확인** — 분석 뒤 ‘민감정보 포함 가능성’이 높게 나온 업무가 있으면, 내가 놓친 개인정보가 없는지 다시 봅니다. (이미 전송된 뒤이므로 ①②가 먼저입니다.)",
        "※ 실제 학생 정보가 담긴 자료를 쓰기 전에 소속 기관의 개인정보 보호 규정을 꼭 확인하세요. 입력 내용은 분석을 위해 Google Gemini API로 전송됩니다.",
    ], "warn")
    doc.page_break()

    # 자료 1 ------------------------------------------------------------
    doc.h1("메일함 — ‘20통 중 뭐부터 답하지?’", "자료 1")
    doc.p("월요일 아침, 주말 사이 쌓인 메일이 20통입니다. 강의계획서 입력 안내, 연구비 영수증 보완 요청, 대학원생의 예비심사 문의, 학회 논문 심사 요청, 홍보 메일, 그리고 제목 없는 메일까지 섞여 있습니다.")
    doc.h2("이런 자료를 갖고 계시다면")
    doc.bullets([
        "대부분의 메일 프로그램에는 메일을 CSV나 엑셀로 **내보내는(백업하는) 기능**이 있습니다. 메뉴 이름은 프로그램마다 다르니 학교 전산 안내를 확인하세요.",
        "내보내기가 어렵다면, 메일 목록의 **제목만 복사**해서 ‘여러 줄 붙여넣기’로 넣어도 됩니다(제목만으로는 판단 정보가 적어 신뢰도가 낮게 나올 수 있습니다).",
    ])
    doc.h2("앱에 넣기")
    doc.steps([
        "기준일을 확인합니다(예시 자료는 2026-11-30).",
        "**AI 업무 분석 → CSV 업로드** 탭에 **01_메일함_내보내기_11월마지막주.csv**를 올립니다.",
        "**업무 내용으로 쓸 열을 골라 주세요** 화면이 나옵니다. **제목**과 **본문**이 이미 골라져 있고, 보낸 사람·보낸 사람 주소에는 ‘개인정보 주의’ 표시가 있습니다.",
        "아래 ‘첫 줄이 AI에게 이렇게 전달됩니다’ 미리보기를 확인하고 **이 열로 불러오기**를 누릅니다.",
        "‘20건을 불러왔습니다’를 확인하고 분석합니다.",
    ])
    doc.image("r02_column_picker_mail.png", 14, "열 고르기 화면 — 제목·본문이 미리 골라져 있고, 개인정보가 담겼을 법한 열은 빠져 있습니다.")
    doc.image("r03_sensitive_warning.png", 12, "개인정보 열을 고르면 바로 경고가 나오고, AI에게 무엇이 전달되는지 미리 보여 줍니다.")
    doc.box("이 자료의 개인정보 점검", [
        "본문에 학생 이름과 학번이 들어 있는 메일이 **2통** 있습니다(기말 과제 문의, 교환학생 추천서 요청). 열을 빼도 본문은 전송되므로, "
        "실제 자료라면 올리기 전에 엑셀에서 이름·학번을 지우거나 ‘한 학생’으로 바꿔 주세요. 예시 자료는 가상 정보라 그대로 두었습니다. "
        "분석 뒤 이 두 건의 ‘민감정보 포함 가능성’이 어떻게 나오는지 확인해 보세요.",
    ], "warn")
    doc.h2("결과를 이렇게 쓰세요")
    doc.table(["하고 싶은 일", "결과 화면에서"], [
        ["오늘 답할 메일 고르기", "‘긴급 검토 필요’ 카드를 누르거나, 시급성 필터에서 2·3단계를 고릅니다."],
        ["확인부터 해야 할 메일", "‘검토 필요 목록’ — 제목 없는 메일처럼 정보가 부족한 메일이 여기 모입니다."],
        ["미뤄도 되는 메일 걸러내기", "시급성 필터 0단계 — 홍보·교재 증정 같은 메일이 여기 있는지 보세요."],
        ["조교에게 넘길 일 표시", "업무 상세 → 담당자 검토 → 메모에 ‘조교 전달’이라고 적고, CSV로 내려받아 공유합니다."],
    ], [5.0, 12.2], size=9.5)
    doc.page_break()

    # 자료 2 ------------------------------------------------------------
    doc.h1("공문 수신함 — 처리기한이 다 다른 12건", "자료 2")
    doc.p("그룹웨어의 공문 수신함은 목록을 엑셀로 내려받을 수 있는 경우가 많습니다. 예시 파일에는 문서번호, 수신일, 발신부서, 제목, **처리기한**, **처리상태**, 담당자가 들어 있습니다.")
    doc.h2("앱에 넣기")
    doc.steps([
        "**02_전자결재_공문수신함_목록.xlsx**를 엑셀에서 엽니다.",
        "이미 끝난 공문(처리상태 ‘완료’)은 **줄을 삭제**하거나, 다음 단계에서 처리상태 열을 함께 고릅니다.",
        "**파일 → 다른 이름으로 저장 → CSV UTF-8(쉼표로 분리)** 로 저장합니다.",
        "저장한 CSV를 올리면 열 고르기 화면에서 **제목·처리기한**이 골라져 있습니다. **처리상태**도 함께 고르면 AI가 ‘미처리/완료’를 참고할 수 있습니다.",
        "기준일(2026-11-30)을 확인하고 분석합니다.",
    ])
    doc.box("엑셀 필터만으로는 줄이 빠지지 않아요", [
        "엑셀에서 필터로 ‘완료’를 숨긴 뒤 CSV로 저장해도, **숨긴 줄까지 모두 저장**됩니다. 빼고 싶은 줄은 삭제하거나, 필터 결과를 새 시트에 붙여 넣은 뒤 그 시트를 저장하세요.",
    ], "tip")
    doc.h2("살펴볼 점")
    doc.bullets([
        "처리기한이 ‘2026-12-02’, ‘2027-01-29’처럼 **날짜로만** 적혀 있습니다. 기준일이 있어야 어느 것이 이틀 남았고 어느 것이 두 달 남았는지 AI가 판단할 수 있습니다. 기준일을 바꿔 다시 분석해 시급성이 어떻게 달라지는지 비교해 보세요.",
        "**담당자** 열은 ‘개인정보 주의’로 표시됩니다. 이 자료에서는 ‘본인/조교’ 정도지만, 실제 목록에는 직원 이름이 있을 수 있습니다.",
        "메일(자료 1)에도 같은 ‘강의계획서 입력’ 안내가 있습니다. AI는 서로 다른 자료의 **중복을 합쳐 주지 않습니다.** 결과를 업무 내용으로 정렬하거나 CSV에서 확인해 사람이 정리하세요.",
    ])
    doc.page_break()

    # 자료 3 ------------------------------------------------------------
    doc.h1("LMS 질문 게시판 — 학생 질문 12건", "자료 3")
    doc.p("기말이 다가오면 LMS 게시판에 과제 업로드 오류, 시험 범위, 출석 인정, 팀 프로젝트 갈등, 수강 철회 같은 질문이 몰립니다. 게시판 목록을 엑셀/CSV로 내려받으면 작성자와 학번이 함께 들어 있는 경우가 많습니다.")
    doc.h2("앱에 넣기")
    doc.steps([
        "**03_LMS_질문게시판_내보내기.csv**를 올립니다.",
        "열 고르기 화면에서 **강좌명·제목·내용**이 골라져 있고, **작성자·학번**은 ‘개인정보 주의’로 빠져 있습니다. 그대로 두세요.",
        "이미 답변한 글(답변상태 ‘답변완료’)은 엑셀에서 줄을 지우고 올리면 깔끔합니다.",
        "**번호** 열이 결과의 ID가 되므로, 결과를 보고 LMS의 원래 글을 바로 찾아갈 수 있습니다.",
    ])
    doc.image("r05_column_picker_lms.png", 10.5, "작성자·학번은 ‘개인정보 주의’로 표시되고 기본 선택에서 빠집니다.")
    doc.box("이 자료의 개인정보 점검", [
        "39번 글에는 **입원·질병** 이야기가, 31번 글에는 **가족상** 이야기가 들어 있습니다. 이름·학번 열을 빼도 이런 건강·가정 정보는 본문에 남습니다.",
        "실제 자료라면 이런 글은 AI 분석에서 빼고 직접 처리하는 것을 권합니다. 예시 자료로는 ‘민감정보 포함 가능성’이 어떻게 나오는지 확인해 보세요.",
    ], "warn")
    doc.h2("결과를 이렇게 쓰세요")
    doc.bullets([
        "**업무 유형 필터**로 ‘학생 지원’과 ‘수업 행정’, ‘시설·IT’(영상 재생 오류)를 나눠 보면, 직접 답할 글과 정보화본부·학과 사무실에 넘길 글이 구분됩니다.",
        "‘오늘 자정 마감’ 같은 글이 시급성 상위에 오는지, 내용이 ‘확인 부탁드립니다’뿐인 30번 글이 ‘검토 필요’로 가는지 확인해 보세요.",
    ])
    doc.page_break()

    # 자료 4 ------------------------------------------------------------
    doc.h1("이번 주 할 일 메모 — 정리 안 된 12줄", "자료 4")
    doc.p("휴대폰 메모나 메신저 ‘나에게 보내기’에 적어 둔 할 일 목록입니다. 줄임말과 느낌표가 섞여 있고, 개인 일정(장보기)도 한 줄 끼어 있습니다.")
    doc.h2("앱에 넣기")
    doc.steps([
        "**04_이번주_할일_메모.txt**를 열고, 맨 위 제목 줄을 뺀 **둘째 줄부터** 복사합니다.",
        "업무가 아닌 줄(장보기)은 지우고, 사람 이름은 역할로 바꿉니다. 예: ‘박지훈 예심’ → ‘박사과정생 예심’, ‘최유진 추천서’ → ‘학부생 교환학생 추천서’.",
        "**AI 업무 분석 → 직접 입력 → 여러 줄 한꺼번에 붙여넣기**에 붙여 넣고 **업무 12건으로 나누기**를 누릅니다.",
        "앞의 메일 결과에 더하고 싶으면 **기존 분석 결과에 이어서 추가하기**에 체크하고 분석합니다.",
    ])
    doc.image("r04_paste_memo.png", 14, "줄 앞의 ‘-’는 자동으로 지워지고, 한 줄이 업무 하나가 됩니다.")
    doc.h2("살펴볼 점")
    doc.bullets([
        "메모는 짧고 줄임말이 많아서 **정보 충분 여부가 ‘아니요’로, 신뢰도가 낮게** 나올 수 있습니다. 그것도 의미 있는 결과입니다. ‘수요일까지!!’처럼 기한을 적어 둔 줄과 그렇지 않은 줄의 차이를 비교해 보세요.",
        "‘내일까지’, ‘목요일까지’ 같은 표현은 기준일(월요일)이 있어야 정확히 판단할 수 있습니다.",
    ])

    # 자료 5 ------------------------------------------------------------
    doc.h1("학과 회의록 — 회의 끝나고 남은 할 일", "자료 5")
    doc.p("회의록 끝의 ‘후속 조치’ 표에는 할 일, 담당, 기한이 정리되어 있습니다. 이 표를 그대로 복사해 붙여 넣으면 됩니다.")
    doc.steps([
        "**05_학과교수회의_회의록_11월.docx**를 열고, 후속 조치 표에서 **머리글을 뺀 줄**을 드래그해 복사합니다. 내 일(‘전체 교수’, ‘각 교수’)만 골라도 좋습니다.",
        "**여러 줄 한꺼번에 붙여넣기**에 붙여 넣습니다. 표의 칸은 자동으로 ‘할 일 / 담당 / 기한’ 형태로 이어집니다.",
        "예: ‘다음 교수회의 안건 제출 / 전체 교수 / 12월 3일’ — 메일(자료 1)의 안건 제출 요청과 같은 일이라는 것도 확인해 보세요.",
    ])

    # 한 주 전체 ---------------------------------------------------------
    doc.h1("한 주 전체를 한 화면에", "모아 보기")
    doc.p("다섯 가지 자료를 **기존 분석 결과에 이어서 추가하기**로 모두 넣으면, 이번 주에 들어온 일이 한 화면에 모입니다. (예시 자료를 모두 넣으면 60건 남짓으로, 한 번에 분석할 수 있는 100건 안에 들어갑니다.)")
    doc.image("r06_week_stats.png", 16.5, "여러 자료를 모은 결과 대시보드 — 화면 예시는 ‘모의 분석’ 모드로 찍었으며, 숫자는 실제 AI 결과와 다릅니다.")
    doc.image("r07_week_table.png", 16.5, "신뢰도가 낮은 순으로 정렬한 모습 — 먼저 사람이 봐야 할 업무가 위로 올라옵니다. (모의 분석 화면)")
    doc.table(["순서", "할 일", "시간"], [
        ["1", "신뢰도 낮은 순 정렬 → ‘검토 필요 목록’부터 훑어보기", "5분"],
        ["2", "긴급 검토 필요 · 시급성 2~3단계 업무에 오늘/이번 주 표시 (담당자 메모)", "5분"],
        ["3", "같은 일이 여러 자료에 중복된 곳 확인 (메일·공문·메모의 ‘강의계획서’ 등)", "3분"],
        ["4", "조교·학과 사무실에 넘길 일은 메모에 적고 검토 완료", "5분"],
        ["5", "CSV 다운로드 → 엑셀에서 ‘검토 완료 = 미완료’ 필터 → 이번 주 할 일 목록", "2분"],
    ], [1.4, 13.0, 2.8], center_cols=(0, 2))
    doc.box("AI는 여기까지, 그다음은 교수님이", [
        "AI는 분류와 시급성을 **제안**하고, 얼마나 확신하는지 확률로 보여 줍니다. 중복을 합치거나, 누구에게 맡길지 정하거나, 실제로 답장·결재하는 일은 하지 않습니다.",
        "이 앱이 줄여 주는 것은 ‘20통을 하나하나 읽고 순서를 정하는 시간’이고, 판단과 책임은 그대로 교수님께 있습니다.",
    ], "goal")
    doc.page_break()

    # 영상 ----------------------------------------------------------------
    doc.h1("영상에서 보여 주면 좋은 장면", "촬영 제안")
    doc.p("‘아, 나도 써 봐야겠다’는 생각은 **내 메일함과 똑같이 생긴 화면이 정리되는 순간**에 듭니다. 아래 장면을 추천합니다.")
    doc.table(["장면", "보여 줄 것", "말할 포인트"], [
        ["전·후 비교", "엑셀로 연 메일 20통 목록(전) → 정렬된 결과 표(후)", "“월요일 아침마다 이걸 하나하나 읽으셨죠.”"],
        ["열 고르기", "메일 CSV를 그대로 올리자 나오는 열 고르기 화면, ‘개인정보 주의’ 표시", "“따로 양식을 만들 필요가 없어요. 대신 이름·주소 열은 빼고요.”"],
        ["개인정보 경고", "보낸 사람 주소를 일부러 골랐을 때 빨간 경고와 미리보기", "“무엇이 AI에게 가는지 보내기 전에 보여 줍니다.”"],
        ["기준일", "같은 공문 목록을 기준일만 바꿔 다시 분석", "“AI는 오늘이 며칠인지 몰라요. 그래서 날짜를 같이 보냅니다.”"],
        ["메모 붙여넣기", "휴대폰 메모 12줄이 한 번에 업무 12건으로 나뉘는 순간", "“메모 앱에 적어 둔 그대로 붙여 넣으면 됩니다.”"],
        ["회의록 표", "워드 표를 복사해 붙이면 ‘할 일 / 담당 / 기한’으로 이어지는 모습", "“회의 끝나고 남은 일도 바로 넣을 수 있어요.”"],
        ["한 주 전체", "다섯 자료를 모은 대시보드, 검토 필요 목록", "“판단은 제가 합니다. AI는 순서를 정리해 줄 뿐이에요.”"],
    ], [2.6, 7.4, 7.2], size=9)
    doc.box("촬영 시 주의", [
        "• 영상에서 쓰는 자료는 이 가이드의 **가상 자료**만 쓰세요. 실제 메일함·LMS 화면을 녹화하지 마세요.",
        "• AI 결과는 실행할 때마다 다를 수 있으니, 결과 숫자는 녹화 당일 화면을 보고 말해 주세요.",
        "• 이 가이드의 화면 그림 중 결과 화면은 ‘모의 분석’으로 찍은 예시입니다. 실제 API로 촬영하면 ‘모의 결과’ 표시가 없습니다.",
    ], "warn")
    doc.save(KIT / "교수님_자료활용_가이드.docx")


if __name__ == "__main__":
    build_workbook()
    build_cue_sheet()
    build_materials_guide()
