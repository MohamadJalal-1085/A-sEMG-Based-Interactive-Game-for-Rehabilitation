param(
    [string]$BaseUrl = "http://127.0.0.1:8000",
    [Parameter(Mandatory = $true)]
    [string]$PhysioUsername,
    [Parameter(Mandatory = $true)]
    [string]$PatientUsername,
    [Parameter(Mandatory = $true)]
    [int]$PatientId,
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

    try {
        $resp = Invoke-WebRequest @params
        $json = $null
        if ($resp.Content) {
            try { $json = $resp.Content | ConvertFrom-Json } catch {}
        }
        return [PSCustomObject]@{
            StatusCode = [int]$resp.StatusCode
            Content    = $resp.Content
            Json       = $json
        }
    }
    catch [System.Net.WebException] {
        $errResp = $_.Exception.Response
        if ($null -eq $errResp) {
            return [PSCustomObject]@{
                StatusCode = 0
                Content    = $_.Exception.Message
                Json       = $null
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
        }
    }
}

$results = New-Object System.Collections.Generic.List[object]

function Add-Result {
    param(
        [int]$Number,
        [string]$Label,
        [bool]$Passed,
        [string]$StatusText
    )
    $results.Add([PSCustomObject]@{
        Check  = $Number
        Result = $(if ($Passed) { "PASS" } else { "FAIL" })
        Status = $StatusText
        Label  = $Label
    })
}

# Shared test data for this run
$guidStep3 = [guid]::NewGuid().ToString()
$guidStep6 = [guid]::NewGuid().ToString()
$guidStep12 = [guid]::NewGuid().ToString()
$originalScore = 85
$nowUtc = [DateTime]::UtcNow.ToString("o")

try {
    $tz = [System.TimeZoneInfo]::FindSystemTimeZoneById("Turkey Standard Time")
    $todayIstanbul = [System.TimeZoneInfo]::ConvertTimeFromUtc([DateTime]::UtcNow, $tz).ToString("yyyy-MM-dd")
} catch {
    $todayIstanbul = [DateTime]::UtcNow.AddHours(3).ToString("yyyy-MM-dd")
}

$patientToken = ""
$physioToken = ""

# 1. Patient login works
$r1 = Invoke-Api -Method "POST" -Path "/api/auth/login/" -Body @{
    username = $PatientUsername
    password = $Password
    role     = "patient"
}
if ($r1.StatusCode -eq 200 -and $r1.Json -and $r1.Json.access) {
    $patientToken = [string]$r1.Json.access
}
Add-Result -Number 1 -Label "Patient login" -Passed ($r1.StatusCode -eq 200 -and [bool]$patientToken) -StatusText "$($r1.StatusCode)"

# 2. Physiotherapist login works
$r2 = Invoke-Api -Method "POST" -Path "/api/auth/login/" -Body @{
    username = $PhysioUsername
    password = $Password
    role     = "physiotherapist"
}
if ($r2.StatusCode -eq 200 -and $r2.Json -and $r2.Json.access) {
    $physioToken = [string]$r2.Json.access
}
Add-Result -Number 2 -Label "Physiotherapist login" -Passed ($r2.StatusCode -eq 200 -and [bool]$physioToken) -StatusText "$($r2.StatusCode)"

# 3. POST /api/sessions/ with patient token and valid completed session -> 201
$bodyStep3 = @{
    session_id       = $guidStep3
    date_time        = $nowUtc
    duration_seconds = 300
    score            = $originalScore
    peak_force       = 0.75
    status           = "completed"
}
$r3 = Invoke-Api -Method "POST" -Path "/api/sessions/" -Token $patientToken -Body $bodyStep3
Add-Result -Number 3 -Label "Upload completed session" -Passed ($r3.StatusCode -eq 201) -StatusText "$($r3.StatusCode)"

# 4. Same body again -> 200
$r4 = Invoke-Api -Method "POST" -Path "/api/sessions/" -Token $patientToken -Body $bodyStep3
Add-Result -Number 4 -Label "Repeat same body" -Passed ($r4.StatusCode -eq 200) -StatusText "$($r4.StatusCode)"

# 5. Same session_id with different score and peak_force -> 200 and original score preserved
$bodyStep5 = @{
    session_id       = $guidStep3
    date_time        = $nowUtc
    duration_seconds = 300
    score            = 12
    peak_force       = 0.15
    status           = "completed"
}
$r5 = Invoke-Api -Method "POST" -Path "/api/sessions/" -Token $patientToken -Body $bodyStep5
$r5Ok = ($r5.StatusCode -eq 200) -and ($null -ne $r5.Json) -and ([int]$r5.Json.score -eq $originalScore)
Add-Result -Number 5 -Label "Repeat different metrics keeps original score" -Passed $r5Ok -StatusText "$($r5.StatusCode)"

# 6. Upload with status stopped_early and a new GUID -> 201
$r6 = Invoke-Api -Method "POST" -Path "/api/sessions/" -Token $patientToken -Body @{
    session_id       = $guidStep6
    date_time        = [DateTime]::UtcNow.ToString("o")
    duration_seconds = 120
    score            = 40
    peak_force       = 0.5
    status           = "stopped_early"
}
Add-Result -Number 6 -Label "Upload stopped_early session" -Passed ($r6.StatusCode -eq 201) -StatusText "$($r6.StatusCode)"

# 7. peak_force 1.5 -> 400
$r7 = Invoke-Api -Method "POST" -Path "/api/sessions/" -Token $patientToken -Body @{
    session_id       = [guid]::NewGuid().ToString()
    date_time        = [DateTime]::UtcNow.ToString("o")
    duration_seconds = 120
    score            = 50
    peak_force       = 1.5
    status           = "completed"
}
Add-Result -Number 7 -Label "Reject peak_force 1.5" -Passed ($r7.StatusCode -eq 400) -StatusText "$($r7.StatusCode)"

# 8. status in_progress -> 400
$r8 = Invoke-Api -Method "POST" -Path "/api/sessions/" -Token $patientToken -Body @{
    session_id       = [guid]::NewGuid().ToString()
    date_time        = [DateTime]::UtcNow.ToString("o")
    duration_seconds = 120
    score            = 50
    peak_force       = 0.5
    status           = "in_progress"
}
Add-Result -Number 8 -Label "Reject status in_progress" -Passed ($r8.StatusCode -eq 400) -StatusText "$($r8.StatusCode)"

# 9. session_id not-a-guid -> 400
$r9 = Invoke-Api -Method "POST" -Path "/api/sessions/" -Token $patientToken -Body @{
    session_id       = "not-a-guid"
    date_time        = [DateTime]::UtcNow.ToString("o")
    duration_seconds = 120
    score            = 50
    peak_force       = 0.5
    status           = "completed"
}
Add-Result -Number 9 -Label "Reject non-GUID session_id" -Passed ($r9.StatusCode -eq 400) -StatusText "$($r9.StatusCode)"

# 10. No token -> 401
$r10 = Invoke-Api -Method "POST" -Path "/api/sessions/" -Body $bodyStep3
Add-Result -Number 10 -Label "Reject missing token" -Passed ($r10.StatusCode -eq 401) -StatusText "$($r10.StatusCode)"

# 11. Physiotherapist token on POST /api/sessions/ -> 403
$r11 = Invoke-Api -Method "POST" -Path "/api/sessions/" -Token $physioToken -Body @{
    session_id       = [guid]::NewGuid().ToString()
    date_time        = [DateTime]::UtcNow.ToString("o")
    duration_seconds = 120
    score            = 50
    peak_force       = 0.5
    status           = "completed"
}
Add-Result -Number 11 -Label "Reject physio token on upload" -Passed ($r11.StatusCode -eq 403) -StatusText "$($r11.StatusCode)"

# 12. Fake patient_id in body -> still 201 and belongs to token patient
$r12 = Invoke-Api -Method "POST" -Path "/api/sessions/" -Token $patientToken -Body @{
    patient_id       = ($PatientId + 9999)
    session_id       = $guidStep12
    date_time        = [DateTime]::UtcNow.ToString("o")
    duration_seconds = 200
    score            = 70
    peak_force       = 0.65
    status           = "completed"
}
$r12Hist = Invoke-Api -Method "GET" -Path "/api/sessions/" -Token $patientToken
$r12InHist = $false
if ($r12Hist.StatusCode -eq 200 -and $r12Hist.Json -and $r12Hist.Json.sessions) {
    $r12InHist = @($r12Hist.Json.sessions | Where-Object { $_.session_id -eq $guidStep12 }).Count -eq 1
}
Add-Result -Number 12 -Label "Ignore body patient_id and bind to token patient" -Passed ($r12.StatusCode -eq 201 -and $r12InHist) -StatusText "$($r12.StatusCode)/$($r12Hist.StatusCode)"

# 13. GET /api/sessions/ with patient token -> 200 and contains step 3 GUID
$r13 = Invoke-Api -Method "GET" -Path "/api/sessions/" -Token $patientToken
$r13Found = $false
if ($r13.StatusCode -eq 200 -and $r13.Json -and $r13.Json.sessions) {
    $r13Found = @($r13.Json.sessions | Where-Object { $_.session_id -eq $guidStep3 }).Count -eq 1
}
Add-Result -Number 13 -Label "Patient own history contains uploaded GUID" -Passed ($r13.StatusCode -eq 200 -and $r13Found) -StatusText "$($r13.StatusCode)"

# 14. GET /api/sessions/ with physiotherapist token -> 403
$r14 = Invoke-Api -Method "GET" -Path "/api/sessions/" -Token $physioToken
Add-Result -Number 14 -Label "Reject physio token on GET /api/sessions/" -Passed ($r14.StatusCode -eq 403) -StatusText "$($r14.StatusCode)"

# 15. GET /api/patients/<PatientId>/sessions/ with physiotherapist token -> 200 and contains step 3 GUID
$r15 = Invoke-Api -Method "GET" -Path "/api/patients/$PatientId/sessions/" -Token $physioToken
$r15Found = $false
if ($r15.StatusCode -eq 200 -and $r15.Json -and $r15.Json.sessions) {
    $r15Found = @($r15.Json.sessions | Where-Object { $_.session_id -eq $guidStep3 }).Count -eq 1
}
Add-Result -Number 15 -Label "Physio patient history contains uploaded GUID" -Passed ($r15.StatusCode -eq 200 -and $r15Found) -StatusText "$($r15.StatusCode)"

# 16. Date filter: today..today contains GUID; 2000-01-01..2000-01-02 returns empty list
$r16a = Invoke-Api -Method "GET" -Path "/api/patients/$PatientId/sessions/?from=$todayIstanbul&to=$todayIstanbul" -Token $physioToken
$r16b = Invoke-Api -Method "GET" -Path "/api/patients/$PatientId/sessions/?from=2000-01-01&to=2000-01-02" -Token $physioToken
$r16aFound = $false
if ($r16a.StatusCode -eq 200 -and $r16a.Json -and $r16a.Json.sessions) {
    $r16aFound = @($r16a.Json.sessions | Where-Object { $_.session_id -eq $guidStep3 }).Count -eq 1
}
$r16bEmpty = ($r16b.StatusCode -eq 200) -and ($null -ne $r16b.Json) -and (@($r16b.Json.sessions).Count -eq 0)
Add-Result -Number 16 -Label "Istanbul date filter today vs 2000-01-01..2000-01-02" -Passed ($r16aFound -and $r16bEmpty) -StatusText "$($r16a.StatusCode)/$($r16b.StatusCode)"

# 17. from later than to -> 400
$r17 = Invoke-Api -Method "GET" -Path "/api/patients/$PatientId/sessions/?from=2026-12-10&to=2026-12-01" -Token $physioToken
Add-Result -Number 17 -Label "Reject from later than to" -Passed ($r17.StatusCode -eq 400) -StatusText "$($r17.StatusCode)"

# 18. 999999 and abc -> the SAME 404
$r18a = Invoke-Api -Method "GET" -Path "/api/patients/999999/sessions/" -Token $physioToken
$r18b = Invoke-Api -Method "GET" -Path "/api/patients/abc/sessions/" -Token $physioToken
$r18Same = ($r18a.StatusCode -eq 404) -and ($r18b.StatusCode -eq 404) -and ($r18a.Content -eq $r18b.Content)
Add-Result -Number 18 -Label "Uniform 404 for missing and non-numeric IDs" -Passed $r18Same -StatusText "$($r18a.StatusCode)/$($r18b.StatusCode)"

# 19. Patient token on GET /api/patients/<PatientId>/sessions/ -> 403
$r19 = Invoke-Api -Method "GET" -Path "/api/patients/$PatientId/sessions/" -Token $patientToken
Add-Result -Number 19 -Label "Reject patient token on dashboard history" -Passed ($r19.StatusCode -eq 403) -StatusText "$($r19.StatusCode)"

# 20. PUT, PATCH and DELETE on /api/sessions/ -> 405
$r20Put = Invoke-Api -Method "PUT" -Path "/api/sessions/" -Token $patientToken -Body $bodyStep3
$r20Patch = Invoke-Api -Method "PATCH" -Path "/api/sessions/" -Token $patientToken -Body $bodyStep3
$r20Delete = Invoke-Api -Method "DELETE" -Path "/api/sessions/" -Token $patientToken
$r20Ok = ($r20Put.StatusCode -eq 405) -and ($r20Patch.StatusCode -eq 405) -and ($r20Delete.StatusCode -eq 405)
Add-Result -Number 20 -Label "Reject PUT, PATCH, DELETE on /api/sessions/" -Passed $r20Ok -StatusText "$($r20Put.StatusCode)/$($r20Patch.StatusCode)/$($r20Delete.StatusCode)"

$results | Format-Table -AutoSize

$passedCount = @($results | Where-Object { $_.Result -eq "PASS" }).Count
Write-Output "$passedCount of 20 passed"

if ($passedCount -ne 20) {
    exit 1
}
exit 0
