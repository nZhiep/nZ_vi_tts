; Inno Setup 6 - trinh cai dat nZ VN Speker (cai theo nguoi dung, khong can quyen admin)
#define AppName "nZ VN Speker"
#define AppVersion "1.0.0"
#define AppExe "nZ-VN-Speker.exe"

[Setup]
AppId={{85AB27F1-556E-4EDC-9DFD-30E3CFC2CAED}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher=nZhiep
AppPublisherURL=https://github.com/nZhiep/nZ_vi_tts
AppSupportURL=https://github.com/nZhiep/nZ_vi_tts/issues
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=dist
OutputBaseFilename=nZ-VN-Speker-Setup-{#AppVersion}
SetupIconFile=assets\icon.ico
UninstallDisplayIcon={app}\{#AppExe}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
DisableProgramGroupPage=yes
CloseApplications=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

[Tasks]
Name: "desktopicon"; Description: "Tao bieu tuong ngoai Desktop"; GroupDescription: "Bieu tuong:"

[Files]
Source: "dist\nZ-VN-Speker\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppExe}"; IconFilename: "{app}\{#AppExe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; IconFilename: "{app}\{#AppExe}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; Description: "Mo {#AppName} ngay"; Flags: nowait postinstall skipifsilent

; Du lieu nguoi dung (cai dat, tu dien, cache, mp3) nam o %APPDATA%\nZ VN Speker va duoc GIU LAI khi go app.
