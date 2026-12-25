# 나루토 질풍전: 얼티밋 닌자 스톰 3 풀 버스트 HD 한국어 패치

**NARUTO SHIPPUDEN: Ultimate Ninja STORM 3 Full Burst HD** (`dlc\NSUNS3.exe`, 64비트 HD 버전)용 비공식 한국어 패치 및 오픈소스 빌드 도구입니다.

기존 2013년판(32비트 `NS3FB.exe`)용 한글 패치와 달리, 본 패치는 **Steam HD 버전(`dlc\NSUNS3.exe`)**의 64비트 `messageInfo.bin.xfbin` 및 UTF-16 `xfgame_cmn.fnt.xfbin` 포맷에 맞춰 제작되었습니다.

---

## 주요 특징

- **전체 게임 텍스트 한국어화**: `data/message/WIN64/eng/messageInfo.bin.xfbin` 내 총 28,109개 항목(고유 번역 대상 25,065개 문자열 — 스토리 대사, 메뉴, 튜토리얼, 술법/캐릭터/닌자 정보 카드, 미션/배틀 조건 등) 번역 및 모든 XML/아이콘 태그(`color`, `icon`, `string` 등) 100% 보존
- **전용 고해상도 한글 폰트**: `xfgame_cmn.fnt.xfbin` (NFH UTF-16 + NTP3 DXT5 2048×2048 아틀라스, **나눔고딕 Bold (SIL OFL 1.1)** 기반, KS X 1001 완성형 2,350자 + 기호/영문/번역 사용 문자 100% 포함 총 2,575글리프)
- **원본 파일 무손상 (`data_win32` 루즈 파일 방식)**: 대용량 `.cpk` 아카이브를 변조하거나 실행 파일(`.exe`)을 패치하지 않고, 게임 엔진의 `dlc\data_win32\` 오버라이드 경로에 2개 파일만 배치합니다.

---

## 설치 방법

### 방법 1: 자동 설치 (`install.bat`)
1. [Releases](../../releases)에서 최신 릴리즈 ZIP (`NSUNS3-HD-Korean-Patch-v1.0.2.zip`)을 다운로드하고 압축을 풉니다.
2. **`install.bat`**을 실행합니다. (기본 Steam 설치 경로를 자동 탐색하며, 다른 드라이브에 설치된 경우 게임 폴더 경로를 입력할 수 있습니다.)
3. Steam 라이브러리에서 게임을 실행할 때 **HD 버전 (`NARUTO SHIPPUDEN: Ultimate Ninja STORM 3 Full Burst HD`)**을 선택해 실행합니다.
   - Steam 게임 속성의 언어 설정은 **영어(English)**로 유지하세요.

### 방법 2: 수동 설치
저장소의 `patch\dlc\` 폴더를 게임 설치 경로(예: `...\steamapps\common\NARUTO SHIPPUDEN Ultimate Ninja STORM 3 Full Burst\`)에 복사하여 덮어씌웁니다.

최종 배치 경로:
```text
NARUTO SHIPPUDEN Ultimate Ninja STORM 3 Full Burst\
└── dlc\
    ├── NSUNS3.exe
    └── data_win32\
        ├── message\WIN64\eng\messageInfo.bin.xfbin
        └── ui\font\xfgame_cmn.fnt.xfbin
```

### 제거 방법
`uninstall.bat`을 실행하거나 `dlc\data_win32\message\WIN64\eng\messageInfo.bin.xfbin` 및 `dlc\data_win32\ui\font\xfgame_cmn.fnt.xfbin` 파일을 삭제하면 즉시 원본으로 복구됩니다.

---

## 소스에서 직접 빌드하기

Python 3.10+ (`pillow`, `numpy`) 환경에서 본인의 정품 게임 파일(`dlc\data\disc\dataRegion.cpk`)로부터 패치를 직접 재빌드할 수 있습니다.

```bash
pip install pillow numpy

# 1. 원본 CPK에서 영어 messageInfo 추출 (xorshift128 복호화 + CRILAYLA 압축 해제)
python tools/cpk_extract.py "D:\SteamLibrary\steamapps\common\NARUTO SHIPPUDEN Ultimate Ninja STORM 3 Full Burst\dlc\data\disc\dataRegion.cpk" --out extracted

# 2. 번역 사전(translations/ko_kr.json)과 OFL 한글 폰트(예: NanumGothic-Bold.ttf)로 패치 빌드
python tools/build_patch.py --orig-msg extracted/data/message/WIN64/eng/messageInfo.bin.xfbin --ttf NanumGothic-Bold.ttf
```

---

## 저장소 구조

| 경로 | 설명 |
| --- | --- |
| `patch/dlc/data_win32/` | 바로 적용 가능한 한국어 패치 바이너리 (`messageInfo.bin.xfbin`, `xfgame_cmn.fnt.xfbin`) |
| `translations/ko_kr.json` | 전체 25,065개 고유 문자열 영→한 번역 사전 |
| `tools/cpk_extract.py` | Storm 3 HD CPK 언패커 (CRI `@UTF` + CC2 `xorshift128` + `CRILAYLA`) |
| `tools/message_tool.py` | `messageInfo.bin.xfbin` (40바이트 엔트리) 추출기 및 재빌더 |
| `tools/font_builder.py` | `xfgame_cmn.fnt.xfbin` (NFH UTF-16 + NTP3 DXT5) 한글 폰트 생성기 |
| `tools/build_patch.py` | 번역 사전 기반 통합 빌드 및 무결성 검증 스크립트 |
| `install.bat` / `uninstall.bat` | Windows 원클릭 설치/제거 스크립트 |

---

## 라이선스 및 안내

- 본 프로젝트의 도구 스크립트 및 한국어 번역 데이터는 MIT 라이선스([LICENSE](LICENSE))로 공개됩니다.
- 패치에 포함된 한글 폰트 아틀라스(`xfgame_cmn.fnt.xfbin`)는 네이버 **나눔고딕(NanumGothic Bold)**을 기반으로 제작되었으며 **SIL Open Font License 1.1**([LICENSE-FONT-OFL.txt](LICENSE-FONT-OFL.txt))을 따릅니다.
- 게임 원본 리소스 및 저작권은 BANDAI NAMCO Entertainment 및 CyberConnect2에 있으며, 본 저장소는 비영리 유저 한국어화 목적으로 제작되었습니다.
- EULA(최종 사용자 라이선스 계약) 본문 및 상표/제품명, 게임 내 `**No Translation (...)**` 더미 문자열은 원문을 유지했습니다.
