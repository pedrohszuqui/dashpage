<#
.SYNOPSIS
    Regenera o manifesto dos dashboards do Viveiro Ramires e publica no GitHub Pages.
.EXAMPLE
    .\scripts\update.ps1
.EXAMPLE
    .\scripts\update.ps1 -Message "Atualizar dashboards de Dezembro/2026"
.EXAMPLE
    .\scripts\update.ps1 -DryRun
#>
param(
    [string]$Message = "",
    [switch]$DryRun
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
Push-Location $RepoRoot

try {
    Write-Host "[1/3] Atualizando manifesto dos dashboards..." -ForegroundColor Green
    python (Join-Path $PSScriptRoot "build_manifest.py")
    if ($LASTEXITCODE -ne 0) {
        throw "Falha ao executar build_manifest.py (codigo $LASTEXITCODE)."
    }

    $status = git status --porcelain
    if (-not $status) {
        Write-Host "Nenhuma alteracao encontrada para publicar." -ForegroundColor Yellow
        exit 0
    }

    Write-Host "`n[2/3] Alteracoes detectadas:" -ForegroundColor Green
    $status | ForEach-Object { Write-Host "  $_" }

    if ($DryRun) {
        Write-Host "`n[DryRun] Nenhuma alteracao foi enviada ao GitHub." -ForegroundColor Yellow
        exit 0
    }

    $stamp = Get-Date -Format "dd/MM/yyyy HH:mm"
    if ([string]::IsNullOrWhiteSpace($Message)) {
        $Message = "Atualizar dashboards ($stamp)"
    }

    Write-Host "`n[3/3] Commitando e enviando para GitHub Pages..." -ForegroundColor Green
    git add -A
    if ($LASTEXITCODE -ne 0) { throw "Falha no git add." }

    git commit -m $Message
    if ($LASTEXITCODE -ne 0) { throw "Falha no git commit." }

    git push origin main
    if ($LASTEXITCODE -ne 0) { throw "Falha no git push." }

    Write-Host "`nPublicado com sucesso!" -ForegroundColor Green
    Write-Host "Portal ao vivo: https://pedrohszuqui.github.io/dashpage/" -ForegroundColor Cyan
    Write-Host "(O GitHub Pages leva cerca de 30-60 segundos para refletir a atualizacao.)" -ForegroundColor DarkGray
}
finally {
    Pop-Location
}
