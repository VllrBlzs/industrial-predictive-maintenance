Set-Location $PSScriptRoot

Write-Host ""
Write-Host "Stopping Predictive Maintenance System..."
Write-Host ""

docker compose down

Write-Host ""
Write-Host "System stopped."
