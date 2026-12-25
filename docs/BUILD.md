# 재빌드

## 준비물

- Python 3.11 이상, `pip install pillow numpy scipy numba opencv-python`
- Git for Windows의 bash
- [3dstool](https://github.com/dnasdw/3dstool)의 `3dstool.exe`
- 원본 일본판 `.3ds`. MD5가 README 표의 값이어야 합니다.
- 글꼴(`docs/FONT_CREDITS.md`)

## 폴더 배치

```
상위 폴더/
  Gundam - The 3D Battle (Japan).3ds
  NanumSquareNeo-*.ttf, SeoulHangangB.ttf, SeoulHangangEB.ttf
  저장소/
  _work/
    scripts/ (= tools/py)
    tools/3dstool/3dstool.exe
    tools/galmuri/Galmuri7.ttf, Galmuri9.ttf, Galmuri11-Bold.ttf
```

## 순서 (`_work`에서, `PYTHONUTF8=1`)

```bash
mkdir -p scripts && cp ../저장소/tools/py/* scripts/
T=tools/3dstool/3dstool.exe
# 1) 원본 풀기
$T -xvt07f cci p0.cxi p7.cfa "../Gundam - The 3D Battle (Japan).3ds" --header ncsdheader.bin
$T -xvtf cxi p0.cxi --header ncchheader.bin --exh exh.bin --plain plain.bin --exefs exefs.bin --romfs romfs.bin
$T -xvtf romfs romfs.bin --romfs-dir romfs
$T -xvtf exefs exefs.bin --exefs-dir exefs --header exefsheader.bin
# 2) 원문 대조표 되살리기
python scripts/restore.py ../저장소/text
# 3) 빌드
python scripts/build.py      # 글, 글꼴, 실행 파일, 그림 글자, 배너
bash scripts/make_rom.sh     # → ../Gundam - The 3D Battle (Korean).3ds
```
