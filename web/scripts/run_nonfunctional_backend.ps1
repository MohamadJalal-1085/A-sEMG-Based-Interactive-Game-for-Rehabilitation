param(
    [Parameter(Mandatory = $true)][string]$PhysioUsername,
    [Parameter(Mandatory = $true)][string]$PatientUsername,
    [Parameter(Mandatory = $true)][int]$PatientId,
    [Parameter(Mandatory = $true)][string]$LockoutUsername
)

$scriptDir = $PSScriptRoot
$script:totalPassed = 0
$script:totalFailed = 0
$anyFail = $false

Write-Output "WARNING: the lockout check locks the user $LockoutUsername for 15 minutes."
Write-Output "To unlock afterwards, run this in web\backend-service with the venv on:"
Write-Output "  @'"
Write-Output "  from data_access.models import Patient"
Write-Output "  p = Patient.objects.get(username=`"$LockoutUsername`")"
Write-Output "  p.failed_attempts = 0"
Write-Output "  p.locked_until = None"
Write-Output "  p.save()"
Write-Output "  print(`"unlocked`")"
Write-Output "  '@ | python manage.py shell"
Write-Output ""

function Read-Totals {
    param([string]$Text)
    if ($Text -match '(\d+) passed, (\d+) failed') {
        $script:totalPassed += [int]$Matches[1]
        $script:totalFailed += [int]$Matches[2]
    }
}

Write-Output "===== PART 1: HTTP checks (speed, lockout, tokens, attack inputs) ====="
$out1 = (& "$scriptDir\test_nonfunctional_backend.ps1" `
    -PhysioUsername $PhysioUsername `
    -PatientUsername $PatientUsername `
    -PatientId $PatientId `
    -LockoutUsername $LockoutUsername | Out-String)
if ($LASTEXITCODE -ne 0) { $anyFail = $true }
Write-Output $out1
Read-Totals -Text $out1

Write-Output "===== PART 2: database and Git checks (hashing, secrets) ====="
$out2 = (& "$scriptDir\test_nonfunctional_db_git.ps1" | Out-String)
if ($LASTEXITCODE -ne 0) { $anyFail = $true }
Write-Output $out2
Read-Totals -Text $out2

Write-Output "TOTAL: $($script:totalPassed) passed, $($script:totalFailed) failed"
if ($anyFail -or $script:totalFailed -gt 0) { exit 1 }
exit 0