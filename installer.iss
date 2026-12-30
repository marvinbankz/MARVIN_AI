#define AppName "MARVIN AI"
#define AppVersion "1.0.0"

[Setup]
AppId={{6BC558C8-0D99-4E60-9A73-6CE5985EE175}
AppName={#AppName}
AppVersion={#AppVersion}
DefaultDirName={autopf}\MARVIN AI
DefaultGroupName=MARVIN AI
OutputDir=dist\installer
OutputBaseFilename=MARVIN_AI_Setup
PrivilegesRequired=lowest
ArchitecturesInstallIn64BitMode=x64
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Files]
Source: "dist\MARVIN_AI\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{group}\MARVIN AI"; Filename: "{app}\MARVIN_AI.exe"
Name: "{autodesktop}\MARVIN AI"; Filename: "{app}\MARVIN_AI.exe"; Tasks: desktopicon
Name: "{group}\Uninstall MARVIN AI"; Filename: "{uninstallexe}"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"
