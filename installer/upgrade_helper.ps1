[CmdletBinding()]
param(
  [Parameter(Mandatory)] [string]$PayloadRoot,
  [Parameter(Mandatory)] [string]$InstallRoot,
  [string]$LegacyInstallRoot,
  [string]$WinDivertPayloadRoot,
  [string]$RepairInstallerSource,
  [switch]$KeepRepairInstaller,
  [switch]$RequireSignedWinDivertHelper,
  [switch]$PreflightOnly
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$StateRoot = Join-Path $env:LOCALAPPDATA 'Arvectum\ProxyLauncher'
$LogPath = Join-Path $StateRoot 'install.log'
$RunPath = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run'
$RecoveryRunName = 'ArvectumProxyLauncherRecovery'
$HandoverIntentPath = Join-Path $StateRoot 'installer-handover-pending.json'
$HandoverBackupRoot = Join-Path $StateRoot 'installer-handover-backup'
New-Item -ItemType Directory -Force -Path $StateRoot | Out-Null

function Write-InstallLog([string]$Message) {
  Add-Content -LiteralPath $LogPath -Value "$(Get-Date -Format o) $Message" -Encoding utf8
}

function Get-Sha256([string]$Path) {
  $CertUtil = Join-Path $env:SystemRoot 'System32\certutil.exe'
  if (-not (Test-Path -LiteralPath $CertUtil -PathType Leaf)) { throw 'certutil.exe not found in System32' }
  $output = & $CertUtil -hashfile $Path SHA256
  if ($LASTEXITCODE -ne 0) { throw "certutil SHA256 failed for $Path" }
  $hash = @()
  foreach ($line in $output) {
    $stripped = $line -replace '^\s+|\s+$'
    if ($stripped -match '^[0-9A-Fa-f]{64}$') { $hash += $stripped }
  }
  if ($hash.Count -eq 0) { throw "certutil SHA256 produced no hash candidate for $Path" }
  if ($hash.Count -gt 1) { throw "certutil SHA256 produced multiple hash candidates for $Path" }
  return $hash[0]
}

function Test-ExactPath([string]$Candidate, [string]$Expected) {
  if (-not $Candidate -or -not $Expected) { return $false }
  try {
    $resolvedCandidate = (Resolve-Path -LiteralPath $Candidate -ErrorAction Stop).Path -replace '\\+$'
  } catch {
    Write-InstallLog "Test-ExactPath RESOLVE_FAILED Candidate='$Candidate'"
    return $false
  }
  try {
    $resolvedExpected = (Resolve-Path -LiteralPath $Expected -ErrorAction Stop).Path -replace '\\+$'
  } catch {
    Write-InstallLog "Test-ExactPath RESOLVE_FAILED Expected='$Expected'"
    return $false
  }
  $result = $resolvedCandidate -ieq $resolvedExpected
  Write-InstallLog "Test-ExactPath Candidate='$Candidate' Expected='$Expected' ResolvedCandidate='$resolvedCandidate' ResolvedExpected='$resolvedExpected' Match=$result"
  return $result
}

function Get-RecoveryBackups {
  @('proxy_internet_backup.json','proxy_env_backup.json') |
    ForEach-Object { Join-Path $StateRoot $_ } |
    Where-Object { Test-Path -LiteralPath $_ -PathType Leaf }
}

function Get-OwnedProcesses([string]$Exe) {
  if (-not $Exe -or -not (Test-Path -LiteralPath $Exe -PathType Leaf)) { return @() }
  @(Get-CimInstance Win32_Process -Filter "Name='Arvectum Proxy Launcher.exe'" -ErrorAction Stop |
    Where-Object { $_.ExecutablePath -and (Test-ExactPath $_.ExecutablePath $Exe) })
}

function Stop-OwnedProcess([string]$Exe) {
  foreach ($process in @(Get-OwnedProcesses $Exe)) {
    Stop-Process -Id $process.ProcessId -Force -ErrorAction Stop
  }
}

function Test-OwnedStartCommand([string]$Command, [string]$ExpectedExe) {
  if (-not $Command -or -not $ExpectedExe) { return $false }
  if ($Command -notmatch '^\s*"([^"]+)"\s+--start\s*$') { return $false }
  return Test-ExactPath $matches[1] $ExpectedExe
}

function Get-RunValue([string]$Name) {
  try {
    $item = Get-ItemProperty -Path $RunPath -ErrorAction Stop
  } catch [System.Management.Automation.ItemNotFoundException] {
    return $null
  }
  $property = $item.PSObject.Properties[$Name]
  if ($null -eq $property) { return $null }
  return [string]$property.Value
}

function Remove-StaleRecoveryRun([string]$ExpectedExe) {
  if (@(Get-RecoveryBackups).Count -ne 0) { return }
  $value = Get-RunValue $RecoveryRunName
  if (-not $value) { return }
  if ($ExpectedExe -and (Test-OwnedStartCommand $value $ExpectedExe)) {
    Remove-ItemProperty -Path $RunPath -Name $RecoveryRunName -ErrorAction Stop
    Write-InstallLog 'stale owned recovery Run value removed'
  }
}

function Clear-HandoverBackup {
  if ((Get-Item -LiteralPath $HandoverBackupRoot -Force).Attributes -band [IO.FileAttributes]::ReparsePoint) {
    throw 'handover backup is a reparse point; preserved for review'
  }
  $known = @('previous-build-manifest.json','previous-repair.exe')
  $items = @(Get-ChildItem -LiteralPath $HandoverBackupRoot -Force)
  if (@($items | Where-Object { $_.PSIsContainer -or $_.Name -notin $known -or ($_.Attributes -band [IO.FileAttributes]::ReparsePoint) }).Count) {
    throw 'unexpected handover backup contents; preserved for review'
  }
  foreach ($item in $items) { Remove-Item -LiteralPath $item.FullName -Force -ErrorAction Stop }
  Remove-Item -LiteralPath $HandoverBackupRoot -Force -ErrorAction Stop
}

function Assert-PreflightRecoverySafe([string]$PreviousExe) {
  if ((Test-Path -LiteralPath $HandoverIntentPath) -or (Test-Path -LiteralPath $HandoverBackupRoot)) {
    throw 'unresolved installer handover; explicit verified recovery required before maintenance'
  }
  $backups = @(Get-RecoveryBackups)
  if ($backups.Count -ne 0 -and (-not $PreviousExe -or -not (Test-Path -LiteralPath $PreviousExe -PathType Leaf))) {
    throw 'recovery backups remain but the installed Launcher executable is missing; repair is blocked until network recovery can be proven'
  }
  $recovery = Get-RunValue $RecoveryRunName
  if ($recovery) {
    if (-not $PreviousExe -or -not (Test-OwnedStartCommand $recovery $PreviousExe)) {
      throw 'conflicting recovery autostart is not owned'
    }
  }
}

function Assert-RecoverySafe([string]$ExpectedExe) {
  $backups = @(Get-RecoveryBackups)
  if ($backups.Count -ne 0) { throw 'recovery backups remain after stopping the previous version' }
  $recovery = Get-RunValue $RecoveryRunName
  if ($recovery -and (-not $ExpectedExe -or -not (Test-OwnedStartCommand $recovery $ExpectedExe))) {
    throw 'conflicting recovery autostart is not owned'
  }
}

function Remove-StalePid([string]$ExpectedExe) {
  $pidPath = Join-Path $StateRoot 'proxy_core.pid'
  if (-not (Test-Path -LiteralPath $pidPath -PathType Leaf)) { return }
  $raw = (Get-Content -LiteralPath $pidPath -Raw -ErrorAction SilentlyContinue) -replace '^\s+|\s+$'
  $parsedPid = 0
  $validPid = $false
  if ($raw -match '^\d+$') {
    try { $parsedPid = [int]$Matches[0]; $validPid = $true } catch { $validPid = $false }
  } else {
    try {
      $record = $raw | ConvertFrom-Json
      $parsedPid = [int]$record.pid
      $validPid = $parsedPid -gt 0
    } catch { $validPid = $false }
  }
  $process = $null
  if ($validPid -and $parsedPid -gt 0) {
    $process = Get-CimInstance Win32_Process -Filter "ProcessId=$parsedPid" -ErrorAction SilentlyContinue
  }
  if (-not $process -or -not $process.ExecutablePath -or -not $ExpectedExe -or -not (Test-ExactPath $process.ExecutablePath $ExpectedExe)) {
    Remove-Item -LiteralPath $pidPath -Force -ErrorAction Stop
    Write-InstallLog 'stale runtime PID removed'
  }
}

function Clear-StaleMaintenanceState([string]$ExpectedExe) {
  if (@(Get-RecoveryBackups).Count -ne 0) {
    throw 'refusing stale-state cleanup while recovery backups exist'
  }
  Remove-StaleRecoveryRun $ExpectedExe
  Remove-StalePid $ExpectedExe
  foreach ($suffix in @('.new','.old')) {
    $candidate = "$ExpectedExe$suffix"
    if (Test-Path -LiteralPath $candidate -PathType Leaf) {
      Remove-Item -LiteralPath $candidate -Force -ErrorAction Stop
      Write-InstallLog "stale transactional artifact removed: $suffix"
    }
  }
}

function Invoke-PreviousRollback([string]$ExistingExe) {
  $backups = @(Get-RecoveryBackups)
  if ($backups.Count -gt 0) {
    if (-not $ExistingExe -or -not (Test-Path -LiteralPath $ExistingExe -PathType Leaf)) {
      throw 'recovery backups remain but the installed Launcher executable is missing; repair is blocked until network recovery can be proven'
    }
    Write-InstallLog 'waiting for previous-version network rollback'
    $rollback = Start-Process -FilePath $ExistingExe -ArgumentList '--stop' -Wait -PassThru
    if ($rollback.ExitCode -ne 0) { throw 'previous version did not complete network rollback' }
    if (@(Get-RecoveryBackups).Count -gt 0) { throw 'recovery backups remain after previous-version rollback' }
    Write-InstallLog 'previous-version network rollback completed'
  }
  if ($ExistingExe) { Stop-OwnedProcess $ExistingExe }
}

function Get-PreviousInstallRoot {
  $candidates = @($InstallRoot)
  if ($LegacyInstallRoot) { $candidates += $LegacyInstallRoot }
  $seen = @{}
  foreach ($root in $candidates) {
    if (-not $root) { continue }
    $key = $root -replace '\\+$',''
    if ($seen.ContainsKey($key)) { continue }
    $seen[$key] = $true
    $exe = Join-Path $root 'Arvectum Proxy Launcher.exe'
    $marker = Join-Path $root '.arvectum-install-owner'
    if ((Test-Path -LiteralPath $exe -PathType Leaf) -or (Test-Path -LiteralPath $marker -PathType Leaf)) {
      return $root
    }
  }
  return $null
}

function Get-MaintenanceKind([string]$ExistingRoot, [string]$ExistingExe, [string]$OwnerMarker, $IncomingManifest) {
  if (-not $ExistingRoot -or (-not (Test-Path -LiteralPath $ExistingExe -PathType Leaf) -and -not (Test-Path -LiteralPath $OwnerMarker -PathType Leaf))) {
    return 'INSTALL'
  }
  $installedManifestPath = Join-Path $ExistingRoot 'build_manifest.json'
  if (Test-Path -LiteralPath $installedManifestPath -PathType Leaf) {
    try {
      $installedManifest = Get-Content -LiteralPath $installedManifestPath -Raw | ConvertFrom-Json
      $installedVersion = [string]$installedManifest.version
      $incomingVersion = [string]$IncomingManifest.version
      if ($installedVersion -and $incomingVersion -and $installedVersion -ne $incomingVersion) {
        return 'UPGRADE'
      }
    } catch {
      Write-InstallLog "installed manifest could not be classified: $($_.Exception.Message)"
    }
  }
  return 'REPAIR'
}

function Assert-NativeInstallAdmission {
  $common = (Get-ItemProperty -LiteralPath 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\Shell Folders' -Name 'Common AppData' -ErrorAction Stop).'Common AppData'
  $programFiles = (Get-ItemProperty -LiteralPath 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion' -Name 'ProgramFilesDir' -ErrorAction Stop).ProgramFilesDir
  if (-not $common -or $common -ine $env:ProgramData -or
      -not $programFiles -or $programFiles -ine $env:ProgramFiles) { throw 'native installation roots unavailable' }
  $legacy = Join-Path $common 'Arvectum\ProxyLauncher'
  $protected = Join-Path $programFiles 'Arvectum-WinDivert'
  $svc = Get-CimInstance Win32_Service -Filter "Name='ArvectumProxyWinDivertRouting'" -ErrorAction Stop
  Assert-NativeInstallLayoutEvidence $legacy $protected $svc
}

function Assert-NativeInstallLayoutEvidence([string]$Legacy,[string]$Protected,$Service) {
  # Early read-only refusal, before Inno writes ownership or stops the app.
  # The elevated native helper independently repeats layout admission.
  if ((Test-Path -LiteralPath (Join-Path $Legacy 'WinDivert')) -or
      (Test-Path -LiteralPath (Join-Path $Legacy 'windivert-stack.json'))) {
    throw 'Legacy WinDivert installation requires separately verified migration; in-place install refused.'
  }
  if ($null -ne $Service) {
    $expected = '"' + (Join-Path $Protected 'WinDivert\ArvectumProxyWinDivertRoutingService.exe') + '"'
    if ($Service.PathName -ine $expected) {
      throw 'Foreign or legacy WinDivert service requires separately verified migration.'
    }
  }
}

function Test-OrdinaryProxyRecovery {
  # Recovery without the per-app backend is allowed only if no application
  # routing policy or unresolved ownership exists. Do not remove either.
  $root = Get-Item -LiteralPath $StateRoot -Force -ErrorAction Stop
  if (-not $root.PSIsContainer -or ($root.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
    return $false
  }
  $names = @('app_exclusions.json','windows_windivert_routing_ownership.json')
  # Enumerate entries, including broken links; absence of a link target is
  # not evidence that the user's routing policy is absent.
  $present = @(Get-ChildItem -LiteralPath $StateRoot -Force -ErrorAction Stop |
    Where-Object { $_.Name -in $names })
  return ($present.Count -eq 0)
}

function Get-NativeHandoverIdentity {
  # Observational comparison only. This is not an authority to perform
  # elevated rollback or to trust a user-writable service image.
  $common = (Get-ItemProperty -LiteralPath 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\Shell Folders' -Name 'Common AppData' -ErrorAction Stop).'Common AppData'
  if (-not $common -or $common -ine $env:ProgramData) { throw 'native common data path unavailable or inconsistent' }
  $programFiles = (Get-ItemProperty -LiteralPath 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion' -Name 'ProgramFilesDir' -ErrorAction Stop).ProgramFilesDir
  if (-not $programFiles -or $programFiles -ine $env:ProgramFiles) { throw 'native program files path unavailable or inconsistent' }
  $legacy = Join-Path $common 'Arvectum\ProxyLauncher'
  $protected = Join-Path $programFiles 'Arvectum-WinDivert'
  $legacyPresent = (Test-Path -LiteralPath (Join-Path $legacy 'WinDivert')) -or
    (Test-Path -LiteralPath (Join-Path $legacy 'windivert-stack.json'))
  $protectedPresent = Test-Path -LiteralPath $protected
  if ($legacyPresent -and $protectedPresent) { throw 'ambiguous native handover layouts' }
  $root = if ($legacyPresent) { $legacy } else { $protected }
  $stack = Join-Path $root 'WinDivert'
  $marker = Join-Path $root 'windivert-stack.json'
  $svc = Get-CimInstance Win32_Service -Filter "Name='ArvectumProxyWinDivertRouting'" -ErrorAction Stop
  $driver = Get-CimInstance Win32_SystemDriver -Filter "Name='WinDivert'" -ErrorAction Stop
  if ($null -eq $svc -and -not (Test-Path -LiteralPath $stack) -and -not (Test-Path -LiteralPath $marker)) {
    if ($null -ne $driver -or
        (Test-Path -LiteralPath 'HKLM:\SYSTEM\CurrentControlSet\Services\WinDivert' -ErrorAction Stop) -or
        (Test-Path -LiteralPath 'HKLM:\SYSTEM\CurrentControlSet\Services\ArvectumProxyWinDivertRouting' -ErrorAction Stop)) {
      throw 'unowned native driver or service registration prevents handover identity verification'
    }
    return 'absent'
  }
  if ($null -eq $svc -or -not (Test-Path -LiteralPath $stack -PathType Container) -or
      -not (Test-Path -LiteralPath $marker -PathType Leaf)) { throw 'incomplete native handover identity' }
  foreach ($path in @($common,$root,(Split-Path -Parent $root),$stack,$marker)) {
    if ((Get-Item -LiteralPath $path -Force).Attributes -band [IO.FileAttributes]::ReparsePoint) {
      throw 'native handover ancestor or marker is a reparse point'
    }
  }
  $servicePath = Join-Path $stack 'ArvectumProxyWinDivertRoutingService.exe'
  if ($svc.PathName -ine ('"' + $servicePath + '"') -or $svc.StartName -ine 'LocalSystem' -or
      $svc.StartMode -ne 'Auto' -or $svc.ServiceType -ne 'Own Process' -or
      $svc.State -notin @('Running','Stopped')) { throw 'unexpected native service identity' }
  $names = @('ArvectumProxyWinDivertRoutingService.exe','WinDivert.dll','WinDivert64.sys','WinDivert-LICENSE','windivert-dependency.json')
  $items = @(Get-ChildItem -LiteralPath $stack -Force)
  if ($items.Count -ne $names.Count -or @($items | Where-Object { $_.PSIsContainer -or $_.Name -notin $names }).Count) {
    throw 'unexpected native handover file set'
  }
  $files = [ordered]@{}
  foreach ($name in $names) {
    $path = Join-Path $stack $name
    if ((Get-Item -LiteralPath $path -Force).Attributes -band [IO.FileAttributes]::ReparsePoint) {
      throw 'native handover file is a reparse point'
    }
    $files[$name] = Get-Sha256 $path
  }
  $markerHash = Get-Sha256 $marker
  $owned = Get-Content -LiteralPath $marker -Raw | ConvertFrom-Json
  if ($owned.schema -cne 'arvectum.proxy.windows-windivert-stack.v1' -or
      $owned.install_root -ine $stack -or $owned.service.name -cne 'ArvectumProxyWinDivertRouting' -or
      $owned.service.filename -cne $names[0] -or $owned.service.sha256 -ine $files[$names[0]] -or
      $owned.dependency.dll_sha256 -ine $files['WinDivert.dll'] -or
      $owned.dependency.driver_sha256 -ine $files['WinDivert64.sys'] -or
      $owned.dependency.license_sha256 -ine $files['WinDivert-LICENSE'] -or
      (Get-Sha256 $marker) -ine $markerHash) {
    throw 'native handover marker mismatch'
  }
  $driverIdentity = $null
  if ($null -ne $driver) {
    $driverIdentity = [ordered]@{path=[string]$driver.PathName; state=[string]$driver.State; mode=[string]$driver.StartMode}
  }
  return ([ordered]@{
    service_path = [string]$svc.PathName
    state = [string]$svc.State
    marker_hash = $markerHash
    files = $files
    driver = $driverIdentity
  } | ConvertTo-Json -Depth 5 -Compress)
}

function Assert-SignedWinDivertPayload($Manifest) {
  $flag = $Manifest.PSObject.Properties['windivert_helper_authenticode_signed']
  if (-not $RequireSignedWinDivertHelper -and -not ($flag -and $flag.Value -eq $true)) { return }
  if (-not $flag -or $flag.Value -ne $true -or
      [string]$Manifest.windivert_helper_signer_thumbprint -cnotmatch '^[A-F0-9]{40}$') {
    throw 'Signed WinDivert maintenance policy missing or malformed'
  }
  $paths = @((Join-Path $PayloadRoot 'Arvectum Proxy Launcher.exe'))
  if (-not $PreflightOnly) {
    if (-not $WinDivertPayloadRoot) { throw 'Signed WinDivert payload missing' }
    $helper = Join-Path $PayloadRoot 'windivert_service_helper.ps1'
    $service = Join-Path $WinDivertPayloadRoot 'ArvectumProxyWinDivertRoutingService.exe'
    if ((Get-Sha256 $helper) -ine $Manifest.windivert_service_helper_sha256 -or
        (Get-Sha256 $service) -ine $Manifest.windivert_service_sha256) {
      throw 'Signed native payload hash mismatch'
    }
    $paths += @($helper,$service)
  }
  foreach ($path in $paths) {
    $signature = Get-AuthenticodeSignature -LiteralPath $path
    if ($signature.Status.ToString() -cne 'Valid' -or -not $signature.SignerCertificate -or
        $signature.SignerCertificate.Thumbprint -ine $Manifest.windivert_helper_signer_thumbprint) {
      throw 'Signed WinDivert payload publisher verification failed'
    }
  }
}

function Invoke-WinDivertHandover($Manifest) {
  if (-not $WinDivertPayloadRoot) { return }
  $helper = Join-Path $PayloadRoot 'windivert_service_helper.ps1'
  if ((Get-Sha256 $helper) -ine [string]$Manifest.windivert_service_helper_sha256) {
    throw 'WinDivert helper SHA256 verification failed'
  }
  $stack = Get-Content -LiteralPath (Join-Path $WinDivertPayloadRoot 'windivert-stack-build.json') -Raw | ConvertFrom-Json
  $dependency = Join-Path $WinDivertPayloadRoot 'windivert-dependency.json'
  if ((Get-Sha256 $dependency) -ine [string]$Manifest.windivert_dependency_manifest_sha256 -or
      [string]$stack.schema -cne 'arvectum.proxy.windows-windivert-build.v1' -or
      [string]$stack.version -cne '2.2.2' -or
      [string]$stack.source_commit -cne [string]$Manifest.source_commit -or
      [string]$stack.service.filename -cne 'ArvectumProxyWinDivertRoutingService.exe' -or
      [string]$stack.service.sha256 -ine [string]$Manifest.windivert_service_sha256 -or
      [string]$stack.dependency_manifest_sha256 -ine [string]$Manifest.windivert_dependency_manifest_sha256) {
    throw 'WinDivert stack manifest identity verification failed'
  }
  $service = Join-Path $WinDivertPayloadRoot 'ArvectumProxyWinDivertRoutingService.exe'
  if ((Get-Sha256 $service) -ine [string]$Manifest.windivert_service_sha256) {
    throw 'WinDivert service SHA256 verification failed'
  }
  $commit = [string]$Manifest.source_commit
  if ($commit -cnotmatch '^[0-9a-f]{40}$') { throw 'invalid WinDivert source commit' }
  $powershell = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
  Assert-SignedWinDivertPayload $Manifest
  $flag = $Manifest.PSObject.Properties['windivert_helper_authenticode_signed']
  $signed = $RequireSignedWinDivertHelper -or ($flag -and $flag.Value -eq $true)
  $policy = if ($signed) { 'AllSigned' } else { 'Bypass' }
  $arguments = '-NoProfile -ExecutionPolicy ' + $policy + ' "' + $helper +
    '" -Action Install -SourceDirectory "' + $WinDivertPayloadRoot +
    '" -SourceCommit "' + $commit + '"'
  if ($signed) { $arguments += ' -RequireSignedPayload' }
  Write-InstallLog 'native handover requested before application replacement'
  $child = Start-Process -FilePath $powershell -ArgumentList $arguments -Wait -PassThru
  if ($child.ExitCode -ne 0) {
    throw "WinDivert service install failed with exit code $($child.ExitCode); application replacement not started"
  }
  Write-InstallLog 'native handover accepted'
}

function Get-VerifiedRuntimePid([string]$Exe, [long]$NotBefore) {
  $path = Join-Path $StateRoot 'proxy_core.pid'
  if (-not (Test-Path -LiteralPath $path -PathType Leaf)) { return $null }
  try {
    $record = Get-Content -LiteralPath $path -Raw | ConvertFrom-Json
    $workerId = [int]$record.pid
    $created = [long]$record.created
    if ($workerId -le 0 -or $created -lt $NotBefore -or -not (Test-ExactPath $record.exe_path $Exe)) { return $null }
    $worker = Get-CimInstance Win32_Process -Filter "ProcessId=$workerId" -ErrorAction Stop
    if (-not $worker -or -not (Test-ExactPath $worker.ExecutablePath $Exe)) { return $null }
    # CIM timestamps are truncated to microseconds, FILETIME to 100ns.
    $delta = $created - $worker.CreationDate.ToFileTimeUtc()
    if ($delta -lt 0 -or $delta -gt 9) { return $null }
    return $workerId
  } catch {
    return $null
  }
}

function Start-RuntimeAndVerify([string]$Exe, [string]$Label) {
  if (-not (Test-Path -LiteralPath $Exe -PathType Leaf)) { throw "$Label executable is missing" }
  $working = Split-Path -Parent $Exe
  $notBefore = (Get-Date).ToFileTimeUtc()
  if (@(Get-RecoveryBackups).Count -ne 0) { throw "$Label restart refused with unresolved recovery backups" }
  $process = Start-Process -FilePath $Exe -ArgumentList '--start' -WorkingDirectory $working -PassThru
  $pidEvidence = Join-Path $StateRoot 'proxy_core.pid'
  $internetEvidence = Join-Path $StateRoot 'proxy_internet_backup.json'
  $envEvidence = Join-Path $StateRoot 'proxy_env_backup.json'

  for ($attempt = 0; $attempt -lt 60; $attempt++) {
    Start-Sleep -Milliseconds 500
    $process.Refresh()
    if ($process.HasExited -and $process.ExitCode -ne 0) {
      throw "$Label runtime launch failed with code $($process.ExitCode)"
    }
    if (
      (Test-Path -LiteralPath $pidEvidence -PathType Leaf) -and
      (Test-Path -LiteralPath $internetEvidence -PathType Leaf) -and
      (Test-Path -LiteralPath $envEvidence -PathType Leaf)
    ) {
      $workerId = Get-VerifiedRuntimePid $Exe $notBefore
      if ($workerId) {
        Write-InstallLog "$Label runtime restart verified alive with recovery evidence; PID=$workerId"
        return
      }
    }
  }

  throw "$Label runtime did not establish PID and network recovery evidence within 30 seconds"
}

function Stop-TargetRuntimeBestEffort([string]$Exe) {
  try {
    if (-not (Test-Path -LiteralPath $Exe -PathType Leaf)) { return }
    if (@(Get-RecoveryBackups).Count -gt 0) {
      $stop = Start-Process -FilePath $Exe -ArgumentList '--stop' -Wait -PassThru
      Write-InstallLog "failed-handover target --stop exit code: $($stop.ExitCode)"
      if ($stop.ExitCode -ne 0) { throw 'target network rollback failed' }
    }
    Assert-RecoverySafe $Exe
    Stop-OwnedProcess $Exe
    if (@(Get-OwnedProcesses $Exe).Count -ne 0) { throw 'target process still running' }
    Assert-RecoverySafe $Exe
  } catch {
    Write-InstallLog "failed-handover target stop error: $($_.Exception.Message)"
    throw
  }
}

try {
  Write-InstallLog '=== INSTALL SESSION START'
  Write-InstallLog "PayloadRoot: $PayloadRoot"
  Write-InstallLog "InstallRoot: $InstallRoot"
  Write-InstallLog "LegacyInstallRoot: $LegacyInstallRoot"
  $manifest = Get-Content -LiteralPath (Join-Path $PayloadRoot 'build_manifest.json') -Raw | ConvertFrom-Json
  $payloadExe = Join-Path $PayloadRoot 'Arvectum Proxy Launcher.exe'
  Write-InstallLog "payload EXE: $payloadExe"
  $embeddedHash = Get-Sha256 $payloadExe
  Write-InstallLog "embedded application expected SHA256: $($manifest.application_sha256)"
  if ($embeddedHash -ine $manifest.application_sha256) { throw 'embedded application SHA256 verification failed' }
  $selfHash = Get-Sha256 (Join-Path $PayloadRoot 'upgrade_helper.ps1')
  if ($selfHash -ine $manifest.upgrade_helper_sha256) { throw 'upgrade helper SHA256 verification failed' }

  $previousRoot = Get-PreviousInstallRoot
  $previousExe = $null
  $ownerMarker = $null
  if ($previousRoot) {
    $previousExe = Join-Path $previousRoot 'Arvectum Proxy Launcher.exe'
    $ownerMarker = Join-Path $previousRoot '.arvectum-install-owner'
  }
  $targetExe = Join-Path $InstallRoot 'Arvectum Proxy Launcher.exe'
  $maintenanceKind = Get-MaintenanceKind $previousRoot $previousExe $ownerMarker $manifest
  Write-InstallLog "maintenance mode: $maintenanceKind"
  Write-InstallLog "incoming version: $($manifest.version)"
  Write-InstallLog "previous root: $previousRoot"
  Write-InstallLog "previous EXE: $previousExe"
  Write-InstallLog "final EXE: $targetExe"

  # Preflight is intentionally observational. No --stop, process kill, Run-value
  # deletion, PID cleanup or installation-root mutation may occur before this exit.
  Assert-PreflightRecoverySafe $previousExe
  Assert-SignedWinDivertPayload $manifest
  $nativeProperty = $manifest.PSObject.Properties['windivert_stack_enabled']
  if ($WinDivertPayloadRoot -or ($nativeProperty -and [bool]$nativeProperty.Value)) {
    Assert-NativeInstallAdmission
  }
  if ($PreflightOnly) {
    Write-InstallLog "=== INSTALL SESSION END: PASS (read-only preflight $maintenanceKind)"
    exit 0
  }

  if ($nativeProperty -and [bool]$nativeProperty.Value -ne [bool]$WinDivertPayloadRoot) {
    throw 'WinDivert payload admission mismatch'
  }

  $staged = "$targetExe.installing"
  $old = "$targetExe.old"
  $previousRuntimeActive = @(Get-RecoveryBackups).Count -gt 0
  $targetExistedBefore = Test-Path -LiteralPath $targetExe -PathType Leaf
  $previousExeHash = $null
  if ($previousExe -and (Test-Path -LiteralPath $previousExe -PathType Leaf)) {
    $previousExeHash = Get-Sha256 $previousExe
  }
  $previousStopped = $false
  $intentCreated = $false
  $nativeAttempted = $false
  $ordinaryRecoveryBefore = $false
  $nativeBefore = $null
  $nativeAccepted = $false
  $rollbackVerified = $false
  $replacementStarted = $false
  $previousMoved = $false
  $incomingMoved = $false
  $previousManifest = Join-Path $InstallRoot 'build_manifest.json'
  $manifestBackup = Join-Path $HandoverBackupRoot 'previous-build-manifest.json'
  $manifestExisted = Test-Path -LiteralPath $previousManifest -PathType Leaf
  $manifestPublished = $false
  $repair = Join-Path $InstallRoot 'Arvectum Proxy Launcher Repair.exe'
  $repairStaged = Join-Path $PayloadRoot 'incoming-repair.exe'
  $repairBackup = Join-Path $HandoverBackupRoot 'previous-repair.exe'
  $repairExisted = Test-Path -LiteralPath $repair -PathType Leaf
  $repairChanged = $false
  $repairNeedsCopy = $false
  $backupCreated = $false
  $stageTouched = $false
  $previousTargetHash = $null
  if ($targetExistedBefore) { $previousTargetHash = Get-Sha256 $targetExe }
  $committed = $false
  try {
    if ($WinDivertPayloadRoot) {
      # Keep predecessor metadata outside Inno's disposable extraction root.
      # No force, no recursive deletion of an unknown pre-existing directory.
      New-Item -ItemType Directory -Path $HandoverBackupRoot -ErrorAction Stop | Out-Null
      $backupCreated = $true
      if ($KeepRepairInstaller) {
        if ($RepairInstallerSource -or -not $repairExisted) { throw 'invalid cached repair admission' }
        Write-InstallLog 'running cached repair installer preserved'
      } else {
        if (-not $RepairInstallerSource -or -not (Test-Path -LiteralPath $RepairInstallerSource -PathType Leaf)) {
          throw 'native handover requires the repair installer source'
        }
        $repairNeedsCopy = -not (Test-ExactPath $RepairInstallerSource $repair)
      }
      if ($repairNeedsCopy) {
        $repairHash = Get-Sha256 $RepairInstallerSource
        Copy-Item -LiteralPath $RepairInstallerSource -Destination $repairStaged
        if ((Get-Sha256 $repairStaged) -ine $repairHash) { throw 'staged repair installer mismatch' }
        if ($repairExisted) {
          Copy-Item -LiteralPath $repair -Destination $repairBackup
          if ((Get-Sha256 $repairBackup) -ine (Get-Sha256 $repair)) { throw 'repair backup mismatch' }
        }
      }
    }
    if ($WinDivertPayloadRoot -and $manifestExisted) {
      if (Test-Path -LiteralPath $manifestBackup) { throw 'manifest backup already exists' }
      Copy-Item -LiteralPath $previousManifest -Destination $manifestBackup
      if ((Get-Sha256 $manifestBackup) -ine (Get-Sha256 $previousManifest)) { throw 'previous manifest backup mismatch' }
    }

    # Stage and hash-verify the incoming binary before touching the live runtime.
    New-Item -ItemType Directory -Force -Path $InstallRoot | Out-Null
    $staged = "$targetExe.installing"
    $old = "$targetExe.old"
    $stageTouched = $true
    Remove-Item -LiteralPath $staged -Force -ErrorAction SilentlyContinue
    Copy-Item -LiteralPath $payloadExe -Destination $staged -Force
    if ((Get-Sha256 $staged) -ine $manifest.application_sha256) { throw 'staged application SHA256 verification failed' }
    Write-InstallLog 'incoming application staged and verified before runtime handover'

    if ($WinDivertPayloadRoot) {
      # Advisory per-user fence only: it does not grant privileged recovery.
      # Create before native or runtime changes, never overwrite another intent.
      $intent = [ordered]@{
        schema = 'arvectum.proxy.installer-handover.v1'
        source_commit = [string]$manifest.source_commit
        incoming_sha256 = [string]$manifest.application_sha256
        previous_sha256 = $previousExeHash
        previous_target_sha256 = $previousTargetHash
        previous_manifest_sha256 = $(if ($manifestExisted) { Get-Sha256 $manifestBackup } else { $null })
        previous_repair_sha256 = $(if ($repairExisted -and $repairNeedsCopy) { Get-Sha256 $repairBackup } else { $null })
        previous_runtime_active = $previousRuntimeActive
      } | ConvertTo-Json -Compress
      New-Item -ItemType File -Path $HandoverIntentPath -Value $intent -ErrorAction Stop | Out-Null
      $intentCreated = $true
      if ((Get-Content -LiteralPath $HandoverIntentPath -Raw) -cne $intent) {
        throw 'installer handover intent readback mismatch'
      }
    }
    # Capture the original routing intent before stopping or changing anything.
    if ($WinDivertPayloadRoot) { $ordinaryRecoveryBefore = Test-OrdinaryProxyRecovery }
    Invoke-PreviousRollback $previousExe
    $previousStopped = $true
    Remove-StaleRecoveryRun $previousExe
    Assert-RecoverySafe $previousExe
    Clear-StaleMaintenanceState $targetExe
    if ($WinDivertPayloadRoot) {
      $nativeBefore = Get-NativeHandoverIdentity
      $nativeAttempted = $true
    }
    Invoke-WinDivertHandover $manifest
    $nativeAccepted = [bool]$WinDivertPayloadRoot

    $replacementStarted = $true
    if (Test-Path -LiteralPath $old -PathType Leaf) { Remove-Item -LiteralPath $old -Force }
    if ($targetExistedBefore -and (Test-Path -LiteralPath $targetExe -PathType Leaf)) {
      Move-Item -LiteralPath $targetExe -Destination $old -Force
      $previousMoved = $true
    }
    Move-Item -LiteralPath $staged -Destination $targetExe -Force
    $incomingMoved = $true
    if ((Get-Sha256 $targetExe) -ine $manifest.application_sha256) { throw 'final application SHA256 verification failed' }

    if ($WinDivertPayloadRoot) {
      $manifestPublished = $true
      Copy-Item -LiteralPath (Join-Path $PayloadRoot 'build_manifest.json') -Destination $previousManifest -Force
      if ((Get-Sha256 $previousManifest) -ine (Get-Sha256 (Join-Path $PayloadRoot 'build_manifest.json'))) {
        throw 'installed manifest verification failed'
      }
    }
    if ($repairNeedsCopy) {
      $repairChanged = $true
      Copy-Item -LiteralPath $repairStaged -Destination $repair -Force
      if ((Get-Sha256 $repair) -ine $repairHash) { throw 'final repair installer mismatch' }
    }
    if ($previousRuntimeActive) {
      Start-RuntimeAndVerify $targetExe 'new-version'
    }

    # Keep both recovery records until the application handover has committed.
    $committed = $true
    if (Test-Path -LiteralPath $old -PathType Leaf) { Remove-Item -LiteralPath $old -Force }
    if ($backupCreated) { Clear-HandoverBackup }
    if ($intentCreated) { Remove-Item -LiteralPath $HandoverIntentPath -Force -ErrorAction Stop }
    Write-InstallLog 'transactional runtime handover committed'
  } catch {
    $handoverError = $_
    Write-InstallLog "transactional handover failure: $($handoverError.Exception.Message)"
    if ($WinDivertPayloadRoot -and -not $backupCreated) { throw $handoverError }
    if ($committed) {
      # Cleanup failure after commit is not permission to remove the new EXE.
      Write-InstallLog 'CRITICAL: post-commit cleanup incomplete; installed candidate retained'
      throw $handoverError
    }
    if ($incomingMoved) {
      try { Stop-TargetRuntimeBestEffort $targetExe }
      catch {
        Write-InstallLog 'CRITICAL: target recovery not verified; candidate EXE and recovery evidence retained'
        throw $handoverError
      }
    }

    try {
      if ($previousMoved) {
        if (-not (Test-Path -LiteralPath $old -PathType Leaf) -or
            (Get-Sha256 $old) -ine $previousTargetHash) {
          throw 'previous target backup missing or changed; candidate retained'
        }
      }
      if ($incomingMoved -and (Test-Path -LiteralPath $targetExe -PathType Leaf)) {
        Remove-Item -LiteralPath $targetExe -Force -ErrorAction Stop
      }
      if ($previousMoved -and (Test-Path -LiteralPath $old -PathType Leaf)) {
        Move-Item -LiteralPath $old -Destination $targetExe -Force
      }
      if ($previousMoved -and (Get-Sha256 $targetExe) -ine $previousTargetHash) {
        throw 'previous target rollback hash mismatch'
      }
      if ($stageTouched -and (Test-Path -LiteralPath $staged -PathType Leaf)) {
        Remove-Item -LiteralPath $staged -Force -ErrorAction SilentlyContinue
      }
      if ($manifestPublished) {
        if ($manifestExisted) {
          Copy-Item -LiteralPath $manifestBackup -Destination $previousManifest -Force
          if ((Get-Sha256 $previousManifest) -ine (Get-Sha256 $manifestBackup)) { throw 'manifest rollback mismatch' }
        } else {
          Remove-Item -LiteralPath $previousManifest -Force -ErrorAction SilentlyContinue
        }
      }
      if ($repairChanged) {
        if ($repairExisted) {
          Copy-Item -LiteralPath $repairBackup -Destination $repair -Force
          if ((Get-Sha256 $repair) -ine (Get-Sha256 $repairBackup)) { throw 'repair rollback mismatch' }
        } else {
          Remove-Item -LiteralPath $repair -Force -ErrorAction Stop
        }
      }
      if (-not $replacementStarted) {
        Write-InstallLog 'application replacement not started; previous executable preserved'
      }
      $rollbackVerified = $true
      Write-InstallLog 'transactional replacement rolled back'
    } catch {
      Write-InstallLog "application rollback error: $($_.Exception.Message)"
    }

    $nativeUnchanged = -not $nativeAttempted
    $ordinaryRecovery = $false
    if ($nativeAttempted) {
      try {
        $nativeAfter = Get-NativeHandoverIdentity
        $nativeUnchanged = ($nativeBefore -ceq $nativeAfter)
        # If the native stack is demonstrably absent, ordinary proxy can be
        # restored without starting any native binary. Unknown or mixed state
        # is NOT absence. Keep the maintenance fence and report install failure.
        $ordinaryRecovery = (-not $nativeUnchanged -and $nativeAfter -ceq 'absent' -and
          $ordinaryRecoveryBefore -and (Test-OrdinaryProxyRecovery))
      } catch {
        Write-InstallLog "native rollback identity unavailable: $($_.Exception.Message)"
      }
      if ($ordinaryRecovery) {
        Write-InstallLog 'native stack absent; ordinary proxy recovery admitted without application exclusions'
      } elseif (-not $nativeUnchanged) {
        Write-InstallLog 'CRITICAL: native rollback not verified; automatic predecessor restart blocked'
      } else {
        Write-InstallLog 'native predecessor identity unchanged after failed handover'
      }
    }
    $previousRestartVerified = -not $previousRuntimeActive
    if ($previousStopped -and $rollbackVerified -and ($nativeUnchanged -or $ordinaryRecovery) -and $previousRuntimeActive -and $previousExe -and (Test-Path -LiteralPath $previousExe -PathType Leaf)) {
      try {
        if (-not $previousExeHash -or (Get-Sha256 $previousExe) -ine $previousExeHash) {
          throw 'previous executable rollback hash mismatch'
        }
        Assert-RecoverySafe $previousExe
        if ($ordinaryRecovery -and ((Get-NativeHandoverIdentity) -cne 'absent' -or -not (Test-OrdinaryProxyRecovery))) {
          throw 'ordinary proxy recovery admission changed before restart'
        }
        Start-RuntimeAndVerify $previousExe 'previous-version recovery'
        $previousRestartVerified = $true
        Write-InstallLog 'previous runtime restored after failed handover'
      } catch {
        Write-InstallLog "CRITICAL: previous runtime restart failed after handover failure: $($_.Exception.Message)"
      }
    }
    if ($rollbackVerified -and $nativeUnchanged -and ($previousRestartVerified -or -not $intentCreated)) {
      try {
        if ($backupCreated) { Clear-HandoverBackup }
        if ($intentCreated) { Remove-Item -LiteralPath $HandoverIntentPath -Force -ErrorAction Stop }
      } catch { Write-InstallLog 'WARNING: verified rollback receipt retained; explicit review required' }
    }
    if ($nativeAccepted -and -not $nativeUnchanged) {
      Write-InstallLog 'WARNING: native update succeeded before application failure; native rollback not verified'
    }
    throw $handoverError
  }

  Remove-Item -LiteralPath $staged -Force -ErrorAction SilentlyContinue
  $releaseFolder = 'arvectum-proxy-launcher-windows'
  Write-InstallLog "=== INSTALL SESSION END: PASS ($maintenanceKind)"
} catch {
  Write-InstallLog "ERROR TYPE: $($_.Exception.GetType().Name)"
  Write-InstallLog "ERROR MESSAGE: $($_.Exception.Message)"
  exit 1
}