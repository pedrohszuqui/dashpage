<#
.SYNOPSIS
    Alinha os dashboards do Viveiro Ramires, regenera o manifesto e publica no GitHub Pages.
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

function Invoke-Native {
    param(
        [Parameter(Mandatory = $true)][string]$FilePath,
        [string[]]$Arguments = @()
    )
    # Em Windows PowerShell 5.1, git escreve progresso/avisos em stderr.
    # Com ErrorActionPreference=Stop isso geraria NativeCommandError falso.
    $prevPref = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        & $FilePath @Arguments
        $code = $LASTEXITCODE
    }
    finally {
        $ErrorActionPreference = $prevPref
    }
    if ($code -ne 0) {
        throw "Falha ao executar '$FilePath $($Arguments -join ' ')' (codigo $code)."
    }
}

function Find-Python {
    foreach ($cmd in @("python", "python3", "py")) {
        $found = Get-Command $cmd -ErrorAction SilentlyContinue
        if ($found) { return $cmd }
    }
    throw "Python nao encontrado no PATH. Instale Python 3 para executar build_manifest.py."
}

Push-Location $RepoRoot
try {
    try { [Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false) } catch {}
    $env:PYTHONUTF8 = "1"
    $env:PYTHONIOENCODING = "utf-8:replace"

    $pyCmd = Find-Python
    $pyArgs = @()
    if ($pyCmd -eq "py") { $pyArgs += "-3" }
    $pyArgs += (Join-Path $PSScriptRoot "build_manifest.py")

    Write-Host "[1/3] Alinhando tema e atualizando manifesto dos dashboards..." -ForegroundColor Green
    Invoke-Native -FilePath $pyCmd -Arguments $pyArgs

    $prevPref = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    $status = @(git status --porcelain)
    $statusCode = $LASTEXITCODE
    $ErrorActionPreference = $prevPref
    if ($statusCode -ne 0) {
        throw "Falha ao verificar git status (codigo $statusCode)."
    }

    if (-not $status -or $status.Count -eq 0) {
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
    Invoke-Native -FilePath "git" -Arguments @("add", "-A")
    Invoke-Native -FilePath "git" -Arguments @("commit", "-m", $Message)
    Invoke-Native -FilePath "git" -Arguments @("push", "origin", "main")

    Write-Host "`nPublicado com sucesso!" -ForegroundColor Green
    Write-Host "Portal ao vivo: https://pedrohszuqui.github.io/dashpage/" -ForegroundColor Cyan
    Write-Host "(O GitHub Pages leva cerca de 30-60 segundos para refletir a atualizacao.)" -ForegroundColor DarkGray
}
finally {
    Pop-Location
}
