param([string]$ApiBase = "http://localhost:8000")

$ErrorActionPreference = "Stop"
Write-Host "Starting backend..."
$backend = Start-Process -FilePath "python" -ArgumentList "-m","uvicorn","app.main:app","--host","0.0.0.0","--port","8000" -WorkingDirectory "backend" -PassThru
try {
  Start-Sleep -Seconds 4
  $health = Invoke-RestMethod -Uri "$ApiBase/health" -Method Get
  Write-Host "Health:" ($health | ConvertTo-Json -Compress)
  $rand = Get-Random -Minimum 1000 -Maximum 9999
  $email = "demo$rand@example.com"
  $reg = Invoke-RestMethod -Uri "$ApiBase/v1/auth/register" -Method Post -ContentType "application/json" -Body (@{email=$email; password="Demo123!"; full_name="Demo User"} | ConvertTo-Json)
  $login = Invoke-RestMethod -Uri "$ApiBase/v1/auth/login-json" -Method Post -ContentType "application/json" -Body (@{email=$email; password="Demo123!"} | ConvertTo-Json)
  $headers = @{ Authorization = "Bearer $($login.access_token)" }
  $quote = Invoke-RestMethod -Uri "$ApiBase/v1/stocks/AAPL" -Method Get -Headers $headers
  $pred = Invoke-RestMethod -Uri "$ApiBase/v1/predict" -Method Post -Headers $headers -ContentType "application/json" -Body (@{symbol="AAPL"; horizon_minutes=60} | ConvertTo-Json)
  Write-Host "Smoke OK. Quote=$($quote.current_price) Predicted=$($pred.predicted_price) Signal=$($pred.signal)"
} finally {
  if ($backend -and !$backend.HasExited) { Stop-Process -Id $backend.Id -Force }
}
