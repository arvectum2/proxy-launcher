; APL-REL-006 / APL-WIN-009..012. Canonical Windows installer definition.
; PREPROCVER/Ver is the compiler's own encoded version identity. 0x06070100 = 6.7.1.0.
#if Ver != 0x06070100
  #error Exact Inno Setup 6.7.1 is required for the canonical Windows installer
#endif
#ifndef AppVersion
  #error AppVersion must be supplied by tools/build_windows_installer.ps1
#endif
#ifndef VersionInfoVersion
  #error VersionInfoVersion must be supplied by tools/build_windows_installer.ps1
#endif
#ifndef PayloadDir
  #error PayloadDir must be supplied by tools/build_windows_installer.ps1
#endif
#ifdef WinDivertStackPayloadDir
#ifndef WinDivertSourceCommit
  #error WinDivertSourceCommit is required with WinDivertStackPayloadDir
#endif
#endif
#define AppName "Arvectum Proxy Launcher"
#define AppPublisher "ООО «Арвектум»"
#define AppPublisherURL "https://arvectum.com"
#define AppSupportURL "https://github.com/arvectum2/proxy-launcher/issues"
#define LegacyAppDir "{userdocs}\ArvectumProxyLauncher"
#ifdef SyntheticLifecycleFixture
  ; The synthetic predecessor intentionally models the pre-0.2.5 Documents install.
  #define AppDir LegacyAppDir
  #define SetupName "Arvectum-Proxy-Launcher-" + AppVersion + "-windows-x64-setup-synthetic-predecessor"
#else
  ; 0.2.5+: keep executable payload outside Controlled Folder Access user folders.
  #define AppDir "{localappdata}\Programs\ArvectumProxyLauncher"
#ifdef WindowsAppExclusionsPreview
  #define SetupName "Arvectum-Proxy-Launcher-" + AppVersion + "-windows-x64-setup-preview"
#else
  #define SetupName "Arvectum-Proxy-Launcher-" + AppVersion + "-windows-x64-setup"
#endif
#endif
#define RepairExeName "Arvectum Proxy Launcher Repair.exe"

[Setup]
AppId={{6A5A0706-4015-4EAF-BFA1-25EF435C9E1B}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher={#AppPublisher}
AppPublisherURL={#AppPublisherURL}
AppSupportURL={#AppSupportURL}
DefaultDirName={#AppDir}
; Never reuse the pre-0.2.5 Documents path persisted by an older AppId install.
UsePreviousAppDir=no
PrivilegesRequired=lowest
DisableProgramGroupPage=yes
OutputBaseFilename={#SetupName}
OutputDir=..\out\installer
SetupIconFile=..\assets\arvectum.ico
UninstallDisplayIcon={app}\Arvectum Proxy Launcher.exe
Uninstallable=yes
Compression=lzma2
SolidCompression=yes
CloseApplications=no
VersionInfoVersion={#VersionInfoVersion}
VersionInfoProductVersion={#VersionInfoVersion}
VersionInfoProductTextVersion={#AppVersion}
VersionInfoCompany={#AppPublisher}
VersionInfoDescription=Arvectum Proxy Launcher Windows Installer
VersionInfoProductName={#AppName}
VersionInfoCopyright=© 2026 ООО «Арвектум». All rights reserved.
VersionInfoOriginalFileName={#SetupName}.exe

[Files]
; All required files are compiled into the setup executable; no portable folder is consulted at install time.
; The application stays in {tmp} until the late transactional handover in ssPostInstall.
Source: "{#PayloadDir}\Arvectum Proxy Launcher.exe"; DestDir: "{tmp}"; Flags: deleteafterinstall
#ifndef WinDivertStackPayloadDir
Source: "{#PayloadDir}\build_manifest.json"; DestDir: "{app}"; Flags: ignoreversion
#endif
Source: "{#PayloadDir}\build_manifest.json"; Flags: dontcopy
Source: "{#PayloadDir}\upgrade_helper.ps1"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#PayloadDir}\uninstall_helper.ps1"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#PayloadDir}\upgrade_helper.ps1"; Flags: dontcopy
#ifdef NativeStackPayloadDir
Source: "{#PayloadDir}\native_stack_helper.ps1"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#PayloadDir}\native_stack_helper.ps1"; Flags: dontcopy
Source: "{#NativeStackPayloadDir}\ArvectumProxyRoutingCallout.sys"; Flags: dontcopy
Source: "{#NativeStackPayloadDir}\ArvectumProxyRoutingCallout.inf"; Flags: dontcopy
Source: "{#NativeStackPayloadDir}\ArvectumProxyRoutingCallout.cat"; Flags: dontcopy
Source: "{#NativeStackPayloadDir}\ArvectumProxyRoutingService.exe"; Flags: dontcopy
Source: "{#NativeStackPayloadDir}\ArvectumDriverPackageTool.exe"; Flags: dontcopy
Source: "{#NativeStackPayloadDir}\native-stack-bundle.json"; Flags: dontcopy
#endif
#ifdef WindowsAppExclusionsPreview
Source: "{#PayloadDir}\windows_preview_mode_helper.ps1"; DestDir: "{app}"; Flags: ignoreversion
#endif
#ifdef WinDivertStackPayloadDir
Source: "{#PayloadDir}\windivert_service_helper.ps1"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#PayloadDir}\windivert_service_helper.ps1"; Flags: dontcopy
Source: "{#WinDivertStackPayloadDir}\ArvectumProxyWinDivertRoutingService.exe"; Flags: dontcopy
Source: "{#WinDivertStackPayloadDir}\WinDivert.dll"; Flags: dontcopy
Source: "{#WinDivertStackPayloadDir}\WinDivert64.sys"; Flags: dontcopy
Source: "{#WinDivertStackPayloadDir}\WinDivert-LICENSE"; Flags: dontcopy
Source: "{#WinDivertStackPayloadDir}\windivert-dependency.json"; Flags: dontcopy
Source: "{#WinDivertStackPayloadDir}\windivert-stack-build.json"; Flags: dontcopy
#endif
Source: "{#PayloadDir}\LICENSE.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#PayloadDir}\THIRD_PARTY_NOTICES.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#PayloadDir}\THIRD_PARTY_LICENSES\*"; DestDir: "{app}\THIRD_PARTY_LICENSES"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\INSTALL.txt"; DestDir: "{app}"; Flags: ignoreversion

[UninstallDelete]
Type: files; Name: "{app}\Arvectum Proxy Launcher.exe"
#ifdef WinDivertStackPayloadDir
Type: files; Name: "{app}\build_manifest.json"
#endif
Type: files; Name: "{app}\Arvectum Proxy Launcher.exe.new"
Type: files; Name: "{app}\Arvectum Proxy Launcher.exe.old"
Type: files; Name: "{app}\{#RepairExeName}"
Type: files; Name: "{app}\native_stack_helper.ps1"
Type: files; Name: "{app}\windows_preview_mode_helper.ps1"
Type: files; Name: "{app}\windivert_service_helper.ps1"
Type: files; Name: "{app}\.arvectum-install-owner"

[Icons]
Name: "{autoprograms}\Arvectum Proxy Launcher"; Filename: "{app}\Arvectum Proxy Launcher.exe"; WorkingDir: "{app}"
Name: "{autoprograms}\Repair Arvectum Proxy Launcher"; Filename: "{app}\{#RepairExeName}"; Parameters: "/SP-"; WorkingDir: "{app}"
; No desktop shortcut: Desktop may itself be protected by Controlled Folder Access.

[Code]
var
  PostInstallIncomplete: Boolean;

function GetCustomSetupExitCode(): Integer;
begin
  Result := 0;
  if PostInstallIncomplete then Result := 20;
end;

function RunEmbeddedHelper(const Helper, Arguments: String; var ErrorText: String): Boolean;
var
  PowerShell, HelperPath: String;
  ExitCode: Integer;
begin
  ExtractTemporaryFile(Helper);
  ExtractTemporaryFile('Arvectum Proxy Launcher.exe');
  ExtractTemporaryFile('build_manifest.json');
#ifdef NativeStackPayloadDir
  ExtractTemporaryFile('native_stack_helper.ps1');
  ExtractTemporaryFile('ArvectumProxyRoutingCallout.sys');
  ExtractTemporaryFile('ArvectumProxyRoutingCallout.inf');
  ExtractTemporaryFile('ArvectumProxyRoutingCallout.cat');
  ExtractTemporaryFile('ArvectumProxyRoutingService.exe');
  ExtractTemporaryFile('ArvectumDriverPackageTool.exe');
  ExtractTemporaryFile('native-stack-bundle.json');
  ForceDirectories(ExpandConstant('{tmp}\native'));
  FileCopy(ExpandConstant('{tmp}\ArvectumProxyRoutingCallout.sys'),
    ExpandConstant('{tmp}\native\ArvectumProxyRoutingCallout.sys'), False);
  FileCopy(ExpandConstant('{tmp}\ArvectumProxyRoutingCallout.inf'),
    ExpandConstant('{tmp}\native\ArvectumProxyRoutingCallout.inf'), False);
  FileCopy(ExpandConstant('{tmp}\ArvectumProxyRoutingCallout.cat'),
    ExpandConstant('{tmp}\native\ArvectumProxyRoutingCallout.cat'), False);
  FileCopy(ExpandConstant('{tmp}\ArvectumProxyRoutingService.exe'),
    ExpandConstant('{tmp}\native\ArvectumProxyRoutingService.exe'), False);
  FileCopy(ExpandConstant('{tmp}\ArvectumDriverPackageTool.exe'),
    ExpandConstant('{tmp}\native\ArvectumDriverPackageTool.exe'), False);
  FileCopy(ExpandConstant('{tmp}\native-stack-bundle.json'),
    ExpandConstant('{tmp}\native\native-stack-bundle.json'), False);
#endif
  HelperPath := ExpandConstant('{tmp}\' + Helper);
  PowerShell := ExpandConstant('{sys}\WindowsPowerShell\v1.0\powershell.exe');
  // Do not use PowerShell file-mode execution here. Under enforced App Control / UMCI,
  // Windows PowerShell 5.1 treats that mode as local-scope execution and rejects the
  // transition from a CLM host session into an exact-hash trusted FullLanguage script.
  // Passing the script path directly invokes the trusted script without dot-sourcing.
  Result := Exec(PowerShell, '-NoProfile -ExecutionPolicy Bypass "' + HelperPath + '" ' + Arguments,
    '', SW_HIDE, ewWaitUntilTerminated, ExitCode);
  if (not Result) or (ExitCode <> 0) then begin
    ErrorText := 'InstallFailure: ' + Helper + ' failed with exit code ' + IntToStr(ExitCode);
    Result := False;
  end;
end;

#ifdef WinDivertStackPayloadDir
procedure PrepareWinDivertTempPayload();
begin
  ExtractTemporaryFile('windivert_service_helper.ps1');
  ExtractTemporaryFile('ArvectumProxyWinDivertRoutingService.exe');
  ExtractTemporaryFile('WinDivert.dll');
  ExtractTemporaryFile('WinDivert64.sys');
  ExtractTemporaryFile('WinDivert-LICENSE');
  ExtractTemporaryFile('windivert-dependency.json');
  ExtractTemporaryFile('windivert-stack-build.json');
  ForceDirectories(ExpandConstant('{tmp}\windivert'));
  if not FileCopy(
    ExpandConstant('{tmp}\ArvectumProxyWinDivertRoutingService.exe'),
    ExpandConstant('{tmp}\windivert\ArvectumProxyWinDivertRoutingService.exe'), False) then
    RaiseException('InstallFailure: could not stage WinDivert routing service.');
  if not FileCopy(ExpandConstant('{tmp}\WinDivert.dll'),
    ExpandConstant('{tmp}\windivert\WinDivert.dll'), False) then
    RaiseException('InstallFailure: could not stage WinDivert.dll.');
  if not FileCopy(ExpandConstant('{tmp}\WinDivert64.sys'),
    ExpandConstant('{tmp}\windivert\WinDivert64.sys'), False) then
    RaiseException('InstallFailure: could not stage WinDivert64.sys.');
  if not FileCopy(ExpandConstant('{tmp}\WinDivert-LICENSE'),
    ExpandConstant('{tmp}\windivert\WinDivert-LICENSE'), False) then
    RaiseException('InstallFailure: could not stage WinDivert license.');
  if not FileCopy(ExpandConstant('{tmp}\windivert-dependency.json'),
    ExpandConstant('{tmp}\windivert\windivert-dependency.json'), False) then
    RaiseException('InstallFailure: could not stage WinDivert dependency manifest.');
  if not FileCopy(ExpandConstant('{tmp}\windivert-stack-build.json'),
    ExpandConstant('{tmp}\windivert\windivert-stack-build.json'), False) then
    RaiseException('InstallFailure: could not stage WinDivert build manifest.');
end;

#endif

function HelperArguments(const Extra: String): String;
begin
  Result := '-PayloadRoot "' + ExpandConstant('{tmp}') +
    '" -InstallRoot "' + ExpandConstant('{app}') +
    '" -LegacyInstallRoot "' + ExpandConstant('{#LegacyAppDir}') + '"';
#ifdef NativeStackPayloadDir
  Result := Result + ' -NativePayloadRoot "' + ExpandConstant('{tmp}\native') + '"';
#endif
#ifdef WinDivertStackPayloadDir
  if Extra <> '-PreflightOnly' then
    begin
      Result := Result + ' -WinDivertPayloadRoot "' +
        ExpandConstant('{tmp}\windivert') + '"';
      if CompareText(ExpandConstant('{srcexe}'),
          ExpandConstant('{app}\{#RepairExeName}')) = 0 then
        Result := Result + ' -KeepRepairInstaller'
      else
        Result := Result + ' -RepairInstallerSource "' +
          ExpandConstant('{srcexe}') + '"';
    end;
#endif
#ifdef SignedWinDivertHelper
  Result := Result + ' -RequireSignedWinDivertHelper';
#endif
  if Extra <> '' then
    Result := Result + ' ' + Extra;
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var ErrorText: String;
begin
  // Contract: preflight is observational only. It may validate/log, but it must
  // not stop the current runtime, restore network state, or mutate install roots.
  Result := '';
  if not RunEmbeddedHelper('upgrade_helper.ps1', HelperArguments('-PreflightOnly'), ErrorText) then
    Result := ErrorText;
end;

procedure InstallVerifiedPayload();
var ErrorText: String;
begin
#ifdef WinDivertStackPayloadDir
  PrepareWinDivertTempPayload();
#endif
  if not RunEmbeddedHelper('upgrade_helper.ps1', HelperArguments(''), ErrorText) then
    RaiseException(ErrorText);
end;

procedure CacheRepairInstaller();
var
  SourcePath, TargetPath: String;
begin
  SourcePath := ExpandConstant('{srcexe}');
  TargetPath := ExpandConstant('{app}\{#RepairExeName}');
  if CompareText(SourcePath, TargetPath) <> 0 then begin
    if not CopyFile(SourcePath, TargetPath, False) then
      RaiseException('InstallFailure: could not cache the Windows repair installer.');
  end;
  if not FileExists(TargetPath) then
    RaiseException('InstallFailure: cached Windows repair installer is missing.');
end;

procedure CommitInstallOwnership();
begin
  // The marker is a claim that the canonical executable was committed. Creating
  // it before InstallVerifiedPayload makes a fresh LocalAppData directory look
  // like a prior installation and can hide the real Documents predecessor.
  if not SaveStringToFile(ExpandConstant('{app}\.arvectum-install-owner'),
    'ARVECTUM_PROXY_LAUNCHER_INSTALL_OWNER' + #13#10, False) then
    RaiseException('InstallFailure: could not commit the installation ownership marker.');
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then begin
    PostInstallIncomplete := True;
    // Finish ordinary Inno writes first. Only then perform the runtime/network
    // handover so an earlier Setup/CFA failure leaves the old runtime untouched.
#ifdef WinDivertStackPayloadDir
    // The helper performs native admission before replacing the EXE.
    // Its transaction also stages and commits the verified repair cache.
    InstallVerifiedPayload();
#else
    CacheRepairInstaller();
    InstallVerifiedPayload();
#endif
    // Commit ownership only after the exact application payload and runtime
    // handover have succeeded. A failed partial install must remain unowned.
    CommitInstallOwnership();
    PostInstallIncomplete := False;
  end;
end;

function RunInstalledUninstallHelper(var ErrorText: String): Boolean;
var
  PowerShell, HelperPath: String;
  ExitCode: Integer;
begin
  HelperPath := ExpandConstant('{app}\uninstall_helper.ps1');
  if not FileExists(HelperPath) then begin
    ErrorText := 'InstallFailure: installed uninstall helper is missing.';
    Result := False;
    exit;
  end;
  PowerShell := ExpandConstant('{sys}\WindowsPowerShell\v1.0\powershell.exe');
  // Same WDAC/CLM boundary rule as RunEmbeddedHelper: invoke the trusted script directly.
  Result := Exec(PowerShell, '-NoProfile -ExecutionPolicy Bypass "' + HelperPath + '" -InstallRoot "' + ExpandConstant('{app}') + '"', '', SW_HIDE, ewWaitUntilTerminated, ExitCode);
  if (not Result) or (ExitCode <> 0) then begin
    ErrorText := 'InstallFailure: installed uninstall helper failed with exit code ' + IntToStr(ExitCode);
    Result := False;
  end;
end;

#ifdef WinDivertStackPayloadDir
function RunInstalledWinDivertUninstallHelper(var ErrorText: String): Boolean;
var
  PowerShell, HelperPath, Arguments: String;
  ExitCode: Integer;
begin
  HelperPath := ExpandConstant('{app}\windivert_service_helper.ps1');
  if not FileExists(HelperPath) then begin
    ErrorText := 'InstallFailure: installed WinDivert helper is missing.';
    Result := False;
    exit;
  end;
  PowerShell := ExpandConstant('{sys}\WindowsPowerShell\v1.0\powershell.exe');
#ifdef SignedWinDivertHelper
  Arguments := '-NoProfile -ExecutionPolicy AllSigned "' + HelperPath +
    '" -Action Uninstall -RequireSignedPayload';
#else
  Arguments := '-NoProfile -ExecutionPolicy Bypass "' + HelperPath +
    '" -Action Uninstall';
#endif
  Result := ShellExec('runas', PowerShell, Arguments, '', SW_HIDE,
    ewWaitUntilTerminated, ExitCode);
  if (not Result) or (ExitCode <> 0) then begin
    ErrorText := 'InstallFailure: WinDivert service uninstall failed with exit code ' +
      IntToStr(ExitCode);
    Result := False;
  end;
end;
#endif

function InitializeUninstall(): Boolean;
var ErrorText: String;
begin
  // Restore the application's owned routes/network before removing native support.
  Result := RunInstalledUninstallHelper(ErrorText);
  if not Result then begin
    SuppressibleMsgBox(ErrorText, mbError, MB_OK, IDOK);
    exit;
  end;
#ifdef WinDivertStackPayloadDir
  Result := RunInstalledWinDivertUninstallHelper(ErrorText);
  if not Result then
    SuppressibleMsgBox(ErrorText, mbError, MB_OK, IDOK);
#endif
end;
