# Tạo lối tắt "Doc Viet.lnk" (có icon, mở không hiện console) ngay trong thư mục này.
# Chạy:  powershell -ExecutionPolicy Bypass -File make_shortcut.ps1        (thêm -Desktop để tạo luôn ra Desktop)
param([switch]$Desktop)
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$ws = New-Object -ComObject WScript.Shell
function New-Link($path) {
  $l = $ws.CreateShortcut($path)
  $l.TargetPath = Join-Path $env:WINDIR "System32\wscript.exe"
  $l.Arguments = '"' + (Join-Path $root "DocViet.vbs") + '"'
  $l.WorkingDirectory = $root
  $l.IconLocation = (Join-Path $root "assets\icon.ico") + ",0"
  $l.Description = "Đọc Việt - đọc văn bản tiếng Việt"
  $l.Save()
  Write-Host "Đã tạo: $path"
}
New-Link (Join-Path $root "Doc Viet.lnk")
if ($Desktop) { New-Link (Join-Path ([Environment]::GetFolderPath("Desktop")) "Doc Viet.lnk") }
