; Oh My Batteries — Inno Setup script. Build with scripts\build.ps1 (passes /DAppVersion=<version>).
#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif

[Setup]
AppId={{6B0F3C1E-8E1B-4C5A-9B7E-0A7D4E2F9C31}
AppName=Oh My Batteries
AppVersion={#AppVersion}
AppPublisher=Oh My Batteries contributors
AppPublisherURL=https://github.com/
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

[Files]
Source: "..\dist\OhMyBatteries\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\Oh My Batteries"; Filename: "{app}\OhMyBatteries.exe"

[Registry]
; Start with Windows — same value the tray menu toggles
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "OhMyBatteries"; ValueData: """{app}\OhMyBatteries.exe"""; Flags: uninsdeletevalue; Tasks: startup
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: none; ValueName: "OhMyBatteries"; Flags: deletevalue; Check: not WizardIsTaskSelected('startup')
; Corner picked below; the app applies it to config.toml on its next start and deletes the value
Root: HKCU; Subkey: "Software\OhMyBatteries"; ValueType: string; ValueName: "InstallerCorner"; ValueData: "{code:GetCorner}"; Flags: uninsdeletekey

[Run]
Filename: "{app}\OhMyBatteries.exe"; Description: "{cm:LaunchProgram,Oh My Batteries}"; Flags: nowait postinstall skipifsilent

[Code]
var
  CornerPage: TInputOptionWizardPage;

procedure CloseRunningApp;
var
  Code: Integer;
begin
  { the app saves its state on every reading, so closing it here loses nothing }
  Exec(ExpandConstant('{sys}\taskkill.exe'), '/F /IM OhMyBatteries.exe', '', SW_HIDE, ewWaitUntilTerminated, Code);
end;

function InitializeSetup: Boolean;
begin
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
