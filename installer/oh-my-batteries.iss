; Oh My Batteries — Inno Setup script. Build with scripts\build.ps1 (passes /DAppVersion=<version>).
#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif

[Setup]
AppId={{6B0F3C1E-8E1B-4C5A-9B7E-0A7D4E2F9C31}
AppName=Oh My Batteries
AppVersion={#AppVersion}
AppPublisher=Oh My Batteries contributors
AppPublisherURL=https://github.com/guilherme-pontarolo/oh-my-batteries
AppSupportURL=https://github.com/guilherme-pontarolo/oh-my-batteries/issues
DefaultDirName={localappdata}\Programs\Oh My Batteries
DisableProgramGroupPage=yes
DisableDirPage=auto
PrivilegesRequired=lowest
CloseApplications=yes
OutputDir=Output
OutputBaseFilename=OhMyBatteries-Setup-{#AppVersion}
SetupIconFile=..\assets\icon.ico
UninstallDisplayIcon={app}\OhMyBatteries.exe
UninstallDisplayName=Oh My Batteries
WizardStyle=modern
Compression=lzma2
SolidCompression=yes
ShowLanguageDialog=auto

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[CustomMessages]
english.StartupTask=Start Oh My Batteries with Windows
brazilianportuguese.StartupTask=Iniciar o Oh My Batteries com o Windows
english.CornerTitle=Alert position
brazilianportuguese.CornerTitle=Posição do aviso
english.CornerDesc=Where should battery alerts appear?
brazilianportuguese.CornerDesc=Onde os avisos de bateria devem aparecer?
english.CornerSub=You can change this later from the tray icon menu.
brazilianportuguese.CornerSub=Dá para mudar depois pelo menu do ícone na bandeja.
english.BottomRight=Bottom right (recommended)
brazilianportuguese.BottomRight=Inferior direito (recomendado)
english.BottomLeft=Bottom left
brazilianportuguese.BottomLeft=Inferior esquerdo
english.TopRight=Top right
brazilianportuguese.TopRight=Superior direito
english.TopLeft=Top left
brazilianportuguese.TopLeft=Superior esquerdo
english.DeleteData=Also delete your Oh My Batteries settings and battery history?
brazilianportuguese.DeleteData=Apagar também as configurações e o histórico de bateria do Oh My Batteries?

[Tasks]
Name: "startup"; Description: "{cm:StartupTask}"

[InstallDelete]
; Upgrades: drop the previous version's libraries so files that are no longer shipped don't pile up.
; Only the app's own folder; user data lives in %APPDATA%\oh-my-batteries.
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "..\dist\OhMyBatteries\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\Oh My Batteries"; Filename: "{app}\OhMyBatteries.exe"

[Registry]
; Start with Windows — same value the tray menu toggles
; On an upgrade the user's current choices (made in the tray menu) are kept: these entries only apply to a first install.
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "OhMyBatteries"; ValueData: """{app}\OhMyBatteries.exe"""; Tasks: startup; Check: not IsUpgrade
; Always remove the Run value on uninstall, even if "Start with Windows" was enabled later from the tray menu
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: none; ValueName: "OhMyBatteries"; Flags: uninsdeletevalue
; Corner picked below; the app applies it to config.toml on its next start and deletes the value
Root: HKCU; Subkey: "Software\OhMyBatteries"; ValueType: string; ValueName: "InstallerCorner"; ValueData: "{code:GetCorner}"; Check: ShouldWriteCorner
Root: HKCU; Subkey: "Software\OhMyBatteries"; Flags: uninsdeletekey

[Run]
Filename: "{app}\OhMyBatteries.exe"; Description: "{cm:LaunchProgram,Oh My Batteries}"; Flags: nowait postinstall skipifsilent

[Code]
var
  CornerPage: TInputOptionWizardPage;
  Upgrade: Boolean;

function IsUpgrade: Boolean;
begin
  Result := Upgrade;
end;

function ShouldWriteCorner: Boolean;
begin
  Result := (not Upgrade) and (not WizardSilent);
end;

procedure CloseRunningApp;
var
  Code: Integer;
begin
  { the app saves its state on every reading, so closing it here loses nothing }
  Exec(ExpandConstant('{sys}\taskkill.exe'), '/F /IM OhMyBatteries.exe', '', SW_HIDE, ewWaitUntilTerminated, Code);
end;

function InitializeSetup: Boolean;
begin
  { a previous install leaves its uninstall key behind (per-user install → HKCU) }
  Upgrade := RegKeyExists(HKCU,
    'Software\Microsoft\Windows\CurrentVersion\Uninstall\{6B0F3C1E-8E1B-4C5A-9B7E-0A7D4E2F9C31}_is1');
  CloseRunningApp;
  Result := True;
end;

function InitializeUninstall: Boolean;
begin
  CloseRunningApp;
  Result := True;
end;

procedure InitializeWizard;
begin
  CornerPage := CreateInputOptionPage(wpSelectTasks, CustomMessage('CornerTitle'), CustomMessage('CornerDesc'),
    CustomMessage('CornerSub'), True, False);
  CornerPage.Add(CustomMessage('BottomRight'));
  CornerPage.Add(CustomMessage('BottomLeft'));
  CornerPage.Add(CustomMessage('TopRight'));
  CornerPage.Add(CustomMessage('TopLeft'));
  CornerPage.SelectedValueIndex := 0;
end;

function ShouldSkipPage(PageID: Integer): Boolean;
begin
  { upgrades keep the corner and "Start with Windows" chosen in the tray menu }
  Result := Upgrade and ((PageID = CornerPage.ID) or (PageID = wpSelectTasks));
end;

function GetCorner(Param: String): String;
begin
  case CornerPage.SelectedValueIndex of
    1: Result := 'bottom-left';
    2: Result := 'top-right';
    3: Result := 'top-left';
  else
    Result := 'bottom-right';
  end;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if (CurUninstallStep = usPostUninstall) and not UninstallSilent then
    if MsgBox(CustomMessage('DeleteData'), mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
      DelTree(ExpandConstant('{userappdata}\oh-my-batteries'), True, True, True);
end;
