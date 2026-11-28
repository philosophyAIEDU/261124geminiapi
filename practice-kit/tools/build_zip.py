"""교수님 배포용 zip을 만듭니다. (강사용 예시 답안은 제외)

실행: python3 practice-kit/tools/build_zip.py
"""
import zipfile
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
ROOT = "교수님AI행정도우미_실습자료"
OUT = KIT / f"{ROOT}.zip"
EXCLUDE = {"practice6_anonymize_examples.csv"}

with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
    z.write(KIT / "교수님_자료활용_가이드.docx", f"{ROOT}/1_교수님_자료활용_가이드.docx")
    z.write(KIT / "교수님_AI행정도우미_실습워크북.docx", f"{ROOT}/2_실습워크북.docx")
    for f in sorted((KIT / "real-materials").iterdir()):
        z.write(f, f"{ROOT}/내자료_예시/{f.name}")
    for f in sorted((KIT / "data").iterdir()):
        if f.name not in EXCLUDE:
            z.write(f, f"{ROOT}/실습파일/{f.name}")
print(OUT)
for i in zipfile.ZipFile(OUT).infolist():
    print(f"{i.file_size:8d}  {i.filename}")
