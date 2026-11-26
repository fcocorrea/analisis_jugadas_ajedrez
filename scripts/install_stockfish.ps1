#Requires -Version 5.1
<#
.SYNOPSIS
  Descarga Stockfish (release oficial de GitHub) en %LOCALAPPDATA%\chess_analyst\engines.
.PARAMETER Tag
  Release a instalar. Por defecto, la última.
.PARAMETER Force
  Reinstala aunque ya exista un binario.
#>
param(
    [string]$Tag,
    [switch]$Force
)

$ErrorActionPreference = "Stop"

$installDir = Join-Path $env:LOCALAPPDATA "chess_analyst\engines"
$existing = Get-ChildItem $installDir -Filter "stockfish*.exe" -ErrorAction SilentlyContinue | Select-Object -First 1
if ($existing -and -not $Force) {
    Write-Host "Stockfish ya instalado: $($existing.FullName) (usa -Force para reinstalar)"
    return
}

$arch = if ($env:PROCESSOR_ARCHITECTURE -eq "ARM64") { "arm64" } else { "x86-64" }
$assetName = "stockfish-windows-$arch-universal.zip"
$api = if ($Tag) { "releases/tags/$Tag" } else { "releases/latest" }
$release = Invoke-RestMethod "https://api.github.com/repos/official-stockfish/Stockfish/$api" `
    -Headers @{ "User-Agent" = "chess-analyst-setup" }
$asset = $release.assets | Where-Object { $_.name -eq $assetName } | Select-Object -First 1
if (-not $asset) { throw "El release $($release.tag_name) no incluye $assetName" }

$work = Join-Path ([System.IO.Path]::GetTempPath()) ("stockfish_" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path $work | Out-Null
try {
    $zip = Join-Path $work $assetName
    Write-Host "Descargando $assetName ($($release.tag_name), $([math]::Round($asset.size / 1MB)) MB)..."
    & curl.exe -L --fail --silent --show-error --retry 5 --retry-delay 2 -C - -o $zip $asset.browser_download_url
    if ($LASTEXITCODE -ne 0) { throw "La descarga falló (curl exit $LASTEXITCODE)" }
    if ((Get-Item $zip).Length -ne $asset.size) { throw "Tamaño descargado distinto al publicado" }

    $extract = Join-Path $work "extracted"
    Expand-Archive $zip -DestinationPath $extract
    $binary = Get-ChildItem $extract -Recurse -Filter "stockfish*.exe" | Select-Object -First 1
    if (-not $binary) { throw "No se encontró el ejecutable dentro del zip" }

    New-Item -ItemType Directory -Force $installDir | Out-Null
    Get-ChildItem $installDir -Filter "stockfish*.exe" -ErrorAction SilentlyContinue | Remove-Item -Force
    Copy-Item $binary.FullName -Destination $installDir
    Write-Host "Instalado en $installDir\$($binary.Name)"
}
finally {
    Remove-Item $work -Recurse -Force -ErrorAction SilentlyContinue
}
