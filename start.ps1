# Start AgentForge - Backend + Frontend
Set-Location $PSScriptRoot

# Start backend via cmd to avoid PowerShell quoting issues with uvicorn args
$backend = Start-Process -NoNewWindow -PassThru -FilePath "cmd.exe" -ArgumentList "/c", "$PSScriptRoot\start-backend.cmd"

# Start frontend
$frontend = Start-Process -NoNewWindow -PassThru -FilePath "cmd.exe" -ArgumentList "/c", "cd /d $PSScriptRoot\frontend && npm run dev"

Write-Host ""
Write-Host "=== AgentForge Running ===" -ForegroundColor Green
Write-Host "Backend:  http://localhost:8000"
Write-Host "Frontend: http://localhost:3000"
Write-Host "API Docs: http://localhost:8000/docs"
Write-Host "Press Ctrl+C to stop both"
Write-Host ""

try {
    Wait-Process -Id $backend.Id, $frontend.Id
} finally {
    Stop-Process -Id $backend.Id -Force -ErrorAction SilentlyContinue
    Stop-Process -Id $frontend.Id -Force -ErrorAction SilentlyContinue
}
