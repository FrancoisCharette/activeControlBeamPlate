; Installer for Active Control Beam & Plate, as Strand Slip's. Built with Inno Setup 6:
;
;     ISCC.exe installer\activeControlBeamPlate.iss
;
; It expects dist\ActiveControlBeamPlate\ to exist - run tools\buildExe.py
; first. The version and names are passed in by tools\buildInstaller.py so
; that they can never disagree with appConfig; the defaults below are only
; what a bare ISCC run would use.
;
; Per-user by design. The app keeps only its settings, in the user's own
; APPDATA; it needs nothing machine-wide, and asking for administrator rights
; is how a small tool becomes a thing IT has to approve.

#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif
#ifndef AppName
  #define AppName "Active Control Beam & Plate"
#endif
#ifndef ExeName
  #define ExeName "ActiveControlBeamPlate.exe"
#endif
#ifndef BundleName
  #define BundleName "ActiveControlBeamPlate"
#endif
#ifndef AppUrl
  #define AppUrl "https://github.com/FrancoisCharette/activeControlBeamPlate"
#endif
#ifndef Publisher
  #define Publisher "Charette AI Group, LLC"
#endif
#ifndef WindowTitle
  #define WindowTitle AppName
#endif

#define BundleDir "..\dist\" + BundleName

[Setup]
; Fixed for the life of the application: this is what lets an upgrade replace
; an install rather than sit beside it, and what the uninstaller is found by.
AppId={{0624E302-83C1-4191-8C67-25958493CC80}
AppName={#AppName}
AppVersion={#AppVersion}
VersionInfoVersion={#AppVersion}
AppPublisher={#Publisher}
AppPublisherURL={#AppUrl}
AppSupportURL={#AppUrl}
AppUpdatesURL={#AppUrl}/releases
; The folder is named after the executable, not the app: an "&" in a path is
; read by cmd as "and then", and breaks any script that forgets to quote it.
DefaultDirName={autopf}\{#BundleName}
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
SetupIconFile=..\src\activeControlBeamPlate\resources\activeControlBeamPlate.ico
UninstallDisplayIcon={app}\{#ExeName}
UninstallDisplayName={#AppName}
OutputDir=..\dist
OutputBaseFilename=activeControlBeamPlateSetup-{#AppVersion}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
; Per-user, so there is no UAC prompt and no Program Files. The application
; writes only to APPDATA, so nothing here needs more than the user has.
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
; Shown on the first page, so the licence is read before anything is written.
LicenseFile=..\LICENSE

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a &desktop shortcut"; GroupDescription: "Shortcuts:"

[Files]
Source: "{#BundleDir}\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#ExeName}"
Name: "{group}\Uninstall {#AppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#ExeName}"; Tasks: desktopicon

[Run]
; Not "Start {#AppName}": a check box reads its "&" as a keyboard shortcut and
; would show "Beam  Plate" with the P underlined.
Filename: "{app}\{#ExeName}"; Description: "Start the app now"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
; The bundle only. Deliberately not the settings under APPDATA, which a
; reinstall - the commonest reason to uninstall - would want back.
Type: filesandordirs; Name: "{app}\_internal"

[Code]
{ A running copy holds its own files open, so replacing them mid-upgrade
  fails with a message about a file in use that says nothing about why. Ask
  first instead, in words that name the application. The main window's title
  is appConfig.windowTitle, passed in as WindowTitle.

  SuppressibleMsgBox, not MsgBox: a plain MsgBox still appears under
  /SUPPRESSMSGBOXES and would hang a silent install. Silently, the answer is
  No - abort cleanly rather than fail halfway on a file in use. }
function InitializeSetup(): Boolean;
var
  WindowHandle: HWND;
begin
  Result := True;
  WindowHandle := FindWindowByWindowName('{#WindowTitle}');
  if WindowHandle <> 0 then
    Result := SuppressibleMsgBox(
      '{#AppName} appears to be running.' + #13#10#13#10 +
      'Close it before continuing, or setup cannot replace its files.' + #13#10#13#10 +
      'Continue anyway?',
      mbConfirmation, MB_YESNO, IDNO) = IDYES;
end;
