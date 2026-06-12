# Clean up function
function Stop-ElectoralDelta {
    param($B_Pid, $F_Pid)
    Write-Host "`n🛑 Shutting down Electoral Delta..." -ForegroundColor Red
    if ($B_Pid) { Stop-Process -Id $B_Pid -Force -ErrorAction SilentlyContinue }
    if ($F_Pid) { Stop-Process -Id $F_Pid -Force -ErrorAction SilentlyContinue }
    
    # Backup port cleanup just in case
    Get-NetTCPConnection -LocalPort 8000 -ErrorAction SilentlyContinue | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue }
    Get-NetTCPConnection -LocalPort 3000 -ErrorAction SilentlyContinue | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue }
}

Write-Host "🚀 Launching Electoral Delta Full-Stack Engine..." -ForegroundColor Cyan

# 1. Start Backend
Write-Host "⚡ Starting FastAPI Analytics Server..." -ForegroundColor Yellow
$BackendProcess = Start-Process python -ArgumentList "-m uvicorn delta:app --host 0.0.0.0 --port 8000" -PassThru -NoNewWindow -ErrorAction SilentlyContinue

if (-not $BackendProcess) {
    Write-Host "❌ Failed to start Backend. Ensure Python is in your PATH." -ForegroundColor Red
    exit 1
}

# 2. Start Frontend (Using npm.cmd for Windows compatibility)
Write-Host "🌐 Starting Next.js Telemetry UI..." -ForegroundColor Blue
$FrontendProcess = Start-Process npm.cmd -ArgumentList "run dev" -WorkingDirectory "electoral-delta-ui" -PassThru -NoNewWindow -ErrorAction SilentlyContinue

if (-not $FrontendProcess) {
    Write-Host "❌ Failed to start Frontend. Ensure Node/NPM is in your PATH." -ForegroundColor Red
    Stop-ElectoralDelta -B_Pid $BackendProcess.Id
    exit 1
}

Write-Host "✅ Both tiers are initializing." -ForegroundColor Green
Write-Host "   - Backend: http://localhost:8000"
Write-Host "   - Frontend: http://localhost:3000"
Write-Host "Press Ctrl+C to stop both processes.`n"

# Handle termination
try {
    # Loop to keep the script alive and check process status
    while ($BackendProcess.HasExited -eq $false -and $FrontendProcess.HasExited -eq $false) {
        Start-Sleep -Seconds 2
    }
}
finally {
    Stop-ElectoralDelta -B_Pid $BackendProcess.Id -F_Pid $FrontendProcess.Id
}
