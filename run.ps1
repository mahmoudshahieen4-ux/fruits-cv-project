# Fruits CV Project - Quick Run Script
# Usage: .\run.ps1 [command]

param(
    [Parameter(Position=0)]
    [ValidateSet("check", "train", "evaluate", "api", "help")]
    [string]$Command = "help"
)

# Activate virtual environment
$venvActivate = ".\backend\.venv\Scripts\Activate.ps1"

function Show-Help {
    Write-Host "`n==================================================" -ForegroundColor Cyan
    Write-Host "   Fruits CV Project - Quick Commands" -ForegroundColor Cyan
    Write-Host "==================================================" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "Usage: .\run.ps1 [command]" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Commands:" -ForegroundColor Green
    Write-Host "  check     - Check dataset integrity" -ForegroundColor White
    Write-Host "  train     - Train all 4 models" -ForegroundColor White
    Write-Host "  evaluate  - Evaluate trained models" -ForegroundColor White
    Write-Host "  api       - Start FastAPI server" -ForegroundColor White
    Write-Host "  help      - Show this help message" -ForegroundColor White
    Write-Host ""
    Write-Host "Examples:" -ForegroundColor Green
    Write-Host "  .\run.ps1 check" -ForegroundColor Gray
    Write-Host "  .\run.ps1 train" -ForegroundColor Gray
    Write-Host "  .\run.ps1 api" -ForegroundColor Gray
    Write-Host ""
}

function Run-Check {
    Write-Host "`nRunning dataset check..." -ForegroundColor Green
    & $venvActivate
    python backend/scripts/check_dataset.py
}

function Run-Train {
    Write-Host "`nStarting model training (this may take 60-90 minutes)..." -ForegroundColor Green
    & $venvActivate
    python backend/scripts/train_models.py
}

function Run-Evaluate {
    Write-Host "`nEvaluating trained models..." -ForegroundColor Green
    & $venvActivate
    python backend/scripts/evaluate_models.py
}

function Run-API {
    Write-Host "`nStarting FastAPI server..." -ForegroundColor Green
    Write-Host "API will be available at: http://localhost:8000" -ForegroundColor Yellow
    Write-Host "API Docs: http://localhost:8000/docs" -ForegroundColor Yellow
    Write-Host "Press Ctrl+C to stop the server`n" -ForegroundColor Red
    & $venvActivate
    uvicorn backend.api:app --reload --host 0.0.0.0 --port 8000
}

# Execute command
switch ($Command) {
    "check"    { Run-Check }
    "train"    { Run-Train }
    "evaluate" { Run-Evaluate }
    "api"      { Run-API }
    "help"     { Show-Help }
    default    { Show-Help }
}
