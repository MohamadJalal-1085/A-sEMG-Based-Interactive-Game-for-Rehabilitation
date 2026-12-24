param(
    [string]$BaseUrl = "http://127.0.0.1:8000",
    [Parameter(Mandatory = $true)]
    [string]$PhysioUsername,
    [Parameter(Mandatory = $true)]
    [string]$PatientUsername,
    [Parameter(Mandatory = $true)]
    [int]$PatientId,
    [Parameter(Mandatory = $true)]
    [string]$LockoutUsername,
    [string]$Password = "123123"
)

$ErrorActionPreference = "Stop"
$BaseUrl = $BaseUrl.TrimEnd("/")

function Invoke-Api {
    param(
        [string]$Method,
        [string]$Path,
        [string]$Token = "",
        [object]$Body = $null
    )

    $headers = @{}
    if ($Token) {
        $headers["Authorization"] = "Bearer $Token"
    }

    $params = @{
        Uri             = "$BaseUrl$Path"
        Method          = $Method
        Headers         = $headers
        UseBasicParsing = $true
    }

    if ($null -ne $Body) {
        $params["ContentType"] = "application/json"
        $params["Body"] = ($Body | ConvertTo-Json -Compress)
    }

    $sw = [System.Diagnostics.Stopwatch]::StartNew()
    try {
        $resp = Invoke-WebRequest @params
        $sw.Stop()
        $json = $null
        if ($resp.Content) {
            try { $json = $resp.Content | ConvertFrom-Json } catch {}
        }
        return [PSCustomObject]@{
            StatusCode = [int]$resp.StatusCode
            Content    = $resp.Content
            Json       = $json
            Headers    = $resp.Headers
            ElapsedMs  = $sw.ElapsedMilliseconds
        }
    }
    catch [System.Net.WebException] {
        $sw.Stop()
        $errResp = $_.Exception.Response
        if ($null -eq $errResp) {
            return [PSCustomObject]@{
                StatusCode = 0
                Content    = $_.Exception.Message
                Json       = $null
                Headers    = $null
                ElapsedMs  = $sw.ElapsedMilliseconds
            }
        }
        $code = [int]$errResp.StatusCode
        $content = ""
        try {
            $stream = $errResp.GetResponseStream()
            if ($stream) {
                $reader = New-Object System.IO.StreamReader($stream)
                $content = $reader.ReadToEnd()
                $reader.Close()
            }
        } catch {}
        $json = $null
        if ($content) {
            try { $json = $content | ConvertFrom-Json } catch {}
        }
        return [PSCustomObject]@{
            StatusCode = $code
            Content    = $content
            Json       = $json
            Headers    = $errResp.Headers
            ElapsedMs  = $sw.ElapsedMilliseconds
        }
    }
}

function Decode-JwtPayload {
    param([string]$Jwt)
    $parts = $Jwt.Split(".")
    if ($parts.Length -lt 2) { return $null }
    $b64 = $parts[1].Replace("-", "+").Replace("_", "/")
    switch ($b64.Length % 4) {
        2 { $b64 += "==" }
        3 { $b64 += "=" }
    }
    $bytes = [System.Convert]::FromBase64String($b64)
    $jsonStr = [System.Text.Encoding]::UTF8.GetString($bytes)
    return ($jsonStr | ConvertFrom-Json)
}

function Test-NoServerLeak {
    param([string]$BodyText)
    if (-not $BodyText) { return $true }
    return -not ($BodyText -match "(?i)(Traceback|SQL|syntax error|psycopg|django\.db)")
}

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

# Log in once as patient and once as physiotherapist (reused across N1, N4, N5)
$patientLogin = Invoke-Api -Method "POST" -Path "/api/auth/login/" -Body @{
    username = $PatientUsername
    password = $Password
    role     = "patient"
}
$patientToken = ""
if ($patientLogin.StatusCode -eq 200 -and $patientLogin.Json -and $patientLogin.Json.access) {
    $patientToken = [string]$patientLogin.Json.access
}

$physioLogin = Invoke-Api -Method "POST" -Path "/api/auth/login/" -Body @{
    username = $PhysioUsername
    password = $Password
    role     = "physiotherapist"
}
$physioToken = ""
if ($physioLogin.StatusCode -eq 200 -and $physioLogin.Json -and $physioLogin.Json.access) {
    $physioToken = [string]$physioLogin.Json.access
}

# ---------------------------------------------------------------------------
# N1: Performance (RAD 3.3)
# ---------------------------------------------------------------------------
$uploadTimes = New-Object System.Collections.Generic.List[long]
$allUploadsOk = [bool]$patientToken
for ($i = 1; $i -le 10; $i++) {
    $resp = Invoke-Api -Method "POST" -Path "/api/sessions/" -Token $patientToken -Body @{
        session_id       = [guid]::NewGuid().ToString()
        date_time        = [DateTime]::UtcNow.ToString("o")
        duration_seconds = 180
        score            = 75
        peak_force       = 0.65
        status           = "completed"
    }
    $uploadTimes.Add([long]$resp.ElapsedMs)
    if ($resp.StatusCode -ne 201 -or $resp.ElapsedMs -ge 5000) {
        $allUploadsOk = $false
    }
}
$minMs = ($uploadTimes | Measure-Object -Minimum).Minimum
$maxMs = ($uploadTimes | Measure-Object -Maximum).Maximum
$avgMs = [math]::Round(($uploadTimes | Measure-Object -Average).Average, 1)
Add-Check -Id "N1a" -Status $(if ($allUploadsOk) { "PASS" } else { "FAIL" }) -Detail "min=${minMs}ms avg=${avgMs}ms max=${maxMs}ms" -Label "10 uploads under 5000 ms"

$gOwn = Invoke-Api -Method "GET" -Path "/api/sessions/" -Token $patientToken
Add-Check -Id "N1b" -Status $(if ($gOwn.StatusCode -eq 200 -and $gOwn.ElapsedMs -lt 3000) { "PASS" } else { "FAIL" }) -Detail "$($gOwn.StatusCode) in $($gOwn.ElapsedMs)ms" -Label "GET /api/sessions/ under 3000 ms (API only)"

$gHist = Invoke-Api -Method "GET" -Path "/api/patients/$PatientId/sessions/" -Token $physioToken
Add-Check -Id "N1c" -Status $(if ($gHist.StatusCode -eq 200 -and $gHist.ElapsedMs -lt 3000) { "PASS" } else { "FAIL" }) -Detail "$($gHist.StatusCode) in $($gHist.ElapsedMs)ms" -Label "GET /api/patients/<id>/sessions/ under 3000 ms (API only)"

$gList = Invoke-Api -Method "GET" -Path "/api/patients/" -Token $physioToken
Add-Check -Id "N1d" -Status $(if ($gList.StatusCode -eq 200 -and $gList.ElapsedMs -lt 3000) { "PASS" } else { "FAIL" }) -Detail "$($gList.StatusCode) in $($gList.ElapsedMs)ms" -Label "GET /api/patients/ under 3000 ms (API only)"

# ---------------------------------------------------------------------------
# N3: Generic login error (SDD 3.5)
# ---------------------------------------------------------------------------
$fakeUser = "nonexistent_" + [guid]::NewGuid().ToString("N").Substring(0, 8)
$errUnknown = Invoke-Api -Method "POST" -Path "/api/auth/login/" -Body @{
    username = $fakeUser
    password = "wrong_password_1"
    role     = "patient"
}
$errWrongPass = Invoke-Api -Method "POST" -Path "/api/auth/login/" -Body @{
    username = $PatientUsername
    password = "wrong_password_1"
    role     = "patient"
}
$n3Pass = ($errUnknown.StatusCode -eq 401) -and ($errUnknown.StatusCode -eq $errWrongPass.StatusCode) -and ($errUnknown.Content -eq $errWrongPass.Content)
Add-Check -Id "N3" -Status $(if ($n3Pass) { "PASS" } else { "FAIL" }) -Detail "$($errUnknown.StatusCode) vs $($errWrongPass.StatusCode)" -Label "Identical status and message for unknown user vs wrong password"

# ---------------------------------------------------------------------------
# N4: Token lifetime and cookie flags (SDD 3.5)
# ---------------------------------------------------------------------------
$ttlPass = $false
$ttlDetail = "no token"
if ($physioToken) {
    $payload = Decode-JwtPayload -Jwt $physioToken
    if ($payload -and $null -ne $payload.exp -and $null -ne $payload.iat) {
        $ttl = [long]$payload.exp - [long]$payload.iat
        $ttlDetail = "${ttl}s"
        $ttlPass = ($ttl -eq 900)
    }
}
Add-Check -Id "N4a" -Status $(if ($ttlPass) { "PASS" } else { "FAIL" }) -Detail $ttlDetail -Label "Physio access token exp - iat equals 900s (15 min)"

$setCookie = ""
if ($physioLogin.Headers -and $physioLogin.Headers["Set-Cookie"]) {
    $setCookie = ($physioLogin.Headers["Set-Cookie"] -join "; ")
}
$cookieOk = ($setCookie -match "(?i)HttpOnly") -and ($setCookie -match "(?i)SameSite=")
Add-Check -Id "N4b" -Status $(if ($cookieOk) { "PASS" } else { "FAIL" }) -Detail "HttpOnly+SameSite" -Label "Physio refresh cookie has HttpOnly and SameSite"
Add-Check -Id "N4c" -Status "INFO" -Detail "HTTP dev" -Label "Secure needs HTTPS; check after deployment"

$patientCookie = ""
if ($patientLogin.Headers -and $patientLogin.Headers["Set-Cookie"]) {
    $patientCookie = [string]$patientLogin.Headers["Set-Cookie"]
}
$patientHasBodyRefresh = ($null -ne $patientLogin.Json) -and ([bool]$patientLogin.Json.refresh) -and (-not $patientCookie)
Add-Check -Id "N4d" -Status "INFO" -Detail $(if ($patientHasBodyRefresh) { "JSON body, no cookie" } else { "unexpected" }) -Label "Patient refresh token in JSON body without cookie (by design)"

# ---------------------------------------------------------------------------
# N5: SQL injection and bad input (SDD threat table)
# ---------------------------------------------------------------------------
$sqliCases = @(
    @{ Id = "N5a"; Method = "POST"; Path = "/api/auth/login/"; Token = ""; Body = @{ username = "' OR '1'='1"; password = "x"; role = "patient" }; Allowed = @(400, 401, 429); Label = "SQLi username OR 1=1" },
    @{ Id = "N5b"; Method = "POST"; Path = "/api/auth/login/"; Token = ""; Body = @{ username = "admin'--"; password = "x"; role = "physiotherapist" }; Allowed = @(400, 401, 429); Label = "SQLi username comment" },
    @{ Id = "N5c"; Method = "GET"; Path = "/api/patients/$PatientId/sessions/?from=" + [uri]::EscapeDataString("2026-01-01' OR '1'='1"); Token = $physioToken; Body = $null; Allowed = @(400); Label = "SQLi in from date query" },
    @{ Id = "N5d"; Method = "GET"; Path = "/api/patients/1%20OR%201=1/sessions/"; Token = $physioToken; Body = $null; Allowed = @(404); Label = "SQLi in patient_id path" },
    @{ Id = "N5e"; Method = "POST"; Path = "/api/sessions/"; Token = $patientToken; Body = @{ session_id = "'; DROP TABLE data_access_session;--"; date_time = [DateTime]::UtcNow.ToString("o"); duration_seconds = 60; score = 10; peak_force = 0.5; status = "completed" }; Allowed = @(400); Label = "SQLi in session_id body" },
    @{ Id = "N5f"; Method = "GET"; Path = "/api/sessions/?limit=" + [uri]::EscapeDataString("1;SELECT 1"); Token = $patientToken; Body = $null; Allowed = @(400); Label = "SQLi in limit query" }
)

foreach ($case in $sqliCases) {
    $resp = Invoke-Api -Method $case.Method -Path $case.Path -Token $case.Token -Body $case.Body
    $ok = ($case.Allowed -contains $resp.StatusCode) -and (Test-NoServerLeak -BodyText $resp.Content)
    Add-Check -Id $case.Id -Status $(if ($ok) { "PASS" } else { "FAIL" }) -Detail "$($resp.StatusCode)" -Label $case.Label
}

$n5Verify = Invoke-Api -Method "GET" -Path "/api/sessions/" -Token $patientToken
Add-Check -Id "N5g" -Status $(if ($n5Verify.StatusCode -eq 200) { "PASS" } else { "FAIL" }) -Detail "$($n5Verify.StatusCode)" -Label "GET /api/sessions/ still returns 200 after N5"

# ---------------------------------------------------------------------------
# N2: Lockout (SDD 3.5) - Run LAST
# ---------------------------------------------------------------------------
Write-Warning "This check locks the user $LockoutUsername for 15 minutes"
$lockCodes = New-Object System.Collections.Generic.List[int]
for ($attempt = 1; $attempt -le 5; $attempt++) {
    $rLock = Invoke-Api -Method "POST" -Path "/api/auth/login/" -Body @{
        username = $LockoutUsername
        password = "wrong_lockout_password"
        role     = "patient"
    }
    $lockCodes.Add($rLock.StatusCode)
}
$rSixth = Invoke-Api -Method "POST" -Path "/api/auth/login/" -Body @{
    username = $LockoutUsername
    password = "wrong_lockout_password"
    role     = "patient"
}
$lockCodes.Add($rSixth.StatusCode)

$rSeventh = Invoke-Api -Method "POST" -Path "/api/auth/login/" -Body @{
    username = $LockoutUsername
    password = $Password
    role     = "patient"
}
$lockCodes.Add($rSeventh.StatusCode)

$expectedLock = "401,401,401,401,401,429,429"
$actualLock = ($lockCodes -join ",")
Add-Check -Id "N2" -Status $(if ($actualLock -eq $expectedLock) { "PASS" } else { "FAIL" }) -Detail $actualLock -Label "5 wrong logins -> 401, 6th and 7th (correct pass) -> 429"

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
