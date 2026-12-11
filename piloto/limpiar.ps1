# Limpia la base de datos y reconstruye el stack para empezar el piloto desde cero.
# Uso: powershell -File piloto/limpiar.ps1
$ErrorActionPreference = "Stop"
$root = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$compose = Join-Path $root "docker-compose.yml"

Write-Host "== Parando y borrando el volumen de datos ==" -ForegroundColor Cyan
docker compose -f $compose down -v

Write-Host "== Reconstruyendo y levantando (db + backend + frontend) ==" -ForegroundColor Cyan
docker compose -f $compose up -d --build

Write-Host "== Esperando health ==" -ForegroundColor Cyan
$ok = $false
for ($i = 0; $i -lt 30; $i++) {
  Start-Sleep -Seconds 2
  try {
    $r = Invoke-WebRequest -Uri "http://localhost:8000/health" -UseBasicParsing -TimeoutSec 5
    if ($r.StatusCode -eq 200) { $ok = $true; break }
  } catch { }
}
if (-not $ok) { Write-Host "NO levantó. Revisa: docker compose -f $compose logs backend" -ForegroundColor Red; exit 1 }

Write-Host "== Admin inicial (si la BD estaba vacía) ==" -ForegroundColor Cyan
docker compose -f $compose logs backend --tail 20 | Select-String -Pattern "ADMIN bootstrap|Ya existe"

Write-Host ""
Write-Host "Listo. Frontend: http://localhost:3000 · Admin: admin@example.com (clave en .env / logs)" -ForegroundColor Green
