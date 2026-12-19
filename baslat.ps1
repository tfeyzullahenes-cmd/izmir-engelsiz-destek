# İzmir Engelsiz Destek - tek komutla kurulum ve başlatma (Windows PowerShell)
# Kullanım:  .\baslat.ps1          (ilk çalıştırmada kurar ve demo verisi yükler)
#            .\baslat.ps1 -Sifirla  (demo veritabanını yeniden oluşturur)
param([switch]$Sifirla)

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if (-not (Test-Path ".venv")) {
    Write-Host "Sanal ortam oluşturuluyor..."
    python -m venv .venv
}
Write-Host "Bağımlılıklar kontrol ediliyor..."
.\.venv\Scripts\python -m pip install -q -r backend\requirements.txt

$dbVar = (Test-Path ".env") -and (Select-String -Path ".env" -Pattern "^DATABASE_URL=" -Quiet)
if ($Sifirla -or (-not $dbVar -and -not (Test-Path "engelsiz_destek.db"))) {
    Write-Host "Demo verisi yükleniyor..."
    .\.venv\Scripts\python backend\seed.py
}

Write-Host ""
Write-Host "Uygulama: http://localhost:8000   |   API dokümantasyonu: http://localhost:8000/docs"
.\.venv\Scripts\python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
