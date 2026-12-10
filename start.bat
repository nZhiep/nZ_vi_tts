@echo off
chcp 65001 >nul
cd /d "%~dp0"
rem Mở app dạng cửa sổ (app.py, pywebview). Dùng pyw/pythonw để không hiện cửa sổ console; lỗi ghi ở data\app.log.
rem Muốn thấy console / mở bằng trình duyệt: chạy  py app.py --browser
set "PY="
where pyw >nul 2>nul && set "PY=pyw"
if not defined PY where pythonw >nul 2>nul && set "PY=pythonw"
if not defined PY where py >nul 2>nul && set "PY=py"
if not defined PY where python >nul 2>nul && set "PY=python"
if not defined PY goto nopy
rem app.py tự cài thư viện còn thiếu (edge-tts, miniaudio, lameenc, pywebview) ở lần chạy đầu — cần internet
start "" %PY% app.py
goto :eof
:nopy
echo Chua co Python. Cai Python 3.10 tro len tu https://www.python.org/downloads/
echo (nho tick "Add python.exe to PATH"), roi chay lai start.bat.
pause
