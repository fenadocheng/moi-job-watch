# Daily job (Windows Task Scheduler): fetch -> report -> push to GitHub Pages.
# The DGPA site blocks overseas IPs, so this must run on a local (Taiwan) machine.
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$py = 'C:\Users\fenad\AppData\Local\Python\pythoncore-3.14-64\python.exe'
$log = Join-Path $PSScriptRoot 'run_daily.log'
"=== $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" | Out-File $log -Append -Encoding utf8
try {
    git pull --quiet --rebase 2>&1 | Out-File $log -Append -Encoding utf8
    & $py run.py 2>&1 | Out-File $log -Append -Encoding utf8
    if ($LASTEXITCODE -ne 0) { throw "run.py failed ($LASTEXITCODE)" }
    git add docs data
    git diff --cached --quiet
    if ($LASTEXITCODE -ne 0) {
        git commit --quiet -m "daily report $(Get-Date -Format 'yyyy-MM-dd')"
        git push --quiet 2>&1 | Out-File $log -Append -Encoding utf8
    }
    "OK" | Out-File $log -Append -Encoding utf8
} catch {
    "ERROR: $_" | Out-File $log -Append -Encoding utf8
    exit 1
}
