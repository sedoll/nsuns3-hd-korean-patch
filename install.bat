@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

echo ============================================================================
echo  NARUTO SHIPPUDEN: Ultimate Ninja STORM 3 Full Burst HD 한국어 패치 설치기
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

echo 기본 Steam 경로에서 게임을 찾지 못했습니다.
set /p "GAME_DIR=게임 설치 폴더 경로를 입력하세요 (NS3FB.exe가 있는 폴더): "
set "GAME_DIR=%GAME_DIR:"=%"

if not exist "%GAME_DIR%\dlc\NSUNS3.exe" (
    echo [오류] "%GAME_DIR%\dlc\NSUNS3.exe" 파일을 찾을 수 없습니다.
    pause
    exit /b 1
)

:FOUND
echo 게임 경로 확인: "%GAME_DIR%"
echo.
echo 한국어 패치 파일을 복사하는 중...

xcopy /E /I /Y "%~dp0patch\dlc\data_win32" "%GAME_DIR%\dlc\data_win32" >nul
if errorlevel 1 (
    echo [오류] 파일 복사 중 문제가 발생했습니다. 관리자 권한으로 다시 실행해 보세요.
    pause
    exit /b 1
)

echo.
echo [완료] 한국어 패치가 성공적으로 설치되었습니다!
echo Steam에서 게임을 실행할 때 반드시 HD 버전을 선택해 실행하세요.
echo.
pause
