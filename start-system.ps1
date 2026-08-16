$ErrorActionPreference = "Stop"

Set-Location $PSScriptRoot

Write-Host ""
Write-Host "Predictive Maintenance System"
Write-Host "============================="
Write-Host ""

Write-Host "1. Checking Docker..."

docker info *> $null

if ($LASTEXITCODE -ne 0) {
    Write-Host ""
    Write-Host "Docker is not ready."
    Write-Host "Start Docker Desktop and run this script again."
    exit 1
}

Write-Host "Docker ready."

Write-Host ""
Write-Host "2. Starting application and waiting for services..."

docker compose up -d --wait --wait-timeout 90

if ($LASTEXITCODE -ne 0) {
    Write-Host ""
    Write-Host "One or more services failed to become healthy."
    Write-Host ""
    docker compose ps
    exit 1
}

Write-Host ""
Write-Host "3. Container status..."

docker compose ps

Write-Host ""
Write-Host "4. Checking FastAPI..."

$apiHealth = Invoke-RestMethod `
    -Uri "http://127.0.0.1:8000/health"

Write-Host "FastAPI:" $apiHealth.status

Write-Host ""
Write-Host "5. Checking Streamlit..."

$dashboardHealth = Invoke-RestMethod `
    -Uri "http://127.0.0.1:8501/_stcore/health"

Write-Host "Streamlit:" $dashboardHealth

Write-Host ""
Write-Host "============================="
Write-Host "Local system is running."
Write-Host "============================="

Write-Host ""
Write-Host "FastAPI:"
Write-Host "http://127.0.0.1:8000"

Write-Host ""
Write-Host "Swagger:"
Write-Host "http://127.0.0.1:8000/docs"

Write-Host ""
Write-Host "Dashboard:"
Write-Host "http://127.0.0.1:8501"

Write-Host ""
Write-Host "Next step if n8n needs the API:"
Write-Host "cloudflared tunnel --url http://localhost:8000"