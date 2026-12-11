@echo off
chcp 65001 >nul
cd /d "%~dp0"
rem Tao dist\nZ-VN-Speker-Setup-<ban>.exe (trinh cai dat). Can: Python, Inno Setup 6 (winget install JRSoftware.InnoSetup).
call build_exe.bat || exit /b 1
set "ISCC="
if exist "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if not defined ISCC (echo Chua co Inno Setup 6. Cai: winget install JRSoftware.InnoSetup & pause & exit /b 1)
"%ISCC%" installer.iss || (echo Tao trinh cai dat that bai. & pause & exit /b 1)
echo.
echo Xong: dist\nZ-VN-Speker-Setup-1.0.0.exe
