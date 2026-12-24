param(
    [string]$ProjectRoot = "",
    [string]$PythonExe = ""
)

$ErrorActionPreference = "Stop"

if (-not $ProjectRoot) {
    # This script lives in <repo>\web\scripts, so the repo root is two levels up.
    $ProjectRoot = Join-Path $PSScriptRoot "..\.."
}
$ProjectRoot = (Resolve-Path $ProjectRoot).Path

if (-not $PythonExe) {
    $PythonExe = Join-Path $ProjectRoot "web\backend-service\venv\Scripts\python.exe"
}

$backendDir = Join-Path $ProjectRoot "web\backend-service"
$managePy = Join-Path $backendDir "manage.py"
$settingsPath = Join-Path $backendDir "config\settings.py"

$results = New-Object System.Collections.Generic.List[object]

function Add-Check {
    param(
        [string]$Id,
        [string]$Status,
        [string]$Detail,
        [string]$Label
    )
    $results.Add([PSCustomObject]@{
        Check  = $Id
        Result = $Status
        Detail = $Detail
        Label  = $Label
    })
}

function Test-ForbiddenGitPath {
    param([string]$PathText)
    $p = $PathText.Trim().Replace("\", "/")
    if (-not $p) { return $false }
    if ($p -match '(^|/)\.env(\..+)?$' -and $p -notmatch '(^|/)\.env\.example$') { return $true }
    if ($p -match '(^|/)(venv|node_modules|dist)(/|$)') { return $true }
    if ($p -match '(^|/)(db\.sqlite3|audit\.log)$') { return $true }
    return $false
}

function Get-SecurityWarningSummary {
    param([string]$WarnId)
    switch ($WarnId) {
        "security.W004" { return "Enable HSTS header to enforce HTTPS connections" }
        "security.W008" { return "Redirect all HTTP traffic to HTTPS in production" }
        "security.W012" { return "Set SESSION_COOKIE_SECURE so cookies require HTTPS" }
        "security.W016" { return "Set CSRF_COOKIE_SECURE so CSRF cookie requires HTTPS" }
        "security.W018" { return "Turn DEBUG off before deploying to production" }
        "security.W019" { return "Set X_FRAME_OPTIONS to prevent clickjacking framing" }
        "security.W020" { return "Set ALLOWED_HOSTS to trusted production domain names" }
        default         { return "Review Django deployment security warning for production" }
    }
}

# ---------------------------------------------------------------------------
# N6: Passwords are hashed (SDD 3.5, RAD 3.3 Legal)
# ---------------------------------------------------------------------------
$pyN6 = "from django.conf import settings; from django.contrib.auth import get_user_model; from data_access.models import Patient, Physiotherapist; User = get_user_model(); [print('N6_TABLE|{0}|{1}|{2}|{3}'.format(n, len(r), sum(1 for p in r if isinstance(p, str) and p.startswith('pbkdf2_sha256`$')), sum(1 for p in r if not isinstance(p, str) or p == '123123' or '`$' not in p))) for n, m in [('Patient', Patient), ('Physiotherapist', Physiotherapist), ('AuthUser', User)] for r in [list(m.objects.values_list('password', flat=True))]]; h = list(getattr(settings, 'PASSWORD_HASHERS', [])); f = h[0] if h else ''; print('N6_HASHER|{0}|{1}'.format('PBKDF2' in f, f))"

$n6Output = @()
Push-Location $backendDir
try {
    $prevPref = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    $n6Output = & $PythonExe $managePy shell -c $pyN6 2>&1
    $ErrorActionPreference = $prevPref
} finally {
    Pop-Location
}

$n6Lines = @($n6Output | ForEach-Object { "$_" })
foreach ($line in $n6Lines) {
    if ($line -like "N6_TABLE|*") {
        $parts = $line.Split("|")
        $tName = $parts[1]
        $total = [int]$parts[2]
        $hashed = [int]$parts[3]
        $plain = [int]$parts[4]
        if ($total -eq 0) {
            Add-Check -Id "N6-$tName" -Status "INFO" -Detail "total=0" -Label "$tName table is empty"
        } elseif ($hashed -eq $total -and $plain -eq 0) {
            Add-Check -Id "N6-$tName" -Status "PASS" -Detail "total=$total hashed=$hashed plain=$plain" -Label "$tName passwords use pbkdf2_sha256"
        } else {
            Add-Check -Id "N6-$tName" -Status "FAIL" -Detail "total=$total hashed=$hashed plain=$plain" -Label "$tName has unhashed or non-PBKDF2 passwords"
        }
    } elseif ($line -like "N6_HASHER|*") {
        $parts = $line.Split("|")
        $isPbkdf2 = ($parts[1] -eq "True")
        Add-Check -Id "N6-Hasher" -Status $(if ($isPbkdf2) { "PASS" } else { "FAIL" }) -Detail $parts[2] -Label "First password hasher is PBKDF2"
    }
}

# ---------------------------------------------------------------------------
# N7: Git secrets & environment config (SDD 3.5)
# ---------------------------------------------------------------------------
$trackedFiles = & git -C $ProjectRoot ls-files 2>&1
$trackedMatches = @($trackedFiles | Where-Object { Test-ForbiddenGitPath "$_" })
if ($trackedMatches.Count -eq 0) {
    Add-Check -Id "N7a" -Status "PASS" -Detail "0 matches" -Label "No secret or build files tracked in git ls-files"
} else {
    Add-Check -Id "N7a" -Status "FAIL" -Detail ($trackedMatches -join ", ") -Label "Forbidden files tracked in git"
}

$historyFiles = & git -C $ProjectRoot log --all --name-only --pretty=format: 2>&1
$historyMatches = @($historyFiles | Sort-Object -Unique | Where-Object { Test-ForbiddenGitPath "$_" })
if ($historyMatches.Count -eq 0) {
    Add-Check -Id "N7b" -Status "PASS" -Detail "0 matches" -Label "No secret or build files in git history"
} else {
    $namesOnly = ($historyMatches | ForEach-Object { Split-Path -Leaf "$_" }) -join ", "
    Add-Check -Id "N7b" -Status "FAIL" -Detail "$namesOnly - needs history clean-up" -Label "Forbidden file names found in git history"
}

$ignoreTargets = @(
    ".env",
    "web/backend-service/.env",
    "venv/",
    "web/backend-service/venv/",
    "db.sqlite3",
    "node_modules/",
    "dist/",
    "logs/audit.log",
    "web/backend-service/logs/audit.log"
)
$notIgnored = New-Object System.Collections.Generic.List[string]
foreach ($target in $ignoreTargets) {
    & git -C $ProjectRoot check-ignore -q $target 2>$null
    if ($LASTEXITCODE -ne 0) {
        $notIgnored.Add($target)
    }
}
if ($notIgnored.Count -eq 0) {
    Add-Check -Id "N7c" -Status "PASS" -Detail "$($ignoreTargets.Count) paths ignored" -Label "git check-ignore covers .env, venv, db.sqlite3, node_modules, dist, audit.log"
} else {
    Add-Check -Id "N7c" -Status "FAIL" -Detail ("not ignored: " + ($notIgnored -join ", ")) -Label "Missing .gitignore rules"
}

$settingsLines = Get-Content -Path $settingsPath
$secretLine = 0; $secretEnv = $false
$dbUserLine = 0; $dbUserEnv = $false
$dbPassLine = 0; $dbPassEnv = $false

for ($idx = 0; $idx -lt $settingsLines.Count; $idx++) {
    $ln = $idx + 1
    $text = $settingsLines[$idx]
    if ($text -match '^\s*SECRET_KEY\s*=') {
        $secretLine = $ln
        $secretEnv = ($text -match '(os\.environ|os\.getenv|environ|env\()')
    }
    if ($text -match '^\s*"USER"\s*:') {
        $dbUserLine = $ln
        $dbUserEnv = ($text -match '(os\.environ|os\.getenv|environ|env\()')
    }
    if ($text -match '^\s*"PASSWORD"\s*:') {
        $dbPassLine = $ln
        $dbPassEnv = ($text -match '(os\.environ|os\.getenv|environ|env\()')
    }
}

$n7dOk = ($secretLine -gt 0 -and $secretEnv -and $dbUserLine -gt 0 -and $dbUserEnv -and $dbPassLine -gt 0 -and $dbPassEnv)
Add-Check -Id "N7d" -Status $(if ($n7dOk) { "PASS" } else { "FAIL" }) -Detail "lines: SECRET_KEY=$secretLine USER=$dbUserLine PASSWORD=$dbPassLine" -Label "SECRET_KEY, DB user, DB password read from env vars"

# ---------------------------------------------------------------------------
# N8: Django deploy check (information only for security settings card)
# ---------------------------------------------------------------------------
$deployOut = @()
Push-Location $backendDir
try {
    $prevPref = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    $deployOut = & $PythonExe $managePy check --deploy 2>&1
    $ErrorActionPreference = $prevPref
} finally {
    Pop-Location
}

$warnIds = New-Object System.Collections.Generic.List[string]
foreach ($line in $deployOut) {
    $s = "$line"
    if ($s -match '\?\:\s*\(([a-zA-Z0-9_]+\.W\d+)\)') {
        $warnIds.Add($Matches[1])
    }
}
Add-Check -Id "N8-Count" -Status "INFO" -Detail "$($warnIds.Count) warnings" -Label "Django check --deploy to-do list for security settings card"
foreach ($wId in $warnIds) {
    Add-Check -Id "N8-$wId" -Status "INFO" -Detail $wId -Label (Get-SecurityWarningSummary -WarnId $wId)
}

$pyN8 = "from django.conf import settings; print('N8_VAL|DEBUG|{0}'.format(bool(getattr(settings, 'DEBUG', False)))); print('N8_VAL|SECURE_SSL_REDIRECT|{0}'.format(bool(getattr(settings, 'SECURE_SSL_REDIRECT', False)))); print('N8_VAL|SECURE_HSTS_SECONDS|{0}'.format(int(getattr(settings, 'SECURE_HSTS_SECONDS', 0) or 0))); print('N8_VAL|SESSION_COOKIE_SECURE|{0}'.format(bool(getattr(settings, 'SESSION_COOKIE_SECURE', False)))); print('N8_VAL|CSRF_COOKIE_SECURE|{0}'.format(bool(getattr(settings, 'CSRF_COOKIE_SECURE', False)))); print('N8_VAL|corsheaders_installed|{0}'.format('corsheaders' in getattr(settings, 'INSTALLED_APPS', []))); print('N8_VAL|CSP_configured|{0}'.format(bool(any('csp' in x.lower() for x in getattr(settings, 'MIDDLEWARE', [])) or hasattr(settings, 'CONTENT_SECURITY_POLICY') or any(k.startswith('CSP_') for k in dir(settings)))))"

$n8ValOut = @()
Push-Location $backendDir
try {
    $prevPref = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    $n8ValOut = & $PythonExe $managePy shell -c $pyN8 2>&1
    $ErrorActionPreference = $prevPref
} finally {
    Pop-Location
}
foreach ($line in $n8ValOut) {
    $s = "$line"
    if ($s -like "N8_VAL|*") {
        $parts = $s.Split("|")
        Add-Check -Id "N8-$($parts[1])" -Status "INFO" -Detail $parts[2] -Label "Security settings card current value"
    }
}

# ---------------------------------------------------------------------------
# Summary table
# ---------------------------------------------------------------------------
$results | Format-Table -AutoSize

$passCount = @($results | Where-Object { $_.Result -eq "PASS" }).Count
$failCount = @($results | Where-Object { $_.Result -eq "FAIL" }).Count
$infoCount = @($results | Where-Object { $_.Result -eq "INFO" }).Count

Write-Output "$passCount passed, $failCount failed, $infoCount info"

if ($failCount -gt 0) {
    exit 1
}
exit 0
