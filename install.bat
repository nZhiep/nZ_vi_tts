@echo off
chcp 65001 >nul
cd /d "%~dp0"
set "PY="
where py >nul 2>nul && set "PY=py"
if not defined PY where python >nul 2>nul && set "PY=python"
if not defined PY goto nopy
echo [1/2] Kiem tra va tu cai thu vien con thieu...
%PY% deps.py mcp
if errorlevel 1 goto fail
echo.
echo [2/2] Cai skill va dang ky MCP server cho Claude...
%PY% setup_claude.py
echo.
echo Xong. Mo ung dung bang start.bat.
echo Neu dung Claude Desktop: thoat han Claude Desktop roi mo lai de nhan cong cu "doc-viet".
pause
goto :eof
:nopy
echo Chua co Python. Cai Python 3.10 tro len tu https://www.python.org/downloads/
echo (nho tick "Add python.exe to PATH"), roi chay lai install.bat.
pause
goto :eof
:fail
echo Cai thu vien that bai. Kiem tra ket noi internet roi chay lai.
pause
