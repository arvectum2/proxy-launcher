[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'

# Read-only conservative audit. This is not an AccessCheck implementation.
# An unexpected allow ACE is a review finding, not proof of exploitability.
function Get-WriteGrantFindings($Acl, [bool]$Directory, [bool]$Ancestor) {
    $trusted = @('S-1-5-18','S-1-5-32-544',
        'S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464')
    $owner = $Acl.GetOwner([Security.Principal.SecurityIdentifier]).Value
    if ($owner -notin $trusted) {
        [pscustomobject]@{kind='unexpected_owner';sid=$owner;mask='owner'}
    }
    # DELETE, WRITE_DAC, WRITE_OWNER, GENERIC_ALL, GENERIC_WRITE.
    [long]$mask = 0x500D0000
    if ($Directory) {
        # DELETE_CHILD applies to a parent as well as the image directory.
        $mask = $mask -bor 0x40
        if (-not $Ancestor) { $mask = $mask -bor 0x116 }
    } else {
        $mask = $mask -bor 0x116
    }
    foreach ($rule in $Acl.GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier])) {
        if ($rule.AccessControlType -ne 'Allow' -or
            $rule.IdentityReference.Value -in $trusted -or
            ($rule.PropagationFlags -band [Security.AccessControl.PropagationFlags]::InheritOnly)) { continue }
        [long]$rights = [long]$rule.FileSystemRights -band 0xFFFFFFFFL
        if ($rights -band $mask) {
            [pscustomobject]@{kind='unexpected_write_allow';sid=$rule.IdentityReference.Value;mask=('{0:X8}' -f ($rights -band $mask))}
        }
    }
}

function Inspect-ImagePath([string]$Path,[bool]$Directory,[bool]$Ancestor) {
    if (-not (Test-Path -LiteralPath $Path)) {
        return [pscustomobject]@{path=$Path;state='missing';findings=@()}
    }
    $item = Get-Item -LiteralPath $Path -Force
    if ([bool]$item.PSIsContainer -ne $Directory) {
        return [pscustomobject]@{path=$Path;state='type_mismatch';findings=@()}
    }
    if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) {
        return [pscustomobject]@{path=$Path;state='reparse_point';findings=@()}
    }
    $acl = if ($Directory) { [IO.Directory]::GetAccessControl($Path) } else { [IO.File]::GetAccessControl($Path) }
    $findings = @(Get-WriteGrantFindings $acl $Directory $Ancestor)
    return [pscustomobject]@{path=$Path;state='read';findings=$findings}
}

$common = [Environment]::GetFolderPath([Environment+SpecialFolder]::CommonApplicationData)
$legacy = Join-Path $common 'Arvectum\ProxyLauncher'
$protected = Join-Path ([Environment]::GetFolderPath([Environment+SpecialFolder]::ProgramFiles)) 'Arvectum-WinDivert'
$legacyPresent = (Test-Path -LiteralPath (Join-Path $legacy 'WinDivert')) -or
    (Test-Path -LiteralPath (Join-Path $legacy 'windivert-stack.json'))
if ($legacyPresent -and (Test-Path -LiteralPath $protected)) { throw 'Ambiguous installed native layouts.' }
$product = if ($legacyPresent) { $legacy } else { $protected }
$root = Join-Path $product 'WinDivert'
$marker = Join-Path (Split-Path -Parent $root) 'windivert-stack.json'
$expected = @('ArvectumProxyWinDivertRoutingService.exe','WinDivert.dll','WinDivert64.sys','WinDivert-LICENSE','windivert-dependency.json')
$checks = @()
$cursor = $root
# Traverse all ancestors before file ACL reads. Do not follow any reparse
# component to inspect descendants; unresolved paths block acceptance.
$parents = @()
while ($cursor) {
    $parents += $cursor
    $next = Split-Path -Parent $cursor
    if (-not $next -or $next -eq $cursor) { break }
    $cursor = $next
}
for ($i=$parents.Count-1;$i -ge 0;$i--) {
    $check = Inspect-ImagePath $parents[$i] $true ($i -ne 0)
    $checks += $check
    if ($check.state -ne 'read') { break }
}
if ($checks.Count -eq $parents.Count -and $checks[-1].state -eq 'read') {
    foreach ($name in $expected) { $checks += Inspect-ImagePath (Join-Path $root $name) $false $false }
    $checks += Inspect-ImagePath $marker $false $false
}
$svc = Get-CimInstance Win32_Service -Filter "Name='ArvectumProxyWinDivertRouting'" -ErrorAction Stop
$image = '"' + (Join-Path $root $expected[0]) + '"'
$identity = $null -ne $svc -and $svc.PathName -ieq $image -and
    $svc.StartName -ieq 'LocalSystem' -and $svc.StartMode -eq 'Auto' -and $svc.ServiceType -eq 'Own Process'
$issues = @($checks | Where-Object { $_.state -ne 'read' -or $_.findings.Count -gt 0 })
[pscustomobject]@{
    schema='arvectum.proxy.native-image-boundary-audit.v1'
    result=$(if ($identity -and $issues.Count -eq 0) {'NO_OBSERVED_FINDINGS'} else {'REVIEW_REQUIRED'})
    service_identity_matches=[bool]$identity
    checked_paths=$checks.Count
    flagged_paths=$issues.Count
    checks=$checks
    limitations='Conservative ACE/owner review only; not effective AccessCheck, package signature, service DACL, or a race-free path guarantee.'
} | ConvertTo-Json -Depth 7
