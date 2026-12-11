@echo off
chcp 65001 >nul
cd /d "%~dp0"
rem Dong goi thanh dist\nZ-VN-Speker\nZ-VN-Speker.exe (khong can cai Python tren may dung). Can internet lan dau de cai PyInstaller.
rem Du lieu (cache\, data\, output\) nam canh DocViet.exe; chep ca thu muc dist\nZ-VN-Speker sang may khac la chay duoc.
where py >nul 2>nul || (echo Chua co Python. & pause & exit /b 1)
py -m pip install -q --disable-pip-version-check pyinstaller edge-tts miniaudio lameenc pywebview || (echo Cai thu vien that bai. & pause & exit /b 1)
py -m PyInstaller --noconfirm --clean --onedir --noconsole --name nZ-VN-Speker --icon assets\icon.ico ^
  --add-data "static;static" ^
  --collect-all webview --collect-all edge_tts --collect-all miniaudio --collect-all lameenc ^
  app.py || (echo Dong goi that bai. & pause & exit /b 1)
echo.
echo Xong: dist\nZ-VN-Speker\nZ-VN-Speker.exe
