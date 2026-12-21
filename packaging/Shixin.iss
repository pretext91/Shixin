[Setup]
AppId=pretext91.Shixin
AppName=Shixin
AppVersion={#AppVersion}
AppPublisher=Shixin contributors
AppPublisherURL=https://github.com/pretext91/Shixin
DefaultDirName={localappdata}\Programs\Shixin
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\dist
OutputBaseFilename=Shixin-Setup-{#AppVersion}-win-x64
SetupIconFile=..\build\mailbox.ico
UninstallDisplayIcon={app}\Shixin.exe
Compression=lzma2/fast
SolidCompression=yes
WizardStyle=modern
LicenseFile=..\LICENSE

[Files]
Source: "..\dist\Shixin\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{userprograms}\Shixin"; Filename: "{app}\Shixin.exe"
