# Daily job (Windows Task Scheduler, hourly 07:00-23:00): fetch -> report -> push to GitHub Pages.
# The DGPA site blocks overseas IPs, so this must run on a local (Taiwan) machine.
# Skips quickly if today's report was already produced and pushed (marker: run_daily.last).
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$py = 'C:\Users\fenad\AppData\Local\Python\pythoncore-3.14-64\python.exe'
$log = Join-Path $PSScriptRoot 'run_daily.log'
$marker = Join-Path $PSScriptRoot 'run_daily.last'
$today = Get-Date -Format 'yyyy-MM-dd'
if ((Test-Path $marker) -and ((Get-Content $marker -Raw).Trim() -eq $today)) { exit 0 }

"=== $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" | Out-File $log -Append -Encoding utf8
try {
    git pull --quiet --rebase 2>&1 | Out-File $log -Append -Encoding utf8
    & $py run.py 2>&1 | Out-File $log -Append -Encoding utf8
    if ($LASTEXITCODE -ne 0) { throw "run.py failed ($LASTEXITCODE)" }
    git add docs data
    git diff --cached --quiet
    if ($LASTEXITCODE -ne 0) { git commit --quiet -m "daily report $today" }
    git push --quiet 2>&1 | Out-File $log -Append -Encoding utf8   # also pushes a commit left by an earlier failed push
    if ($LASTEXITCODE -ne 0) { throw "git push failed ($LASTEXITCODE)" }
    Set-Content -Path $marker -Value $today -Encoding ascii
    "OK" | Out-File $log -Append -Encoding utf8
} catch {
    "ERROR: $_" | Out-File $log -Append -Encoding utf8
    exit 1
}
