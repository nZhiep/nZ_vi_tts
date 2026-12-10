@echo off
chcp 65001 >nul
cd /d "%~dp0"
rem Đóng gói thành dist\DocViet\DocViet.exe (không cần cài Python trên máy dùng). Cần internet lần đầu để cài PyInstaller.
rem Dữ liệu (cache\, data\, output\) nằm cạnh DocViet.exe; chép cả thư mục dist\DocViet sang máy khác là chạy được.
where py >nul 2>nul || (echo Chua co Python. & pause & exit /b 1)
py -m pip install -q --disable-pip-version-check pyinstaller edge-tts miniaudio lameenc pywebview || (echo Cai thu vien that bai. & pause & exit /b 1)
py -m PyInstaller --noconfirm --clean --onedir --noconsole --name DocViet ^
  --add-data "static;static" ^
  --collect-all webview --collect-all edge_tts --collect-all miniaudio --collect-all lameenc ^
  app.py || (echo Dong goi that bai. & pause & exit /b 1)
echo.
echo Xong: dist\DocViet\DocViet.exe
