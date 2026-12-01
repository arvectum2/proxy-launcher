[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [ValidateSet("Install", "Status", "Uninstall")]
    [string]$Action,
    [string]$SourceDirectory,
    [string]$SourceCommit = "",
    [switch]$RequireSignedPayload
)

$ErrorActionPreference = "Stop"
$ServiceName = "ArvectumProxyWinDivertRouting"
$ServiceDisplayName = "Arvectum Proxy Launcher WinDivert Routing"
$ServiceFile = "ArvectumProxyWinDivertRoutingService.exe"
$WinDivertDriverServiceName = "WinDivert"
$Version = "2.2.2"
$ExpectedDriverHash = "8DA085332782708D8767BCACE5327A6EC7283C17CFB85E40B03CD2323A90DDC2"
$ExpectedDllHash = "C1E060EE19444A259B2162F8AF0F3FE8C4428A1C6F694DCE20DE194AC8D7D9A2"
$ExpectedLicenseHash = "14A0CB5214D536E4FDAE6AA3F5696F981EEDA106CD026E9794BBA489EE79D628"
$ExpectedSigner = "043589F75FCE2795E7F2CC3E526D46784D5DDAB3"

$CommonApplicationData = [Environment]::GetFolderPath(
    [Environment+SpecialFolder]::CommonApplicationData
)
if ([string]::IsNullOrWhiteSpace($CommonApplicationData)) {
    throw "Windows CommonApplicationData path is unavailable."
}
$LegacyProductRoot = Join-Path $CommonApplicationData "Arvectum\ProxyLauncher"
$ProgramFiles = [Environment]::GetFolderPath([Environment+SpecialFolder]::ProgramFiles)
if (-not $ProgramFiles) { throw "Windows Program Files path unavailable." }
$ProtectedProductRoot = Join-Path $ProgramFiles "Arvectum-WinDivert"
$ProductRoot = $LegacyProductRoot
$ProtectedLayout = $false
$InstallRoot = Join-Path $ProductRoot "WinDivert"
$InstalledDriverPath = Join-Path $InstallRoot "WinDivert64.sys"
$MarkerPath = Join-Path $ProductRoot "windivert-stack.json"
$DiagnosticRoot = if ($env:RUNNER_TEMP) { $env:RUNNER_TEMP } else { $env:TEMP }
$DiagnosticLogPath = Join-Path $DiagnosticRoot "apl-windivert-service-helper.log"

function Test-Elevated {
    $identity = [Security.Principal.WindowsIdentity]::GetCurrent()
    $principal = New-Object Security.Principal.WindowsPrincipal($identity)
    $admin = [Security.Principal.WindowsBuiltInRole]::Administrator
    return $principal.IsInRole($admin)
}

function Write-Diagnostic {
    param([Parameter(Mandatory = $true)][string]$Message)
    try {
        $line = "{0:o} action={1} elevated={2} {3}" -f
            [DateTime]::UtcNow, $Action, (Test-Elevated), ($Message -replace '[\r\n]+', ' ')
        Add-Content -LiteralPath $DiagnosticLogPath -Value $line -Encoding UTF8
    }
    catch {}
}

function Get-GovernedNativeSigner([string]$Path) {
    Assert-PlainPath $Path
    $signature = Get-AuthenticodeSignature -LiteralPath $Path
    if ($signature.Status.ToString() -cne 'Valid' -or -not $signature.SignerCertificate) {
        throw "Governed native signature is missing or invalid."
    }
    $thumbprint = $signature.SignerCertificate.Thumbprint.ToUpperInvariant()
    if ($thumbprint -cnotmatch '^[A-F0-9]{40}$') { throw "Invalid native signer identity." }
    return $thumbprint
}

function Assert-GovernedNativeSigner([string]$Path) {
    if (-not $RequireSignedPayload) { return }
    $signer = Get-GovernedNativeSigner $PSCommandPath
    if ((Get-GovernedNativeSigner $Path) -cne $signer) {
        throw "Governed native signer mismatch."
    }
}

function Invoke-SelfElevated {
    $powershell = Join-Path $env:SystemRoot "System32\WindowsPowerShell\v1.0\powershell.exe"
    $escapedScript = $PSCommandPath.Replace('"', '""')
    $policy = if ($RequireSignedPayload) { 'AllSigned' } else { 'Bypass' }
    $arguments = '-NoProfile -ExecutionPolicy {0} -File "{1}" -Action {2}' -f
        $policy, $escapedScript, $Action
    if ($RequireSignedPayload) {
        Get-GovernedNativeSigner $PSCommandPath | Out-Null
        $arguments += ' -RequireSignedPayload'
    }
    if ($SourceDirectory) {
        $escapedSource = $SourceDirectory.Replace('"', '""')
        $arguments += ' -SourceDirectory "{0}"' -f $escapedSource
    }
    if ($SourceCommit) {
        $arguments += ' -SourceCommit "{0}"' -f $SourceCommit
    }
    Write-Diagnostic "requesting Administrator consent"
    $process = Start-Process -FilePath $powershell -Verb RunAs -ArgumentList $arguments -Wait -PassThru
    Write-Diagnostic ("elevated child exit={0}" -f $process.ExitCode)
    return [int]$process.ExitCode
}

function Assert-Elevated {
    if (-not (Test-Elevated)) {
        throw "WinDivert service lifecycle requires Administrator elevation."
    }
}

function Get-Sha256 {
    param([Parameter(Mandatory = $true)][string]$Path)
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) {
        throw "Required WinDivert service file is absent: $Path"
    }

    $stream = [IO.File]::Open(
        $Path,
        [IO.FileMode]::Open,
        [IO.FileAccess]::Read,
        [IO.FileShare]::Read
    )
    try {
        $sha = [Security.Cryptography.SHA256]::Create()
        try {
            $bytes = $sha.ComputeHash($stream)
            return ([BitConverter]::ToString($bytes)).Replace("-", "").ToUpperInvariant()
        }
        finally {
            $sha.Dispose()
        }
    }
    finally {
        $stream.Dispose()
    }
}

function Assert-Sha256 {
    param(
        [Parameter(Mandatory = $true)][string]$Path,
        [Parameter(Mandatory = $true)][string]$Expected
    )
    $actual = Get-Sha256 -Path $Path
    if ($actual -ne $Expected.ToUpperInvariant()) {
        throw "SHA256 mismatch for $Path. Expected $Expected, got $actual."
    }
    return $actual
}

function Get-EmbeddedSignerThumbprint {
    param([Parameter(Mandatory = $true)][string]$Path)
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) {
        throw "Signed WinDivert driver file is absent: $Path"
    }

    try {
        $certificate = [Security.Cryptography.X509Certificates.X509Certificate]::CreateFromSignedFile($Path)
        if ($null -eq $certificate) {
            throw "No embedded Authenticode signer certificate was found."
        }
        $certificate2 = [Security.Cryptography.X509Certificates.X509Certificate2]::new($certificate)
        try {
            $thumbprint = [string]$certificate2.Thumbprint
            if ([string]::IsNullOrWhiteSpace($thumbprint)) {
                throw "Embedded Authenticode signer thumbprint is empty."
            }
            return $thumbprint.Replace(" ", "").ToUpperInvariant()
        }
        finally {
            $certificate2.Dispose()
            $certificate.Dispose()
        }
    }
    catch {
        throw "Could not read WinDivert64.sys embedded Authenticode signer certificate: $($_.Exception.Message)"
    }
}

function Get-OwnedService {
    return Get-Service -Name $ServiceName -ErrorAction SilentlyContinue
}

function Remove-OwnedService {
    $service = Get-OwnedService
    if ($null -eq $service) {
        return
    }
    Assert-OwnedServiceIdentity
    if ($service.Status -ne [ServiceProcess.ServiceControllerStatus]::Stopped) {
        Stop-Service -Name $ServiceName -Force -ErrorAction SilentlyContinue
        try {
            (Get-Service -Name $ServiceName).WaitForStatus(
                [ServiceProcess.ServiceControllerStatus]::Stopped,
                [TimeSpan]::FromSeconds(15)
            )
        }
        catch {
            throw "Arvectum WinDivert routing service did not stop."
        }
    }

    & sc.exe delete $ServiceName | Out-Null
    if ($LASTEXITCODE -ne 0) {
        throw "Could not delete Arvectum WinDivert routing service."
    }
    $registryPath = "HKLM:\SYSTEM\CurrentControlSet\Services\$ServiceName"
    $deadline = [DateTime]::UtcNow.AddSeconds(15)
    while ((Test-Path -LiteralPath $registryPath) -and
           [DateTime]::UtcNow -lt $deadline) {
        Start-Sleep -Milliseconds 200
    }
    if (Test-Path -LiteralPath $registryPath) {
        throw "Arvectum WinDivert routing service deletion is pending."
    }
}

function Normalize-DriverImagePath {
    param([Parameter(Mandatory = $true)][string]$Path)
    $value = [Environment]::ExpandEnvironmentVariables($Path.Trim().Trim('"'))
    if ($value.StartsWith('\??\', [StringComparison]::Ordinal)) {
        $value = $value.Substring(4)
    }
    try {
        return [IO.Path]::GetFullPath($value).TrimEnd('\').ToLowerInvariant()
    }
    catch {
        return $value.TrimEnd('\').ToLowerInvariant()
    }
}

function Get-WinDivertDriverRegistryPath {
    return "HKLM:\SYSTEM\CurrentControlSet\Services\$WinDivertDriverServiceName"
}

function Get-WinDivertDriverImagePath {
    $registryPath = Get-WinDivertDriverRegistryPath
    if (-not (Test-Path -LiteralPath $registryPath)) {
        return $null
    }
    $path = [string](Get-ItemPropertyValue -LiteralPath $registryPath -Name ImagePath -ErrorAction Stop)
    if ([string]::IsNullOrWhiteSpace($path)) {
        throw "WinDivert driver registration has no image path; ownership is unknown."
    }
    return $path
}

function Assert-NoForeignWinDivertDriverService {
    $imagePath = Get-WinDivertDriverImagePath
    if ([string]::IsNullOrWhiteSpace($imagePath)) {
        return
    }
    $actual = Normalize-DriverImagePath -Path $imagePath
    $expected = Normalize-DriverImagePath -Path $InstalledDriverPath
    if ($actual -ne $expected) {
        throw (
            "A foreign WinDivert driver service is already registered at '{0}'. " +
            "Arvectum will not stop, delete, or reuse it." -f $imagePath
        )
    }
    Assert-DriverControlBoundary
}

function Assert-DriverControlBoundary {
    $key = Get-ItemProperty -LiteralPath (Get-WinDivertDriverRegistryPath) -ErrorAction Stop
    if ($key.Type -ne 1 -or $key.Start -notin @(3,4)) {
        throw "Unexpected WinDivert driver service configuration."
    }
    Assert-ServiceControlBoundary $WinDivertDriverServiceName
}

function Remove-OwnedWinDivertDriverService {
    $imagePath = Get-WinDivertDriverImagePath
    if ([string]::IsNullOrWhiteSpace($imagePath)) {
        return
    }

    $actual = Normalize-DriverImagePath -Path $imagePath
    $expected = Normalize-DriverImagePath -Path $InstalledDriverPath
    if ($actual -ne $expected) {
        return
    }

    Assert-DriverControlBoundary
    $registryPath = Get-WinDivertDriverRegistryPath
    $service = try {
        Get-Service -Name $WinDivertDriverServiceName -ErrorAction Stop
    }
    catch {
        $null
    }

    if ($null -ne $service -and
        $service.Status -ne [ServiceProcess.ServiceControllerStatus]::Stopped) {
        try {
            Stop-Service -Name $WinDivertDriverServiceName -Force -ErrorAction Stop
        }
        catch {
            if (Test-Path -LiteralPath $registryPath) {
                throw
            }
        }
    }

    $stopDeadline = [DateTime]::UtcNow.AddSeconds(15)
    do {
        $service = try {
            Get-Service -Name $WinDivertDriverServiceName -ErrorAction Stop
        }
        catch {
            $null
        }
        if ($null -eq $service -or
            $service.Status -eq [ServiceProcess.ServiceControllerStatus]::Stopped) {
            break
        }
        Start-Sleep -Milliseconds 200
    } while ([DateTime]::UtcNow -lt $stopDeadline)

    if ($null -ne $service -and
        $service.Status -ne [ServiceProcess.ServiceControllerStatus]::Stopped) {
        throw "Owned WinDivert driver service did not stop."
    }

    if (Test-Path -LiteralPath $registryPath) {
        & sc.exe delete $WinDivertDriverServiceName | Out-Null
        if ($LASTEXITCODE -ne 0 -and (Test-Path -LiteralPath $registryPath)) {
            throw "Could not delete owned WinDivert driver service."
        }
    }

    $deadline = [DateTime]::UtcNow.AddSeconds(15)
    while ((Test-Path -LiteralPath $registryPath) -and
           [DateTime]::UtcNow -lt $deadline) {
        Start-Sleep -Milliseconds 200
    }
    if (Test-Path -LiteralPath $registryPath) {
        throw "Owned WinDivert driver service deletion is pending."
    }
}

function Read-DependencyManifest {
    param([Parameter(Mandatory = $true)][string]$Directory)
    $manifestPath = Join-Path $Directory "windivert-dependency.json"
    if (-not (Test-Path -LiteralPath $manifestPath -PathType Leaf)) {
        throw "WinDivert dependency manifest is absent."
    }
    $manifest = Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json
    if ([string]$manifest.schema -cne "arvectum.proxy.windivert-dependency.v1" -or
        [string]$manifest.version -cne $Version) {
        throw "WinDivert dependency manifest identity is invalid."
    }
    return $manifest
}

function Verify-Source {
    param([Parameter(Mandatory = $true)][string]$Directory)
    $resolved = (Resolve-Path -LiteralPath $Directory).Path
    $manifest = Read-DependencyManifest -Directory $resolved

    $servicePath = Join-Path $resolved $ServiceFile
    $dllPath = Join-Path $resolved "WinDivert.dll"
    $driverPath = Join-Path $resolved "WinDivert64.sys"
    $licensePath = Join-Path $resolved "WinDivert-LICENSE"

    if (-not (Test-Path -LiteralPath $servicePath -PathType Leaf)) {
        throw "Arvectum WinDivert routing service executable is absent."
    }
    $serviceHash = Get-Sha256 -Path $servicePath
    $dllHash = Assert-Sha256 -Path $dllPath -Expected $ExpectedDllHash
    $driverHash = Assert-Sha256 -Path $driverPath -Expected $ExpectedDriverHash
    $licenseHash = Assert-Sha256 -Path $licensePath -Expected $ExpectedLicenseHash

    if ([string]$manifest.files."WinDivert.dll" -cne $dllHash -or
        [string]$manifest.files."WinDivert64.sys" -cne $driverHash -or
        [string]$manifest.files."WinDivert-LICENSE" -cne $licenseHash) {
        throw "WinDivert dependency manifest hashes do not match staged files."
    }

    $signer = Get-EmbeddedSignerThumbprint -Path $driverPath
    if ($signer -ne $ExpectedSigner -or
        [string]$manifest.driver_signer_thumbprint -cne $ExpectedSigner) {
        throw "WinDivert64.sys signer identity is not pinned."
    }

    return [ordered]@{
        source = $resolved
        service_sha256 = $serviceHash
        dll_sha256 = $dllHash
        driver_sha256 = $driverHash
        license_sha256 = $licenseHash
        driver_signer_thumbprint = $signer
    }
}

function Write-Marker {
    param([Parameter(Mandatory = $true)]$Verified)

    New-Item -ItemType Directory -Path $ProductRoot -Force | Out-Null
    $payload = [ordered]@{
        schema = "arvectum.proxy.windows-windivert-stack.v1"
        version = $Version
        source_commit = [string]$SourceCommit
        install_root = $InstallRoot
        service = [ordered]@{
            name = $ServiceName
            filename = $ServiceFile
            sha256 = [string]$Verified.service_sha256
        }
        dependency = [ordered]@{
            dll_sha256 = [string]$Verified.dll_sha256
            driver_sha256 = [string]$Verified.driver_sha256
            license_sha256 = [string]$Verified.license_sha256
            driver_signer_thumbprint = [string]$Verified.driver_signer_thumbprint
        }
    }
    $json = $payload | ConvertTo-Json -Depth 6
    $temporary = "$MarkerPath.tmp-$PID"
    $utf8 = New-Object System.Text.UTF8Encoding($false)
    Assert-PlainPath $MarkerPath
    if (Test-Path -LiteralPath $temporary) { throw "Marker staging path already exists." }
    try {
        [IO.File]::WriteAllText($temporary, $json, $utf8)
        Set-OwnedImageFileAcl $temporary
        Move-Item -LiteralPath $temporary -Destination $MarkerPath -Force
    } finally {
        if (Test-Path -LiteralPath $temporary) { Remove-Item -LiteralPath $temporary -Force }
    }
}

function Assert-ServiceDacl([string]$Sddl) {
    $descriptor = New-Object Security.AccessControl.RawSecurityDescriptor($Sddl)
    if ($null -eq $descriptor.DiscretionaryAcl -or
        -not ($descriptor.ControlFlags -band [Security.AccessControl.ControlFlags]::DiscretionaryAclPresent)) {
        throw "Service DACL absent."
    }
    $trusted = @("S-1-5-18","S-1-5-32-544",
        "S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464")
    if ($descriptor.Owner -and $descriptor.Owner.Value -notin $trusted) {
        throw "Unexpected service descriptor owner."
    }
    foreach ($ace in $descriptor.DiscretionaryAcl) {
        if ($ace.AceType -notin @("AccessAllowed","AccessDenied")) {
            throw "Unsupported service DACL ACE."
        }
        if ($ace.AceType -eq "AccessAllowed" -and $ace.SecurityIdentifier.Value -notin $trusted -and
            ([long]$ace.AccessMask -band 0x500D0072)) {
            throw "Untrusted service management grant."
        }
    }
}

function Assert-ServiceControlBoundary([string]$Name) {
    if ($Name -notin @($ServiceName,$WinDivertDriverServiceName)) { throw "Unknown service identity." }
    $sc = Join-Path $env:SystemRoot "System32\sc.exe"
    $lines = @(& $sc sdshow $Name)
    if ($LASTEXITCODE -ne 0) { throw "Service security descriptor read failed." }
    $sddl = @($lines | ForEach-Object { $_.Trim() } | Where-Object { $_ -match '^(O:|G:|D:)' })
    if ($sddl.Count -ne 1) { throw "Ambiguous service security descriptor." }
    Assert-ServiceDacl $sddl[0]
    $key = [Microsoft.Win32.Registry]::LocalMachine.OpenSubKey("SYSTEM\CurrentControlSet\Services\$Name")
    if ($null -eq $key) { throw "Service registry key absent." }
    try {
        $acl = $key.GetAccessControl()
        $trusted = @("S-1-5-18","S-1-5-32-544",
            "S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464")
        if ($acl.GetOwner([Security.Principal.SecurityIdentifier]).Value -notin $trusted) {
            throw "Untrusted service registry owner."
        }
        foreach ($rule in $acl.GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier])) {
            if ($rule.AccessControlType -eq "Allow" -and $rule.IdentityReference.Value -notin $trusted -and
                -not ($rule.PropagationFlags -band [Security.AccessControl.PropagationFlags]::InheritOnly) -and
                ([long]$rule.RegistryRights -band 0x500D0026)) {
                throw "Untrusted service registry mutation grant."
            }
        }
    } finally { $key.Dispose() }
}

function Assert-OwnedServiceIdentity {
    $service = Get-CimInstance Win32_Service -Filter "Name='$ServiceName'" -ErrorAction Stop
    if ($null -eq $service) { return }
    $expected = '"' + (Join-Path $InstallRoot $ServiceFile) + '"'
    if ($service.PathName -ine $expected -or $service.StartName -ine "LocalSystem" -or
        $service.StartMode -ne "Auto" -or $service.ServiceType -ne "Own Process") {
        throw "Foreign or modified WinDivert routing service identity; refusing maintenance."
    }
    $dependencies = @(Get-ItemPropertyValue -LiteralPath "HKLM:\SYSTEM\CurrentControlSet\Services\$ServiceName" -Name DependOnService -ErrorAction Stop)
    if ($dependencies.Count -ne 1 -or $dependencies[0] -ine "BFE") {
        throw "Unexpected routing service dependencies."
    }
    Assert-ServiceControlBoundary $ServiceName
}

function Assert-PlainPath([string]$Path) {
    $cursor = $Path
    while ($cursor) {
        if (Test-Path -LiteralPath $cursor) {
            $item = Get-Item -LiteralPath $cursor -Force
            if (($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) {
                throw "Reparse point in WinDivert maintenance path: $cursor"
            }
        }
        $parent = Split-Path -Parent $cursor
        if ($parent -eq $cursor) { break }
        $cursor = $parent
    }
}

function Select-NativeLayout {
    # Never migrate or adopt arbitrary paths from the mutable marker.
    Assert-PlainPath $LegacyProductRoot
    Assert-PlainPath $ProtectedProductRoot
    $legacy = (Test-Path -LiteralPath (Join-Path $LegacyProductRoot "WinDivert")) -or
        (Test-Path -LiteralPath (Join-Path $LegacyProductRoot "windivert-stack.json"))
    $protected = Test-Path -LiteralPath $ProtectedProductRoot
    if ($legacy -and $protected) { throw "Ambiguous native layouts; explicit recovery required." }
    $script:ProtectedLayout = -not $legacy
    $script:ProductRoot = if ($legacy) { $LegacyProductRoot } else { $ProtectedProductRoot }
    $script:InstallRoot = Join-Path $ProductRoot "WinDivert"
    $script:MarkerPath = Join-Path $ProductRoot "windivert-stack.json"
    $script:InstalledDriverPath = Join-Path $InstallRoot "WinDivert64.sys"
    Assert-PlainPath $ProductRoot
}

function New-ImageAcl([bool]$Directory) {
    $acl = if ($Directory) { New-Object Security.AccessControl.DirectorySecurity } else {
        New-Object Security.AccessControl.FileSecurity
    }
    $acl.SetAccessRuleProtection($true, $false)
    $acl.SetOwner((New-Object Security.Principal.SecurityIdentifier("S-1-5-32-544")))
    $inherit = if ($Directory) { "ContainerInherit,ObjectInherit" } else { "None" }
    foreach ($sidText in @("S-1-5-18","S-1-5-32-544","S-1-5-32-545")) {
        $sid = New-Object Security.Principal.SecurityIdentifier($sidText)
        $rights = if ($sidText -eq "S-1-5-32-545") { "ReadAndExecute" } else { "FullControl" }
        $rule = New-Object Security.AccessControl.FileSystemAccessRule(
            $sid,$rights,$inherit,"None","Allow")
        $acl.AddAccessRule($rule)
    }
    return $acl
}

function Assert-ImageAcl([string]$Path,[bool]$Directory) {
    Assert-PlainPath $Path
    $actual = if ($Directory) { [IO.Directory]::GetAccessControl($Path) } else { [IO.File]::GetAccessControl($Path) }
    Assert-ImageAclDescriptor $actual $Directory
}

function Assert-ImageAclDescriptor($actual,[bool]$Directory) {
    if (-not $actual.AreAccessRulesProtected -or
        $actual.GetOwner([Security.Principal.SecurityIdentifier]).Value -ne "S-1-5-32-544") {
        throw "Protected native image owner or inheritance mismatch."
    }
    $rules = @($actual.GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier]))
    $expected = @((New-ImageAcl $Directory).GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier]))
    if ($rules.Count -ne $expected.Count) { throw "Protected native image ACE count mismatch." }
    foreach ($rule in $expected) {
        $matches = @($rules | Where-Object {
            $_.IdentityReference.Value -eq $rule.IdentityReference.Value -and
            $_.FileSystemRights -eq $rule.FileSystemRights -and
            $_.AccessControlType -eq $rule.AccessControlType -and
            $_.InheritanceFlags -eq $rule.InheritanceFlags -and
            $_.PropagationFlags -eq $rule.PropagationFlags -and -not $_.IsInherited
        })
        if ($matches.Count -ne 1) { throw "Protected native image ACE mismatch." }
    }
}

function Assert-ImageAncestors {
    # Conservative ancestor review, not effective AccessCheck.
    $cursor = $ProgramFiles
    $trusted = @("S-1-5-18","S-1-5-32-544",
        "S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464")
    while ($cursor) {
        Assert-PlainPath $cursor
        $acl = [IO.Directory]::GetAccessControl($cursor)
        if ($acl.GetOwner([Security.Principal.SecurityIdentifier]).Value -notin $trusted) {
            throw "Untrusted protected native ancestor owner."
        }
        foreach ($rule in $acl.GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier])) {
            if ($rule.AccessControlType -eq "Allow" -and $rule.IdentityReference.Value -notin $trusted -and
                -not ($rule.PropagationFlags -band [Security.AccessControl.PropagationFlags]::InheritOnly) -and
                ([long]$rule.FileSystemRights -band 0x500D0040)) {
                throw "Untrusted protected native ancestor mutation grant."
            }
        }
        $next = Split-Path -Parent $cursor
        if ($next -eq $cursor) { break }
        $cursor = $next
    }
}

function Initialize-ImageRoot {
    if (-not $ProtectedLayout) { return }
    Assert-ImageAncestors
    if (-not (Test-Path -LiteralPath $ProductRoot)) {
        [IO.Directory]::CreateDirectory($ProductRoot,(New-ImageAcl $true)) | Out-Null
    }
    Assert-ImageAcl $ProductRoot $true
}

function Set-OwnedImageFileAcl([string]$Path) {
    if (-not $ProtectedLayout) { return }
    Assert-PlainPath $Path
    [IO.File]::SetAccessControl($Path,(New-ImageAcl $false))
    Assert-ImageAcl $Path $false
}

function Get-InstalledSnapshot {
    Assert-PlainPath $InstallRoot
    Assert-PlainPath $MarkerPath
    if ($ProtectedLayout -and (Test-Path -LiteralPath $ProductRoot)) {
        Assert-ImageAncestors
        Assert-ImageAcl $ProductRoot $true
        $unexpected = @(Get-ChildItem -LiteralPath $ProductRoot -Force | Where-Object {
            $_.Name -notin @("WinDivert","windivert-stack.json")
        })
        if ($unexpected.Count) { throw "Unexpected protected native product files." }
    }
    Assert-OwnedServiceIdentity
    $service = Get-OwnedService
    $hasRoot = Test-Path -LiteralPath $InstallRoot
    $hasMarker = Test-Path -LiteralPath $MarkerPath
    if ($null -eq $service -and -not $hasRoot -and -not $hasMarker) {
        if (Get-WinDivertDriverImagePath) { throw "Unowned WinDivert driver without stack." }
        return $null
    }
    if ($null -eq $service -or -not $hasRoot -or -not $hasMarker) {
        throw "Incomplete prior WinDivert ownership; manual verified recovery required."
    }
    if ($service.Status -notin @("Running", "Stopped")) {
        throw "WinDivert service is in a transitional state."
    }
    $expectedFiles = @($ServiceFile, "WinDivert.dll", "WinDivert64.sys", "WinDivert-LICENSE", "windivert-dependency.json")
    $items = @(Get-ChildItem -LiteralPath $InstallRoot -Force)
    if ($items.Count -ne $expectedFiles.Count -or @($items | Where-Object {
        $_.PSIsContainer -or $_.Name -notin $expectedFiles
    }).Count) { throw "Unexpected files in existing WinDivert stack." }
    foreach ($name in $expectedFiles) { Assert-PlainPath (Join-Path $InstallRoot $name) }
    if ($ProtectedLayout) {
        Assert-ImageAcl $InstallRoot $true
        Assert-ImageAcl $MarkerPath $false
        foreach ($name in $expectedFiles) { Assert-ImageAcl (Join-Path $InstallRoot $name) $false }
    }
    $old = Verify-Source -Directory $InstallRoot
    $marker = Get-Content -LiteralPath $MarkerPath -Raw | ConvertFrom-Json
    if ($marker.schema -cne "arvectum.proxy.windows-windivert-stack.v1" -or
        $marker.version -cne $Version -or $marker.install_root -ine $InstallRoot -or
        $marker.service.name -cne $ServiceName -or $marker.service.filename -cne $ServiceFile -or
        $marker.service.sha256 -ine $old.service_sha256 -or
        $marker.dependency.dll_sha256 -ine $old.dll_sha256 -or
        $marker.dependency.driver_sha256 -ine $old.driver_sha256 -or
        $marker.dependency.license_sha256 -ine $old.license_sha256 -or
        $marker.dependency.driver_signer_thumbprint -ine $old.driver_signer_thumbprint) {
        throw "Previous WinDivert marker does not match verified owned files."
    }
    return [ordered]@{
        service_hash = $old.service_sha256
        marker_hash = Get-Sha256 $MarkerPath
        source_commit = [string]$marker.source_commit
        dependency_hash = Get-Sha256 (Join-Path $InstallRoot "windivert-dependency.json")
        running = ($service.Status -eq "Running")
    }
}

function New-AdminDirectoryAcl {
    $acl = New-Object Security.AccessControl.DirectorySecurity
    $acl.SetAccessRuleProtection($true, $false)
    foreach ($sidText in @("S-1-5-18", "S-1-5-32-544")) {
        $sid = New-Object Security.Principal.SecurityIdentifier($sidText)
        $rule = New-Object Security.AccessControl.FileSystemAccessRule(
            $sid, "FullControl", "ContainerInherit,ObjectInherit", "None", "Allow")
        $acl.AddAccessRule($rule)
    }
    $acl.SetOwner((New-Object Security.Principal.SecurityIdentifier("S-1-5-32-544")))
    return $acl
}

function Assert-AdminDirectory([string]$path) {
    Assert-PlainPath $path
    if (-not (Test-Path -LiteralPath $path -PathType Container)) { throw "Native maintenance directory absent." }
    # Windows PowerShell 5.1 may inherit a PSModulePath from pwsh 7.
    # Use its framework ACL API directly, with the same mandatory checks.
    $actual = [IO.Directory]::GetAccessControl($path)
    if (-not $actual.AreAccessRulesProtected -or
        $actual.GetOwner([Security.Principal.SecurityIdentifier]).Value -ne "S-1-5-32-544") {
        throw "Native backup ACL verification failed."
    }
    $rules = @($actual.GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier]))
    if ($rules.Count -ne 2 -or @($rules | Where-Object {
        $_.IdentityReference.Value -notin @("S-1-5-18","S-1-5-32-544") -or
        $_.AccessControlType -ne "Allow" -or $_.FileSystemRights -ne "FullControl"
    }).Count) { throw "Native backup access rules mismatch." }
    foreach ($rule in $rules) {
        if ([int]$rule.InheritanceFlags -ne 3 -or
            $rule.PropagationFlags -ne "None" -or $rule.IsInherited) {
            throw "Native maintenance directory inheritance mismatch."
        }
    }
}

function Get-MaintenanceRoot {
    $parent = [Environment]::GetFolderPath([Environment+SpecialFolder]::ProgramFiles)
    if (-not $parent) { throw "Program Files unavailable for native maintenance." }
    Assert-PlainPath $parent
    $path = Join-Path $parent "Arvectum-WinDivert-Maintenance"
    if (-not (Test-Path -LiteralPath $path)) {
        [IO.Directory]::CreateDirectory($path, (New-AdminDirectoryAcl)) | Out-Null
    }
    Assert-AdminDirectory $path
    return $path
}

function Enter-NativeLifecycle {
    $root = Get-MaintenanceRoot
    $path = Join-Path $root "lifecycle.lock"
    Assert-PlainPath $path
    # Hold one exclusive handle across Install or Uninstall. A stale file
    # after process death is harmless; never remove another process's lock.
    return [IO.File]::Open($path, [IO.FileMode]::OpenOrCreate,
        [IO.FileAccess]::ReadWrite, [IO.FileShare]::None)
}

function Assert-NoPendingNativeRollback {
    $root = Get-MaintenanceRoot
    $pending = @(Get-ChildItem -LiteralPath $root -Force -Filter "rollback-*")
    if ($pending.Count) {
        throw "Unresolved native maintenance backup exists; explicit Administrator recovery required."
    }
}

function Write-NativeRecoveryReceipt($Backup, $Previous, $Verified, $Build) {
    Assert-PlainPath $Backup
    $receipt = [ordered]@{
        schema = "arvectum.proxy.native-recovery-intent.v1"
        phase = "before_mutation"
        created_at_utc = [DateTime]::UtcNow.ToString("o")
        source_commit = $SourceCommit
        incoming_service_sha256 = $Verified.service_sha256
        incoming_dependency_sha256 = $Build.dependency_manifest_sha256
        previous = $Previous
    }
    $path = Join-Path $Backup "transaction.json"
    $bytes = [Text.Encoding]::UTF8.GetBytes(($receipt | ConvertTo-Json -Depth 6))
    $file = [IO.File]::Open($path, [IO.FileMode]::CreateNew,
        [IO.FileAccess]::Write, [IO.FileShare]::None)
    try {
        $file.Write($bytes, 0, $bytes.Length)
        $file.Flush($true)
    } finally { $file.Dispose() }
    if ([Convert]::ToBase64String([IO.File]::ReadAllBytes($path)) -cne
        [Convert]::ToBase64String($bytes)) { throw "Native recovery intent readback mismatch." }
}

function New-ProtectedBackup {
    $parent = Get-MaintenanceRoot
    $path = Join-Path $parent ("rollback-" + [guid]::NewGuid().ToString("N"))
    if (Test-Path -LiteralPath $path) { throw "Backup path already exists." }
    [IO.Directory]::CreateDirectory($path, (New-AdminDirectoryAcl)) | Out-Null
    Assert-AdminDirectory $path
    return $path
}

function Stop-StackService {
    Assert-OwnedServiceIdentity
    $service = Get-OwnedService
    if ($null -eq $service) { throw "Owned WinDivert service disappeared." }
    if ($service.Status -ne "Stopped") {
        Stop-Service -Name $ServiceName -ErrorAction Stop
        (Get-Service -Name $ServiceName).WaitForStatus(
            [ServiceProcess.ServiceControllerStatus]::Stopped, [TimeSpan]::FromSeconds(15))
    }
}

function Start-StackService {
    Assert-OwnedServiceIdentity
    Start-Service -Name $ServiceName
    (Get-Service -Name $ServiceName).WaitForStatus(
        [ServiceProcess.ServiceControllerStatus]::Running, [TimeSpan]::FromSeconds(15))
}

function New-StackService {
    $servicePath = Join-Path $InstallRoot $ServiceFile
    $serviceArgs = @{
        Name = $ServiceName
        BinaryPathName = ('"{0}"' -f $servicePath)
        DisplayName = $ServiceDisplayName
        Description = "Privileged per-application routing service for Arvectum Proxy Launcher."
        StartupType = "Automatic"
        DependsOn = "BFE"
    }
    New-Service @serviceArgs | Out-Null
}
function Assert-NativeInstallLayout {
    if (-not $ProtectedLayout) {
        throw "Legacy WinDivert installation requires separately verified migration; in-place install refused."
    }
}

function Install-Stack {
    Assert-NativeInstallLayout
    if (-not $SourceDirectory) { throw "SourceDirectory is required for Install." }
    Assert-Elevated
    $verified = Verify-Source -Directory $SourceDirectory
    Assert-GovernedNativeSigner (Join-Path $verified.source $ServiceFile)
    $build = Get-Content -LiteralPath (Join-Path $verified.source "windivert-stack-build.json") -Raw | ConvertFrom-Json
    if ($SourceCommit -cnotmatch '^[0-9a-f]{40}$' -or
        $build.schema -cne "arvectum.proxy.windows-windivert-build.v1" -or
        $build.version -cne $Version -or $build.source_commit -cne $SourceCommit -or
        $build.service.filename -cne $ServiceFile -or $build.service.sha256 -ine $verified.service_sha256 -or
        $build.dependency_manifest_sha256 -ine (Get-Sha256 (Join-Path $verified.source "windivert-dependency.json"))) {
        throw "Incoming native bundle identity mismatch."
    }
    Assert-NoForeignWinDivertDriverService
    $previous = Get-InstalledSnapshot
    if ($null -ne $previous) { Assert-GovernedNativeSigner (Join-Path $InstallRoot $ServiceFile) }
    if ($null -ne $previous -and $previous.running -and
        $previous.source_commit -ceq $SourceCommit -and
        $previous.service_hash -ieq $verified.service_sha256 -and
        $previous.dependency_hash -ieq $build.dependency_manifest_sha256) {
        Write-Diagnostic "exact native stack already running; no mutation"
        Write-Output ("ARVECTUM_WINDIVERT_STACK_INSTALLED service={0} version={1}" -f $ServiceName, $Version)
        return
    }
    $servicePath = Join-Path $InstallRoot $ServiceFile
    $backup = $null
    $incoming = $null
    $mutationStarted = $false
    $freshRootCreated = $false
    $freshServiceCreated = $false
    $success = $false
    $rollbackVerified = $false
    try {
        # Snapshot the approved bundle into administrator-only storage.
        # The original user-writable source is never used for live copies.
        $backup = New-ProtectedBackup
        $incoming = Join-Path $backup "incoming"
        New-Item -ItemType Directory -Path $incoming | Out-Null
        foreach ($name in @($ServiceFile, "WinDivert.dll", "WinDivert64.sys", "WinDivert-LICENSE", "windivert-dependency.json")) {
            $file = Join-Path $verified.source $name
            Assert-PlainPath $file
            Copy-Item -LiteralPath $file -Destination (Join-Path $incoming $name)
        }
        $staged = Verify-Source -Directory $incoming
        Assert-GovernedNativeSigner (Join-Path $incoming $ServiceFile)
        if ($staged.service_sha256 -ine $verified.service_sha256 -or
            $staged.dll_sha256 -ine $verified.dll_sha256 -or
            $staged.driver_sha256 -ine $verified.driver_sha256 -or
            $staged.license_sha256 -ine $verified.license_sha256 -or
            $staged.driver_signer_thumbprint -ine $verified.driver_signer_thumbprint -or
            (Get-Sha256 (Join-Path $incoming "windivert-dependency.json")) -ine $build.dependency_manifest_sha256) {
            throw "Protected incoming native snapshot mismatch."
        }
        if ($null -ne $previous) {
            if ((Get-Sha256 (Join-Path $incoming "windivert-dependency.json")) -ine $previous.dependency_hash) {
                throw "Dependency manifest changed; in-place native upgrade refused."
            }
            Copy-Item -LiteralPath $servicePath -Destination (Join-Path $backup $ServiceFile)
            Copy-Item -LiteralPath $MarkerPath -Destination (Join-Path $backup "windivert-stack.json")
            Assert-Sha256 (Join-Path $backup $ServiceFile) $previous.service_hash | Out-Null
            Assert-Sha256 (Join-Path $backup "windivert-stack.json") $previous.marker_hash | Out-Null
            $previous | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $backup "previous.json") -Encoding UTF8
            Write-Diagnostic "verified previous native backup: $backup"
            $current = Get-InstalledSnapshot
            if ($null -eq $current -or $current.service_hash -ine $previous.service_hash -or
                $current.marker_hash -ine $previous.marker_hash -or
                $current.running -ne $previous.running) { throw "Previous native state changed before mutation." }
            Write-NativeRecoveryReceipt $backup $previous $staged $build
            $mutationStarted = $true
            Stop-StackService
            Copy-Item -LiteralPath (Join-Path $incoming $ServiceFile) -Destination $servicePath -Force
        } else {
            Write-NativeRecoveryReceipt $backup $null $staged $build
            $mutationStarted = $true
            Initialize-ImageRoot
            if ($ProtectedLayout) {
                [IO.Directory]::CreateDirectory($InstallRoot,(New-ImageAcl $true)) | Out-Null
                $freshRootCreated = $true
                Assert-ImageAcl $InstallRoot $true
            } else {
                New-Item -ItemType Directory -Path $InstallRoot | Out-Null
                $freshRootCreated = $true
            }
            foreach ($name in @($ServiceFile, "WinDivert.dll", "WinDivert64.sys", "WinDivert-LICENSE", "windivert-dependency.json")) {
                Copy-Item -LiteralPath (Join-Path $incoming $name) -Destination (Join-Path $InstallRoot $name)
                Set-OwnedImageFileAcl (Join-Path $InstallRoot $name)
            }
            New-StackService
            $freshServiceCreated = $true
        }
        Set-OwnedImageFileAcl $servicePath
        Assert-Sha256 $servicePath $verified.service_sha256 | Out-Null
        Assert-GovernedNativeSigner $servicePath
        Start-StackService
        Write-Marker -Verified $verified
        $installed = Get-InstalledSnapshot
        if ($null -eq $installed -or -not $installed.running -or
            $installed.service_hash -ine $verified.service_sha256) { throw "Native install readback mismatch." }
        $success = $true
    } catch {
        $failure = $_
        if ($mutationStarted) {
            try {
                if ($null -ne $previous) {
                    Assert-NoForeignWinDivertDriverService
                    Assert-PlainPath $InstallRoot
                    Assert-PlainPath $MarkerPath
                    Assert-Sha256 (Join-Path $backup $ServiceFile) $previous.service_hash | Out-Null
                    Assert-Sha256 (Join-Path $backup "windivert-stack.json") $previous.marker_hash | Out-Null
                    Stop-StackService
                    Assert-PlainPath $servicePath
                    Copy-Item -LiteralPath (Join-Path $backup $ServiceFile) -Destination $servicePath -Force
                    Copy-Item -LiteralPath (Join-Path $backup "windivert-stack.json") -Destination $MarkerPath -Force
                    Set-OwnedImageFileAcl $servicePath
                    Set-OwnedImageFileAcl $MarkerPath
                    Assert-Sha256 $servicePath $previous.service_hash | Out-Null
                    Assert-Sha256 $MarkerPath $previous.marker_hash | Out-Null
                    Assert-GovernedNativeSigner $servicePath
                    if ($previous.running) { Start-StackService }
                    $restored = Get-InstalledSnapshot
                    if ($null -eq $restored -or $restored.running -ne $previous.running -or $restored.service_hash -ine $previous.service_hash -or
                        $restored.marker_hash -ine $previous.marker_hash) { throw "Native rollback readback mismatch." }
                } else {
                    if ($freshServiceCreated) {
                        Remove-OwnedService
                        # The candidate may already have opened WinDivert before
                        # marker publication or final readback failed. Remove
                        # only its exact owned driver before deleting image bytes.
                        Assert-NoForeignWinDivertDriverService
                        Remove-OwnedWinDivertDriverService
                        if (Get-WinDivertDriverImagePath) { throw "Fresh rollback driver registration remains." }
                    }
                    if ($freshRootCreated) {
                        foreach ($name in @($ServiceFile, "WinDivert.dll", "WinDivert64.sys", "WinDivert-LICENSE", "windivert-dependency.json")) {
                            $file = Join-Path $InstallRoot $name
                            if (Test-Path -LiteralPath $file) { Remove-Item -LiteralPath $file -Force }
                        }
                        if (@(Get-ChildItem -LiteralPath $InstallRoot -Force).Count) { throw "Unexpected fresh stack files." }
                        Remove-Item -LiteralPath $InstallRoot
                    }
                    if (Test-Path -LiteralPath $MarkerPath) { Remove-Item -LiteralPath $MarkerPath -Force }
                    if ($null -ne (Get-InstalledSnapshot)) { throw "Fresh rollback not empty." }
                }
                $rollbackVerified = $true
                Write-Diagnostic "native rollback verified"
            } catch {
                Write-Diagnostic "CRITICAL native rollback failed; backup retained: $backup; error=$($_.Exception.Message)"
            }
        }
        throw $failure
    } finally {
        if ($backup -and ($success -or $rollbackVerified -or -not $mutationStarted)) {
            Assert-PlainPath $backup
            if ($incoming -and (Test-Path -LiteralPath $incoming -PathType Container)) {
                Assert-PlainPath $incoming
                foreach ($name in @($ServiceFile, "WinDivert.dll", "WinDivert64.sys", "WinDivert-LICENSE", "windivert-dependency.json")) {
                    $file = Join-Path $incoming $name
                    if (Test-Path -LiteralPath $file) { Remove-Item -LiteralPath $file -Force -ErrorAction SilentlyContinue }
                }
                if (@(Get-ChildItem -LiteralPath $incoming -Force).Count -eq 0) {
                    Remove-Item -LiteralPath $incoming -Force -ErrorAction SilentlyContinue
                }
            }
            foreach ($name in @($ServiceFile, "windivert-stack.json", "previous.json", "transaction.json")) {
                $file = Join-Path $backup $name
                if (Test-Path -LiteralPath $file) { Remove-Item -LiteralPath $file -Force -ErrorAction SilentlyContinue }
            }
            if (@(Get-ChildItem -LiteralPath $backup -Force).Count -eq 0) {
                Remove-Item -LiteralPath $backup -Force -ErrorAction SilentlyContinue
            }
        }
    }
    Write-Output ("ARVECTUM_WINDIVERT_STACK_INSTALLED service={0} version={1}" -f $ServiceName, $Version)
}

function Uninstall-Stack {
    Assert-Elevated
    Assert-NoForeignWinDivertDriverService
    $previous = Get-InstalledSnapshot
    if ($null -eq $previous) {
        Write-Output "ARVECTUM_WINDIVERT_STACK_UNINSTALLED"
        return
    }
    Remove-OwnedService
    Assert-NoForeignWinDivertDriverService
    Remove-OwnedWinDivertDriverService
    if (Get-WinDivertDriverImagePath) { throw "Native uninstall driver registration remains." }
    Assert-PlainPath $InstallRoot
    Assert-PlainPath $MarkerPath
    foreach ($name in @($ServiceFile, "WinDivert.dll", "WinDivert64.sys", "WinDivert-LICENSE", "windivert-dependency.json")) {
        $file = Join-Path $InstallRoot $name
        Assert-PlainPath $file
        Remove-Item -LiteralPath $file -Force
    }
    if (@(Get-ChildItem -LiteralPath $InstallRoot -Force).Count) {
        throw "Unexpected files appeared during native uninstall."
    }
    Remove-Item -LiteralPath $InstallRoot -Force
    Remove-Item -LiteralPath $MarkerPath -Force
    if ($null -ne (Get-InstalledSnapshot)) { throw "Native uninstall readback not empty." }
    if ($ProtectedLayout) {
        Assert-ImageAcl $ProductRoot $true
        if (@(Get-ChildItem -LiteralPath $ProductRoot -Force).Count) { throw "Protected native root not empty." }
        Remove-Item -LiteralPath $ProductRoot
    }
    Write-Output "ARVECTUM_WINDIVERT_STACK_UNINSTALLED"
}

function Show-Status {
    $service = Get-OwnedService
    $marker = Test-Path -LiteralPath $MarkerPath -PathType Leaf
    $state = if ($null -eq $service) { "Absent" } else { [string]$service.Status }
    Write-Output (
        "ARVECTUM_WINDIVERT_STACK_STATUS marker={0} service={1}" -f
        $marker, $state
    )
}

try {
    if ($Action -in @("Install", "Uninstall") -and -not (Test-Elevated)) {
        $exitCode = Invoke-SelfElevated
        if ($exitCode -ne 0) {
            throw "Elevated WinDivert lifecycle child failed with exit code $exitCode."
        }
        exit 0
    }

    if ($RequireSignedPayload) { Get-GovernedNativeSigner $PSCommandPath | Out-Null }
    Write-Diagnostic "lifecycle start"
    $lifecycleLock = $null
    try {
        if ($Action -in @("Install", "Uninstall")) {
            $lifecycleLock = Enter-NativeLifecycle
            Assert-NoPendingNativeRollback
        }
        Select-NativeLayout
        switch ($Action) {
            "Install" { Install-Stack }
            "Uninstall" { Uninstall-Stack }
            "Status" { Show-Status }
        }
        Write-Diagnostic "lifecycle PASS"
    } finally {
        if ($null -ne $lifecycleLock) { $lifecycleLock.Dispose() }
    }
}
catch {
    Write-Diagnostic ("lifecycle FAIL error={0}" -f $_.Exception.Message)
    Write-Error $_.Exception.Message
    exit 1
}
