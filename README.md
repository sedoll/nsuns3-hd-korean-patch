# 나루토 질풍전: 얼티밋 닌자 스톰 3 풀 버스트 HD 비공식 한글패치

Steam판 **NARUTO SHIPPUDEN: Ultimate Ninja STORM 3 Full Burst HD**용 비공식 한글패치입니다.
스토리 대사, 메뉴, 튜토리얼, 술법·캐릭터·닌자 정보 카드, 미션·배틀 조건 등 게임 내 텍스트 약 2만 5천 문장을 한국어로 옮겼습니다.

- 대상: 64비트 HD 버전 `dlc\NSUNS3.exe` (2013년판 32비트 `NS3FB.exe`용이 아님)
- 텍스트: 고유 문자열 25,065개 번역 (Claude, Gemini 기계 번역 바탕) · 게임 태그(`color`, `icon`, `string` 등) 100% 보존
- **UI 이미지 한글화 (v2.3.0)**: **HD 메인 타이틀 로고(`NARUTO 질풍전 / 나루티밋 스톰 3 풀 버스트 HD`)** · 모드 선택 · 캐릭터 선택 · 프리 배틀 · 영웅/호걸 선택 · 배틀 연출 · 상점 · 컬렉션 · 온라인 · 토너먼트 · 캐릭터 이름 584개 · 챕터 타이틀 26개 · 스토리 텔롭 110개 · 미션 선택 41개 등 **총 786개 `.xfbin` (988개 DXT5 텍스처)** 한글화
- 폰트 (전부 상업적 무료·재배포 허용): **솔뫼 김대건체 Medium** (당진시, 붓글씨 로고·캐릭터 이름·챕터 타이틀), **독도체** (SIL OFL 1.1, 프리 배틀/영웅·호걸/배틀·상점·온라인 메뉴), **나눔고딕 Bold** (SIL OFL 1.1, 공용 UI 아틀라스), **연성체** (SIL OFL 1.1, 타이틀·배너·보스/중형 이름), **나눔명조 ExtraBold** (SIL OFL 1.1, 스토리 텔롭)
- `.exe`와 `.cpk`는 수정하지 않음 → `dlc\data_win32\` 루즈 파일 방식, `uninstall.bat`으로 바로 원상 복구

> 번역은 기계 번역(Claude, Gemini)을 바탕으로 했습니다. 어색한 문장이나 오역을 발견하면 [이슈](../../issues)로 알려 주세요.

## 스크린샷

| 타이틀 화면 | 게임 모드 선택 |
|---|---|
| ![타이틀 화면](images/title.jpg) | ![게임 모드 선택](images/mode_select.jpg) |
| **캐릭터 선택 (술법 이름)** | **온라인 배틀 · 닌자 정보 카드** |
| ![캐릭터 선택](images/character_select.jpg) | ![온라인 배틀](images/online_battle.jpg) |

## 설치

1. [Releases](../../releases)에서 `NSUNS3-HD-Korean-Patch-vX.X.X.zip`을 받아 압축을 풉니다.
2. 게임이 꺼진 상태에서 **`install.bat`** 을 더블클릭합니다.
   - 게임 폴더는 기본 Steam 경로(`C:\Program Files (x86)\Steam`, `D:`~`F:\SteamLibrary`)에서 자동으로 찾습니다. 못 찾으면 경로를 입력하라고 나옵니다.
   - 게임이 `Program Files` 아래에 있어 복사에 실패하면 관리자 권한으로 다시 실행하세요.
3. Steam에서 게임을 실행할 때 **HD 버전**을 선택합니다.

### 수동 설치
저장소의 `patch\dlc\` 폴더를 게임 폴더에 그대로 복사해 덮어씁니다. 최종 배치는 아래와 같습니다.

```text
NARUTO SHIPPUDEN Ultimate Ninja STORM 3 Full Burst\
└── dlc\
    ├── NSUNS3.exe
    └── data_win32\
        ├── message\WIN64\eng\messageInfo.bin.xfbin
        └── ui\font\xfgame_cmn.fnt.xfbin
```

## 제거

**`uninstall.bat`** 을 실행하면 원래 영어 상태로 돌아갑니다.
직접 지우려면 `dlc\data_win32\message\WIN64\eng\messageInfo.bin.xfbin`과 `dlc\data_win32\ui\font\xfgame_cmn.fnt.xfbin` 두 파일만 삭제하면 됩니다. 원본 `.cpk`는 건드리지 않으므로 따로 백업할 필요가 없습니다.

## 주의사항

- **비공식 팬 패치입니다.** 사용에 따른 책임은 사용자에게 있습니다. 문제가 생기면 `uninstall.bat`으로 되돌릴 수 있습니다.
- **HD 버전 전용입니다.** Steam 실행 시 2013년판(`NS3FB.exe`)을 고르면 한글이 나오지 않습니다.
- **Steam 게임 언어는 영어(English)로 두세요.** 영어 텍스트 슬롯을 한국어로 바꾸는 방식이라 다른 언어에서는 적용되지 않습니다.
- **세이브 파일은 수정하지 않습니다.** 패치 전후 세이브를 그대로 이어서 쓸 수 있습니다.
- **게임 업데이트 후 한글이 사라지거나 게임이 실행되지 않으면** `uninstall.bat`으로 제거한 뒤 새 버전 패치를 기다리거나 [이슈](../../issues)로 알려 주세요.
- **다른 모드와 함께 쓰는 경우** `messageInfo.bin.xfbin`이나 `xfgame_cmn.fnt.xfbin`을 바꾸는 모드와는 충돌합니다.
- EULA 본문, 상표·제품명, 게임 내 `**No Translation (...)**` 더미 문자열은 원문을 유지했습니다.
- **번역 품질**: 기계 번역 기반이라 말투가 장면마다 조금 다르거나 어색한 문장이 있을 수 있습니다.
- **bat 실행 시 Windows SmartScreen 경고**가 뜰 수 있습니다. `추가 정보 → 실행`을 누르면 됩니다.
- 패치 파일을 유료로 판매하거나 유료 배포물에 포함하지 마세요(나눔글꼴 라이선스 조건 포함).

## 동작 방식

| 대상 | 내용 |
|---|---|
| `dlc\data_win32\message\WIN64\eng\messageInfo.bin.xfbin` | 영어 메시지 테이블(엔트리 28,109개, 40바이트 구조)의 문자열을 한국어로 교체한 파일. 게임 태그와 줄바꿈 수는 원문 그대로 유지 |
| `dlc\data_win32\ui\font\xfgame_cmn.fnt.xfbin` | 공용 UI 폰트를 NFH(UTF-16 글리프 표) + NTP3(DXT5 2048×2048 텍스처) 한글 아틀라스로 새로 만든 파일 |
| `dlc\data_win32\ui\...\*.xfbin` | HD 메인 타이틀 로고(`title_logo00.xfbin`)·메뉴·캐릭터 이름·챕터 타이틀·스토리 텔롭 등 786개 UI 이미지 `.xfbin`의 `NTP3` DXT5 텍스처 988개를 한국어 아트워크로 인플레이스 교체 (v2.3.0 릴리즈 ZIP 포함) |

게임 엔진은 `dlc\data_win32\` 아래에 같은 경로의 파일이 있으면 `.cpk` 안의 원본 대신 그 파일을 읽습니다. 그래서 실행 파일이나 아카이브를 고치지 않고도 한글이 적용됩니다.

## 소스에서 직접 빌드하기

게임 원본 텍스트는 저작물이라 저장소에 넣지 않았습니다. 본인의 정품 게임 파일(`dlc\data\disc\dataRegion.cpk`)에서 패치를 직접 다시 만들 수 있습니다(Python 3.10+, `pillow`, `numpy` 필요).

```bash
pip install pillow numpy

# 1. 원본 CPK에서 영어 messageInfo 추출 (xorshift128 복호화 + CRILAYLA 압축 해제)
python tools/cpk_extract.py "<게임 폴더>\dlc\data\disc\dataRegion.cpk" --out extracted

# 2. 번역 사전(translations/ko_kr.json)과 OFL 한글 폰트로 패치 빌드 → patch/
python tools/build_patch.py --orig-msg extracted/data/message/WIN64/eng/messageInfo.bin.xfbin --ttf NanumGothic-Bold.ttf
```

## 저장소 구성

```
patch/dlc/data_win32/   바로 적용 가능한 패치 파일 2개 (messageInfo.bin.xfbin, xfgame_cmn.fnt.xfbin)
translations/
  ko_kr.json            고유 문자열 25,065개 영→한 번역 사전
  ui_images_ko.json     UI 이미지 텍스처 967개 영→한 매핑 및 스타일 정의
tools/
  cpk_extract.py        Storm 3 HD CPK 언패커 (CRI @UTF + xorshift128 + CRILAYLA)
  message_tool.py       messageInfo.bin.xfbin 추출·재빌드
  font_builder.py       xfgame_cmn.fnt.xfbin (NFH UTF-16 + NTP3 DXT5) 한글 폰트 생성
  tex_tool.py           NTP3 DXT5 텍스처 디코더·인코더 및 XFBIN 인플레이스 교체
  build_patch.py        텍스트·폰트 통합 빌드 + 무결성 검증
  build_ui_images.py       784개 UI 이미지 `.xfbin` 일괄 한글화 빌드
  build_multisprite_ui.py  프리 배틀·영웅/호걸·배틀·상점·컬렉션 등 멀티-스프라이트 19종 독도체 빌드
docs/glossary.md        번역 규칙·용어집
images/                 README 스크린샷
install.bat / uninstall.bat  Windows 원클릭 설치·제거
```

## 크레딧 · 라이선스

- 도구 스크립트와 한국어 번역 데이터: MIT 라이선스 ([LICENSE](LICENSE))
- 폰트:
  - **솔뫼 김대건체 Medium** (당진시 · 한국콘텐츠진흥원 · 충남정보문화산업진흥원 배포 — 영리·비영리 자유 사용 및 변형 허용, 폰트 파일 유상 판매 금지)
  - 네이버 **나눔고딕 Bold** / **나눔명조 ExtraBold** (SIL OFL 1.1, [LICENSE-FONT-OFL.txt](LICENSE-FONT-OFL.txt) — 이 패치에는 네이버에서 제공한 나눔글꼴이 적용되어 있습니다.)
  - 우아한형제들 **연성체** (`YeonSung`, SIL OFL 1.1) / **독도체** (`Dokdo`, SIL OFL 1.1)
  - 폰트 및 폰트 아틀라스는 단독으로 판매할 수 없습니다.
- 번역: Claude, Gemini 기계 번역 + 용어집 기반 검수

NARUTO SHIPPUDEN: Ultimate Ninja STORM 3 Full Burst는 BANDAI NAMCO Entertainment / CyberConnect2의 저작물이며, 원작 ©岸本斉史 スコット/集英社・テレビ東京・ぴえろ 입니다. 이 패치는 비공식 비영리 팬 패치이며 BANDAI NAMCO Entertainment와 관련이 없습니다.
게임 아카이브 파일은 배포하지 않습니다.
