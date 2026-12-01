<# Canonical APL-REL-006 / APL-WIN-010..012 installer build. Requires exact Inno Setup 6.7.1. #>
[CmdletBinding()]
param(
    [string]$PythonExecutable = 'python',
    [string]$IsccPath,
    [switch]$SyntheticPredecessor,
    [switch]$UseExistingPayload,
    [string]$ApplicationExe,
    [string]$PortableZip,
    [string]$BuildResultPath,
    [string]$ExpectedApplicationSha256,
    [string]$NativeStackBundle,
    [string]$WinDivertStackBundle,
    [string]$SignedWinDivertHelper,
    [switch]$AllowTestNativeStack,
    [switch]$WindowsAppExclusionsPreview
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
if ($SignedWinDivertHelper -and -not $WinDivertStackBundle) { throw 'SignedWinDivertHelper requires WinDivertStackBundle.' }
if ([Environment]::OSVersion.Platform -ne [PlatformID]::Win32NT) { throw 'Windows installer build must run on Windows.' }
$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
Set-Location $root

function Hash([string]$Path) { (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant() }

$canonicalVersion = (Get-Content VERSION -Raw).Trim()
$semver = [regex]::Match($canonicalVersion, '^(?<major>0|[1-9]\d*)\.(?<minor>0|[1-9]\d*)\.(?<patch>0|[1-9]\d*)(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?$')
if (-not $semver.Success) { throw "Invalid canonical VERSION: $canonicalVersion" }

$version = $canonicalVersion
$synthetic = $false
if ($SyntheticPredecessor) {
    if ($canonicalVersion -match '[-+]') { throw 'Synthetic predecessor generation requires a stable numeric canonical VERSION.' }
    $major = [int]$semver.Groups['major'].Value
    $minor = [int]$semver.Groups['minor'].Value
    $patch = [int]$semver.Groups['patch'].Value
    if ($patch -gt 0) {
        $version = "$major.$minor.$($patch - 1)"
    } elseif ($minor -gt 0) {
        $version = "$major.$($minor - 1).0"
    } else {
        throw "Cannot derive a synthetic predecessor for $canonicalVersion"
    }
    $synthetic = $true
}

$versionCore = ($version -split '[-+]')[0]
$versionInfoVersion = "$versionCore.0"
$exe = Join-Path $root 'dist\Arvectum Proxy Launcher.exe'
$portableZipPath = Join-Path $root "out\Arvectum-Proxy-Launcher-$canonicalVersion-windows-x64-portable.zip"

if ($UseExistingPayload) {
    foreach ($input in @($ApplicationExe, $PortableZip, $BuildResultPath)) {
        if ([string]::IsNullOrWhiteSpace($input)) { throw 'UseExistingPayload requires -ApplicationExe, -PortableZip, and -BuildResultPath.' }
        if (-not (Test-Path -LiteralPath $input -PathType Leaf)) { throw "UseExistingPayload input does not exist: $input" }
    }
    $exe = (Resolve-Path -LiteralPath $ApplicationExe).Path
    $portableZipPath = (Resolve-Path -LiteralPath $PortableZip).Path
    $buildResult = Get-Content -LiteralPath $BuildResultPath -Raw | ConvertFrom-Json
    if ([string]$buildResult.version -cne $canonicalVersion) { throw 'UseExistingPayload build-result version does not match VERSION.' }
    if ([string]$buildResult.format -cne 'portable') { throw 'UseExistingPayload build-result format must be portable.' }
    if ([string]$buildResult.source_commit -cne (git rev-parse HEAD).Trim()) { throw 'UseExistingPayload build-result source_commit does not match HEAD.' }
    if ((Hash $portableZipPath) -cne ([string]$buildResult.zip_sha256).ToLowerInvariant()) { throw 'UseExistingPayload portable ZIP hash does not match build-result.json.' }
    if ((Hash $exe) -cne ([string]$buildResult.exe_sha256).ToLowerInvariant()) { throw 'UseExistingPayload application hash does not match build-result.json.' }
    if ($ExpectedApplicationSha256 -and (Hash $exe) -cne $ExpectedApplicationSha256.ToLowerInvariant()) { throw 'UseExistingPayload application hash does not match -ExpectedApplicationSha256.' }
} elseif (-not (Test-Path -LiteralPath $exe) -or -not (Test-Path -LiteralPath $portableZipPath)) {
    & (Join-Path $root 'tools\clean_build_windows.ps1') -PythonExecutable $PythonExecutable
    if ($LASTEXITCODE) { throw 'portable build failed' }
    & (Join-Path $root 'tools\windows_promoted_license_compliance.ps1') -PortableZip $portableZipPath
    if ($LASTEXITCODE) { throw 'APL-IP-004 portable license compliance failed' }
}
if (-not (Test-Path -LiteralPath $exe)) { throw 'dist\\Arvectum Proxy Launcher.exe is required' }
if (-not (Test-Path -LiteralPath $portableZipPath)) { throw 'APL-IP-004 compliant portable ZIP is required' }

$payload = Join-Path $root 'out\installer-payload'
Remove-Item -LiteralPath $payload -Recurse -Force -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Path $payload -Force | Out-Null
Copy-Item -LiteralPath $exe -Destination (Join-Path $payload 'Arvectum Proxy Launcher.exe')
Copy-Item -LiteralPath (Join-Path $root 'installer\upgrade_helper.ps1') -Destination $payload
Copy-Item -LiteralPath (Join-Path $root 'installer\uninstall_helper.ps1') -Destination $payload
$nativeStackEnabled = $false
$nativeStackManifest = $null
$nativeStackManifestSha256 = $null
$nativeStackHelperSha256 = $null
$previewModeHelperSha256 = $null
$winDivertStackEnabled = $false
$winDivertDependencyManifestSha256 = $null
$winDivertServiceHelperSha256 = $null
$winDivertHelperSigner = $null
$winDivertServiceSha256 = $null
if ($WindowsAppExclusionsPreview -and -not $NativeStackBundle) {
    throw 'WindowsAppExclusionsPreview requires -NativeStackBundle.'
}
if ($SyntheticPredecessor -and $WindowsAppExclusionsPreview) {
    throw 'WindowsAppExclusionsPreview cannot be combined with SyntheticPredecessor.'
}
if ($WinDivertStackBundle -and $NativeStackBundle) {
    throw 'WinDivertStackBundle and NativeStackBundle are mutually exclusive.'
}
if ($WindowsAppExclusionsPreview -and $WinDivertStackBundle) {
    throw 'WindowsAppExclusionsPreview cannot use the production WinDivert stack.'
}
if ($SyntheticPredecessor -and $WinDivertStackBundle) {
    throw 'SyntheticPredecessor cannot embed the production WinDivert stack.'
}
if ($NativeStackBundle) {
    $nativeSource = (Resolve-Path -LiteralPath $NativeStackBundle).Path
    $nativeManifestPath = Join-Path $nativeSource 'native-stack-bundle.json'
    if (-not (Test-Path -LiteralPath $nativeManifestPath -PathType Leaf)) {
        throw 'NativeStackBundle does not contain native-stack-bundle.json.'
    }
    $nativeStackManifest = Get-Content -LiteralPath $nativeManifestPath -Raw | ConvertFrom-Json
    if ([string]$nativeStackManifest.schema -cne 'arvectum.proxy.windows-native-stack.v1') {
        throw 'NativeStackBundle schema mismatch.'
    }
    if ([int]$nativeStackManifest.protocol_version -ne 3) {
        throw 'NativeStackBundle protocol mismatch.'
    }
    $nativeMode = [string]$nativeStackManifest.signing_mode
    if ($nativeMode -cne 'production' -and $nativeMode -cne 'test') {
        throw 'NativeStackBundle signing_mode is invalid.'
    }
    if ($nativeMode -eq 'test' -and -not $AllowTestNativeStack) {
        throw 'Test native stack requires -AllowTestNativeStack and must never be used for a public installer.'
    }
    if ($WindowsAppExclusionsPreview -and ($nativeMode -cne 'test' -or -not $AllowTestNativeStack)) {
        throw 'WindowsAppExclusionsPreview requires an explicitly allowed test native stack.'
    }
    foreach ($required in @(
        'ArvectumProxyRoutingCallout.sys',
        'ArvectumProxyRoutingCallout.inf',
        'ArvectumProxyRoutingCallout.cat',
        'ArvectumProxyRoutingService.exe',
        'ArvectumDriverPackageTool.exe'
    )) {
        if (-not (Test-Path -LiteralPath (Join-Path $nativeSource $required) -PathType Leaf)) {
            throw "NativeStackBundle missing $required."
        }
    }
    $nativeDest = Join-Path $payload 'native'
    Copy-Item -LiteralPath $nativeSource -Destination $nativeDest -Recurse
    $nativeHelper = Join-Path $root 'installer\native_stack_helper.ps1'
    Copy-Item -LiteralPath $nativeHelper -Destination $payload
    $nativeStackManifestSha256 = Hash (Join-Path $nativeDest 'native-stack-bundle.json')
    $nativeStackHelperSha256 = Hash (Join-Path $payload 'native_stack_helper.ps1')
    $nativeStackEnabled = $true
}
if ($WinDivertStackBundle) {
    $winDivertSource = (Resolve-Path -LiteralPath $WinDivertStackBundle).Path
    foreach ($required in @(
        'ArvectumProxyWinDivertRoutingService.exe',
        'WinDivert.dll',
        'WinDivert64.sys',
        'WinDivert-LICENSE',
        'windivert-dependency.json',
        'windivert-stack-build.json'
    )) {
        if (-not (Test-Path -LiteralPath (Join-Path $winDivertSource $required) -PathType Leaf)) {
            throw "WinDivertStackBundle missing $required."
        }
    }

    $winDivertBuildManifestPath = Join-Path $winDivertSource 'windivert-stack-build.json'
    $winDivertBuildManifest = Get-Content -LiteralPath $winDivertBuildManifestPath -Raw | ConvertFrom-Json
    if ([string]$winDivertBuildManifest.schema -cne 'arvectum.proxy.windows-windivert-build.v1') {
        throw 'WinDivertStackBundle build manifest schema mismatch.'
    }
    if ([string]$winDivertBuildManifest.version -cne '2.2.2') {
        throw 'WinDivertStackBundle version mismatch.'
    }
    $head = (git rev-parse HEAD).Trim()
    if ([string]$winDivertBuildManifest.source_commit -cne $head) {
        throw 'WinDivertStackBundle source_commit does not match HEAD.'
    }
    if ([string]$winDivertBuildManifest.service.filename -cne 'ArvectumProxyWinDivertRoutingService.exe') {
        throw 'WinDivertStackBundle service filename mismatch.'
    }

    $winDivertDependencyPath = Join-Path $winDivertSource 'windivert-dependency.json'
    $winDivertDependency = Get-Content -LiteralPath $winDivertDependencyPath -Raw | ConvertFrom-Json
    if ([string]$winDivertDependency.schema -cne 'arvectum.proxy.windivert-dependency.v1' -or
        [string]$winDivertDependency.version -cne '2.2.2') {
        throw 'WinDivert dependency manifest identity mismatch.'
    }

    $expectedWinDivertDll = 'c1e060ee19444a259b2162f8af0f3fe8c4428a1c6f694dce20de194ac8d7d9a2'
    $expectedWinDivertDriver = '8da085332782708d8767bcace5327a6ec7283c17cfb85e40b03cd2323a90ddc2'
    $expectedWinDivertLicense = '14a0cb5214d536e4fdae6aa3f5696f981eeda106cd026e9794bba489ee79d628'
    $expectedWinDivertSigner = '043589F75FCE2795E7F2CC3E526D46784D5DDAB3'

    $winDivertServicePath = Join-Path $winDivertSource 'ArvectumProxyWinDivertRoutingService.exe'
    $winDivertDllPath = Join-Path $winDivertSource 'WinDivert.dll'
    $winDivertDriverPath = Join-Path $winDivertSource 'WinDivert64.sys'
    $winDivertLicensePath = Join-Path $winDivertSource 'WinDivert-LICENSE'
    $winDivertServiceHash = Hash $winDivertServicePath
    $winDivertDllHash = Hash $winDivertDllPath
    $winDivertDriverHash = Hash $winDivertDriverPath
    $winDivertLicenseHash = Hash $winDivertLicensePath
    $winDivertDependencyHash = Hash $winDivertDependencyPath

    if ($winDivertServiceHash -cne ([string]$winDivertBuildManifest.service.sha256).ToLowerInvariant()) {
        throw 'WinDivertStackBundle service hash mismatch.'
    }
    if ($winDivertDependencyHash -cne ([string]$winDivertBuildManifest.dependency_manifest_sha256).ToLowerInvariant()) {
        throw 'WinDivertStackBundle dependency manifest hash mismatch.'
    }
    if ($winDivertDllHash -cne $expectedWinDivertDll -or
        $winDivertDriverHash -cne $expectedWinDivertDriver -or
        $winDivertLicenseHash -cne $expectedWinDivertLicense) {
        throw 'WinDivertStackBundle pinned dependency hash mismatch.'
    }
    if ([string]$winDivertDependency.files.'WinDivert.dll' -cne $expectedWinDivertDll.ToUpperInvariant() -or
        [string]$winDivertDependency.files.'WinDivert64.sys' -cne $expectedWinDivertDriver.ToUpperInvariant() -or
        [string]$winDivertDependency.files.'WinDivert-LICENSE' -cne $expectedWinDivertLicense.ToUpperInvariant()) {
        throw 'WinDivert dependency manifest pinned hashes mismatch.'
    }
    $winDivertSignature = Get-AuthenticodeSignature -LiteralPath $winDivertDriverPath
    if ($winDivertSignature.Status -ne [System.Management.Automation.SignatureStatus]::Valid -or
        $null -eq $winDivertSignature.SignerCertificate -or
        $winDivertSignature.SignerCertificate.Thumbprint.ToUpperInvariant() -cne $expectedWinDivertSigner) {
        throw 'WinDivertStackBundle driver signature identity mismatch.'
    }

    $winDivertDest = Join-Path $payload 'windivert'
    New-Item -ItemType Directory -Path $winDivertDest -Force | Out-Null
    foreach ($name in @(
        'ArvectumProxyWinDivertRoutingService.exe',
        'WinDivert.dll',
        'WinDivert64.sys',
        'WinDivert-LICENSE',
        'windivert-dependency.json',
        'windivert-stack-build.json'
    )) {
        Copy-Item -LiteralPath (Join-Path $winDivertSource $name) -Destination $winDivertDest
    }
    $winDivertHelper = Join-Path $root 'installer\windivert_service_helper.ps1'
    $signedBuild = $false
    if ($UseExistingPayload) {
        $signedProperty = $buildResult.PSObject.Properties['authenticode_signed']
        $signedBuild = $null -ne $signedProperty -and $signedProperty.Value -eq $true
    }
    if ($signedBuild -or $SignedWinDivertHelper) {
        if (-not $SignedWinDivertHelper) { throw 'Signed WinDivert distribution requires a signed canonical maintenance helper.' }
        $signedHelper = (Resolve-Path -LiteralPath $SignedWinDivertHelper).Path
        $canonicalText = [IO.File]::ReadAllText($winDivertHelper).Replace([string][char]13+[char]10,[string][char]10).TrimEnd([char[]]@([char]13,[char]10))
        $signedText = [IO.File]::ReadAllText($signedHelper).Replace([string][char]13+[char]10,[string][char]10)
        $signatureStart = $signedText.IndexOf(([string][char]10+'# SIG # Begin signature block'),[StringComparison]::Ordinal)
        if ($signatureStart -lt 0 -or
            $signedText.Substring(0,$signatureStart).TrimEnd([char[]]@([char]13,[char]10)) -cne $canonicalText) {
            throw 'Signed maintenance helper does not match the canonical script source.'
        }
        $appSignature = Get-AuthenticodeSignature -LiteralPath $exe
        $nativeSignature = Get-AuthenticodeSignature -LiteralPath (Join-Path $winDivertDest 'ArvectumProxyWinDivertRoutingService.exe')
        $helperSignature = Get-AuthenticodeSignature -LiteralPath $signedHelper
        foreach ($sig in @($appSignature,$nativeSignature,$helperSignature)) {
            if ($sig.Status.ToString() -cne 'Valid' -or -not $sig.SignerCertificate) {
                throw 'Signed WinDivert distribution requires three valid signatures.'
            }
        }
        $winDivertHelperSigner = $helperSignature.SignerCertificate.Thumbprint.ToUpperInvariant()
        if ($appSignature.SignerCertificate.Thumbprint -ine $winDivertHelperSigner -or
            $nativeSignature.SignerCertificate.Thumbprint -ine $winDivertHelperSigner) {
            throw 'Signed WinDivert maintenance helper publisher mismatch.'
        }
        Copy-Item -LiteralPath $signedHelper -Destination (Join-Path $payload 'windivert_service_helper.ps1')
        if ((Hash $signedHelper) -cne (Hash (Join-Path $payload 'windivert_service_helper.ps1'))) {
            throw 'Signed maintenance helper staged bytes mismatch.'
        }
    } else {
        Copy-Item -LiteralPath $winDivertHelper -Destination $payload
    }
    $winDivertDependencyManifestSha256 = Hash (Join-Path $winDivertDest 'windivert-dependency.json')
    $winDivertServiceHelperSha256 = Hash (Join-Path $payload 'windivert_service_helper.ps1')
    $winDivertServiceSha256 = Hash (Join-Path $winDivertDest 'ArvectumProxyWinDivertRoutingService.exe')
    $winDivertStackEnabled = $true
}
if ($WindowsAppExclusionsPreview) {
    $previewHelper = Join-Path $root 'installer\windows_preview_mode_helper.ps1'
    if (-not (Test-Path -LiteralPath $previewHelper -PathType Leaf)) {
        throw 'Windows preview mode helper is missing.'
    }
    Copy-Item -LiteralPath $previewHelper -Destination $payload
    $previewModeHelperSha256 = Hash (Join-Path $payload 'windows_preview_mode_helper.ps1')
}
Copy-Item -LiteralPath (Join-Path $root 'LICENSE') -Destination (Join-Path $payload 'LICENSE.txt')
Copy-Item -LiteralPath (Join-Path $root 'THIRD_PARTY_NOTICES.txt') -Destination (Join-Path $payload 'THIRD_PARTY_NOTICES.txt')

$licenseExtract = Join-Path $root 'out\installer-license-source'
Remove-Item -LiteralPath $licenseExtract -Recurse -Force -ErrorAction SilentlyContinue
Expand-Archive -LiteralPath $portableZipPath -DestinationPath $licenseExtract -Force
$portableExe = Join-Path $licenseExtract 'Arvectum Proxy Launcher.exe'
if (-not (Test-Path -LiteralPath $portableExe -PathType Leaf)) { throw 'Portable ZIP does not contain Arvectum Proxy Launcher.exe.' }
if ((Hash $portableExe) -cne (Hash $exe)) { throw 'Portable ZIP application bytes do not match the installer payload application.' }
if ($UseExistingPayload) {
    $portableSums = Join-Path $licenseExtract 'SHA256SUMS.txt'
    if (-not (Test-Path -LiteralPath $portableSums -PathType Leaf)) { throw 'UseExistingPayload portable ZIP has no SHA256SUMS.txt.' }
    $sumMatch = Select-String -LiteralPath $portableSums -Pattern '^[0-9A-Fa-f]{64}\s+Arvectum Proxy Launcher\.exe$'
    if (@($sumMatch).Count -ne 1) { throw 'UseExistingPayload portable ZIP checksum manifest is ambiguous.' }
    $sumHash = ($sumMatch[0].Line -split '\s+')[0]
    if ($sumHash.ToLowerInvariant() -cne (Hash $exe)) { throw 'UseExistingPayload portable ZIP checksum does not match the installer payload application.' }
}
$portableBundle = Join-Path $licenseExtract 'THIRD_PARTY_LICENSES'
if (-not (Test-Path -LiteralPath (Join-Path $portableBundle 'manifest.json'))) {
    throw 'APL-IP-004: portable ZIP does not contain a verified third-party license bundle.'
}
Copy-Item -LiteralPath $portableBundle -Destination (Join-Path $payload 'THIRD_PARTY_LICENSES') -Recurse
$bundlePython = Join-Path $root '.build-venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $bundlePython)) { throw 'APL-IP-004: canonical build Python is unavailable for installer bundle verification.' }
& $bundlePython (Join-Path $root 'tools\third_party_license_bundle.py') --verify --output (Join-Path $payload 'THIRD_PARTY_LICENSES')
if ($LASTEXITCODE -ne 0) { throw 'APL-IP-004: installer third-party license bundle verification failed.' }
Remove-Item -LiteralPath $licenseExtract -Recurse -Force

function NormalizedVersionInfoValue($Value) {
    # Inno Setup may space-pad string-table fields in the PE resource. Windows
    # Explorer presents the same logical value without that padding, so compare
    # the semantic value while still requiring exact text/case after trimming.
    return ([string]$Value).Trim()
}

if (-not $IsccPath) {
    $IsccPath = @(
        "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
        "$env:ProgramFiles\Inno Setup 6\ISCC.exe",
        "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe"
    ) |
        Where-Object { $_ -and (Test-Path -LiteralPath $_) } |
        Select-Object -First 1
}
if (-not $IsccPath) { throw 'Inno Setup 6.7.1 ISCC.exe was not found.' }
if (-not (Test-Path -LiteralPath $IsccPath)) { throw "ISCC.exe path does not exist: $IsccPath" }

# ISCC.exe itself carries a 0.0.0 PE file version in official 6.7.1 builds, so
# Windows VersionInfo is not a trustworthy compiler-version probe. The canonical
# .iss file instead checks Inno Setup's own predefined ISPP Ver/PREPROCVER value:
# 0x06070100 == 6.7.1.0. Compilation therefore fails closed on any other version.
$requiredInnoSetupVersion = '6.7.1'
$isccHash = Hash $IsccPath

$manifest = [ordered]@{
    product='Arvectum Proxy Launcher'
    company='ООО «Арвектум»'
    version=$version
    canonical_version=$canonicalVersion
    synthetic_lifecycle_fixture=$synthetic
    platform='windows-x64'
    format='setup'
    source_commit=(git rev-parse HEAD).Trim()
    application_sha256=(Hash (Join-Path $payload 'Arvectum Proxy Launcher.exe'))
    upgrade_helper_sha256=(Hash (Join-Path $payload 'upgrade_helper.ps1'))
    uninstall_helper_sha256=(Hash (Join-Path $payload 'uninstall_helper.ps1'))
    native_stack_enabled=$nativeStackEnabled
    native_stack_signing_mode=if ($nativeStackManifest) { [string]$nativeStackManifest.signing_mode } else { $null }
    native_stack_allow_test_bundle=[bool]$AllowTestNativeStack
    windows_app_exclusions_preview=[bool]$WindowsAppExclusionsPreview
    windows_preview_mode_helper_sha256=$previewModeHelperSha256
    native_stack_bundle_manifest_sha256=$nativeStackManifestSha256
    native_stack_helper_sha256=$nativeStackHelperSha256
    windivert_stack_enabled=$winDivertStackEnabled
    windivert_dependency_manifest_sha256=$winDivertDependencyManifestSha256
    windivert_service_helper_sha256=$winDivertServiceHelperSha256
    windivert_helper_authenticode_signed=[bool]$winDivertHelperSigner
    windivert_helper_signer_thumbprint=$winDivertHelperSigner
    windivert_service_sha256=$winDivertServiceSha256
    third_party_license_manifest_sha256=(Hash (Join-Path $payload 'THIRD_PARTY_LICENSES\manifest.json'))
    inno_setup_version=$requiredInnoSetupVersion
    inno_setup_version_verification='compiler-preprocessor-ver-0x06070100'
    iscc_sha256=$isccHash
}
$payloadManifestPath = Join-Path $payload 'build_manifest.json'
$manifest | ConvertTo-Json | Set-Content -LiteralPath $payloadManifestPath -Encoding utf8
Write-Host "Selected ISCC.exe SHA256=$isccHash; exact Inno Setup $requiredInnoSetupVersion is enforced by the compiler preprocessor contract."

$isccArgs = @(
    "/DAppVersion=$version",
    "/DVersionInfoVersion=$versionInfoVersion",
    "/DPayloadDir=$payload"
)
if ($SyntheticPredecessor) { $isccArgs += '/DSyntheticLifecycleFixture=1' }
if ($nativeStackEnabled) {
    $isccArgs += "/DNativeStackPayloadDir=$(Join-Path $payload 'native')"
}
if ($winDivertStackEnabled) {
    $isccArgs += "/DWinDivertStackPayloadDir=$(Join-Path $payload 'windivert')"
    $isccArgs += "/DWinDivertSourceCommit=$((git rev-parse HEAD).Trim())"
    if ($winDivertHelperSigner) { $isccArgs += "/DSignedWinDivertHelper=1" }
}
if ($WindowsAppExclusionsPreview) {
    $isccArgs += '/DWindowsAppExclusionsPreview=1'
}
$isccArgs += 'installer\ArvectumProxyLauncher.iss'
& $IsccPath @isccArgs
if ($LASTEXITCODE -ne 0) { throw 'Inno Setup compilation failed (exact 6.7.1 compiler contract not satisfied or script compilation failed).' }
Write-Host "Inno Setup $requiredInnoSetupVersion compiler contract PASS."

$suffix = if ($SyntheticPredecessor) {
    '-synthetic-predecessor'
} elseif ($WindowsAppExclusionsPreview) {
    '-preview'
} else {
    ''
}
$setup = Join-Path $root "out\installer\Arvectum-Proxy-Launcher-$version-windows-x64-setup$suffix.exe"
if (-not (Test-Path -LiteralPath $setup)) { throw "Expected setup EXE was not produced: $setup" }
$setupHash = Hash $setup

$setupInfo = (Get-Item -LiteralPath $setup).VersionInfo
$actualCompany = NormalizedVersionInfoValue $setupInfo.CompanyName
$actualProduct = NormalizedVersionInfoValue $setupInfo.ProductName
$actualDescription = NormalizedVersionInfoValue $setupInfo.FileDescription
$actualFileVersion = NormalizedVersionInfoValue $setupInfo.FileVersion
if ($actualCompany -cne 'ООО «Арвектум»') { throw "Setup CompanyName mismatch: '$actualCompany'" }
if ($actualProduct -cne 'Arvectum Proxy Launcher') { throw "Setup ProductName mismatch: '$actualProduct'" }
if ($actualDescription -cne 'Arvectum Proxy Launcher Windows Installer') { throw "Setup FileDescription mismatch: '$actualDescription'" }
if ($actualFileVersion -cne $versionInfoVersion) { throw "Setup FileVersion mismatch: '$actualFileVersion' != '$versionInfoVersion'" }

if ($env:GITHUB_OUTPUT) {
    if ($SyntheticPredecessor) {
        "predecessor_setup_path=$setup" >> $env:GITHUB_OUTPUT
        "predecessor_version=$version" >> $env:GITHUB_OUTPUT
    } else {
        "setup_path=$setup" >> $env:GITHUB_OUTPUT
        "setup_name=$(Split-Path $setup -Leaf)" >> $env:GITHUB_OUTPUT
        "setup_sha256=$setupHash" >> $env:GITHUB_OUTPUT
        "build_manifest_path=$payloadManifestPath" >> $env:GITHUB_OUTPUT
    }
}
Write-Host "Installer build PASS: $setup SHA256=$setupHash synthetic=$synthetic"
