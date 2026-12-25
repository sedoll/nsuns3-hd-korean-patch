@echo off
chcp 65001 >nul
setlocal

echo ============================================================================
echo  NARUTO SHIPPUDEN: Ultimate Ninja STORM 3 Full Burst HD 한국어 패치 제거기
echo ============================================================================
echo.

set "GAME_DIR="
for %%D in (
    "C:\Program Files (x86)\Steam\steamapps\common\NARUTO SHIPPUDEN Ultimate Ninja STORM 3 Full Burst"
    "D:\SteamLibrary\steamapps\common\NARUTO SHIPPUDEN Ultimate Ninja STORM 3 Full Burst"
    "E:\SteamLibrary\steamapps\common\NARUTO SHIPPUDEN Ultimate Ninja STORM 3 Full Burst"
    "F:\SteamLibrary\steamapps\common\NARUTO SHIPPUDEN Ultimate Ninja STORM 3 Full Burst"
) do (
    if exist "%%~D\dlc\NSUNS3.exe" (
        set "GAME_DIR=%%~D"
        goto :FOUND
    )
)

set /p "GAME_DIR=게임 설치 폴더 경로를 입력하세요: "
set "GAME_DIR=%GAME_DIR:"=%"

:FOUND
if exist "%GAME_DIR%\dlc\data_win32\message\WIN64\eng\messageInfo.bin.xfbin" (
    del /F /Q "%GAME_DIR%\dlc\data_win32\message\WIN64\eng\messageInfo.bin.xfbin"
    echo 삭제: dlc\data_win32\message\WIN64\eng\messageInfo.bin.xfbin
)
if exist "%GAME_DIR%\dlc\data_win32\ui\font\xfgame_cmn.fnt.xfbin" (
    del /F /Q "%GAME_DIR%\dlc\data_win32\ui\font\xfgame_cmn.fnt.xfbin"
    echo 삭제: dlc\data_win32\ui\font\xfgame_cmn.fnt.xfbin
)

echo.
echo [완료] 한국어 패치가 제거되었습니다.
pause
