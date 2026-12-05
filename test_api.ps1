# Test API endpoints
# Make sure the API is running first: .\run.ps1 api

Write-Host "`n==================================================" -ForegroundColor Cyan
Write-Host "   Testing Fruits CV API" -ForegroundColor Cyan
Write-Host "==================================================" -ForegroundColor Cyan

# Test 1: Root endpoint
Write-Host "`n[1] Testing root endpoint..." -ForegroundColor Yellow
try {
    $response = Invoke-RestMethod -Uri "http://localhost:8000/" -Method Get
    Write-Host "✅ Success!" -ForegroundColor Green
    $response | ConvertTo-Json -Depth 3
} catch {
    Write-Host "❌ Failed: $_" -ForegroundColor Red
}

# Test 2: Health check
Write-Host "`n[2] Testing health check..." -ForegroundColor Yellow
try {
    $response = Invoke-RestMethod -Uri "http://localhost:8000/health" -Method Get
    Write-Host "✅ Success!" -ForegroundColor Green
    $response | ConvertTo-Json -Depth 3
} catch {
    Write-Host "❌ Failed: $_" -ForegroundColor Red
}

# Test 3: Get models
Write-Host "`n[3] Testing /models endpoint..." -ForegroundColor Yellow
try {
    $response = Invoke-RestMethod -Uri "http://localhost:8000/models" -Method Get
    Write-Host "✅ Success!" -ForegroundColor Green
    Write-Host "Available models: $($response.available_models -join ', ')" -ForegroundColor Cyan
    Write-Host "Number of classes: $($response.num_classes)" -ForegroundColor Cyan
} catch {
    Write-Host "❌ Failed: $_" -ForegroundColor Red
}

# Test 4: Predict (requires an image)
Write-Host "`n[4] To test prediction, use:" -ForegroundColor Yellow
Write-Host "   curl -X POST 'http://localhost:8000/predict?model_name=vgg16' -F 'file=@path/to/image.jpg'" -ForegroundColor Gray

Write-Host "`n==================================================" -ForegroundColor Cyan
Write-Host "   Testing Complete!" -ForegroundColor Cyan
Write-Host "==================================================`n" -ForegroundColor Cyan
