#define MyAppName "MAININ Workforce Planner"
#define MyAppVersion "4.1.5"
#define MyAppPublisher "MAININ S.R.L."
#ifndef MyAppSource
  #define MyAppSource "..\dist\MAININ Workforce Planner"
#endif
#ifndef MyOutputDir
  #define MyOutputDir "..\release\4.1.5\windows-x64"
#endif

[Setup]
AppId={{97E17B52-1D43-46C9-A760-8A7ECA8CBA14}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={localappdata}\Programs\{#MyAppName}
DefaultGroupName=MAININ
PrivilegesRequired=lowest
OutputDir={#MyOutputDir}
OutputBaseFilename=MAININ_Workforce_Planner_{#MyAppVersion}_Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayName={#MyAppName}
ArchitecturesAllowed=x64compatible arm64
ArchitecturesInstallIn64BitMode=x64compatible arm64

[Files]
Source: "{#MyAppSource}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\MAININ\{#MyAppName}"; Filename: "{app}\{#MyAppName}.exe"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppName}.exe"

[Run]
Filename: "{app}\{#MyAppName}.exe"; Description: "Abrir {#MyAppName}"; Flags: nowait postinstall skipifsilent
