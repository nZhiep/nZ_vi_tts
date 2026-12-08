@echo off
chcp 65001 >nul
cd /d "%~dp0"
set "PY="
where py >nul 2>nul && set "PY=py"
if not defined PY where python >nul 2>nul && set "PY=python"
if not defined PY goto nopy
rem server.py tự cài thư viện còn thiếu (edge-tts, miniaudio, lameenc) ở lần chạy đầu — cần internet
%PY% server.py
goto :eof
:nopy
echo Chua co Python. Cai Python 3.10 tro len tu https://www.python.org/downloads/
echo (nho tick "Add python.exe to PATH"), roi chay lai start.bat.
pause
