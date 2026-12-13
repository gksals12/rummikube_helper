[Setup]
AppId=GooroomStudio.Hansu
AppName=한 수 - 루미큐브 도우미
AppVersion=0.1.7
SetupIconFile=hansu.ico
AppPublisher=Gooroom Studio
AppPublisherURL=https://gooroomstudio.com/
DefaultDirName={localappdata}\Programs\GooroomStudio\Hansu
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
DisableProgramGroupPage=yes
OutputDir=dist
OutputBaseFilename=Hansu-Setup-x64
Compression=lzma2/fast
SolidCompression=yes
WizardStyle=modern
UninstallDisplayIcon={app}\Hansu.exe
[Languages]
Name: "korean"; MessagesFile: "compiler:Languages\Korean.isl"
[Tasks]
Name: "desktopicon"; Description: "바탕 화면에 바로 가기 만들기"
[Files]
Source: "dist\Hansu\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{userprograms}\한 수 - 루미큐브 도우미"; Filename: "{app}\Hansu.exe"; IconFilename: "{app}\Hansu.exe"; AppUserModelID: "GooroomStudio.Hansu"
Name: "{userdesktop}\한 수 - 루미큐브 도우미"; Filename: "{app}\Hansu.exe"; IconFilename: "{app}\Hansu.exe"; AppUserModelID: "GooroomStudio.Hansu"; Tasks: desktopicon
[Run]
Filename: "{app}\Hansu.exe"; Description: "한 수 실행"; Flags: postinstall nowait skipifsilent
