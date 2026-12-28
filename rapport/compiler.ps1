# Compile rapport.pdf. Les fichiers de travail vont dans un dossier temporaire, pas dans le projet.
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$travail = Join-Path $env:TEMP 'rapport-ouhmida'
New-Item -ItemType Directory -Force $travail | Out-Null
$options = '-interaction=nonstopmode', '-halt-on-error', "-output-directory=$travail"
pdflatex @options rapport.tex | Out-Null
if ($LASTEXITCODE) { throw "Erreur LaTeX, voir $travail\rapport.log" }
biber --input-directory $travail --output-directory $travail rapport | Out-Null
if ($LASTEXITCODE) { throw "Erreur de bibliographie, voir $travail\rapport.blg" }
1..2 | ForEach-Object {
    pdflatex @options rapport.tex | Out-Null
    if ($LASTEXITCODE) { throw "Erreur LaTeX, voir $travail\rapport.log" }
}
Copy-Item (Join-Path $travail 'rapport.pdf') . -Force
Write-Host 'rapport.pdf est prêt.'
