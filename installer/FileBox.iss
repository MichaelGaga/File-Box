; Windows installer for FileBox, built with Inno Setup 6.
; GitHub builds it on every push (see .github/workflows/build.yml). To build it yourself,
; build the exe first, then run:  iscc /DAppVersion=2.0.0 installer\FileBox.iss

#ifndef AppVersion
  #define AppVersion "2.0.0"
#endif

[Setup]
AppId={{63F64D78-3E0D-4709-A632-81450C930191}
AppName=FileBox
AppVersion={#AppVersion}
AppVerName=FileBox {#AppVersion}
AppPublisher=Mike's Modding Workshop
AppPublisherURL=https://github.com/MichaelGaga/File-Box
AppSupportURL=https://github.com/MichaelGaga/File-Box
DefaultDirName={autopf}\FileBox
DefaultGroupName=FileBox
DisableProgramGroupPage=yes
; Asks "just me or everyone on this PC". Just me needs no admin password.
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
OutputDir=..\dist
OutputBaseFilename=FileBox-Setup
SetupIconFile=..\assets\icon.ico
UninstallDisplayIcon={app}\FileBox.exe
UninstallDisplayName=FileBox
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
RestartApplications=no

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Put a FileBox icon on the desktop"; GroupDescription: "Shortcuts:"

[Files]
Source: "..\dist\FileBox\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "installed.txt"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\FileBox"; Filename: "{app}\FileBox.exe"
Name: "{autodesktop}\FileBox"; Filename: "{app}\FileBox.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\FileBox.exe"; Description: "Open FileBox now"; Flags: nowait postinstall skipifsilent
