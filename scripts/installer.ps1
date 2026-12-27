# Installe les outils du prototype (environ 320 Mo) puis les dépendances. Peut être relancé sans risque.
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$racine = Split-Path $PSScriptRoot -Parent
$piper = 'https://huggingface.co/rhasspy/piper-voices/resolve/main/fr/fr_FR/siwis/medium'
# Révision fixée : le même fichier pour toute l'équipe
$e5 = 'https://huggingface.co/intfloat/multilingual-e5-small/resolve/614241f622f53c4eeff9890bdc4f31cfecc418b3/onnx'
$fichiers = @(
    @{ vers = 'outils\rhubarb.zip'; url = 'https://github.com/DanielSWolf/rhubarb-lip-sync/releases/download/v1.14.0/Rhubarb-Lip-Sync-1.14.0-Windows.zip'; sha = '62fa416a8d5e382a3828ee4bef358ce520d0b4cabdeaea75a7ac266d098d1fe3' },
    @{ vers = 'outils\piper\fr_FR-siwis-medium.onnx'; url = "$piper/fr_FR-siwis-medium.onnx"; sha = 'b1d946fd68d0347155fa59bce0a018924abbef3c1561181db45ca463d83963ef' },
    @{ vers = 'outils\piper\fr_FR-siwis-medium.onnx.json'; url = "$piper/fr_FR-siwis-medium.onnx.json"; sha = '3b3efdbcdcae930c40d8255527170ec5c87bf05e510b67f53d75fd028df40f43' },
    @{ vers = 'outils\e5\model_int8.onnx'; url = "$e5/model_qint8_avx512_vnni.onnx"; sha = 'dd476dd0c2514e9b9be83aeb3853fac0763e0bdf4a71645407587d77c48a2d88' },
    @{ vers = 'outils\e5\tokenizer.json'; url = "$e5/tokenizer.json"; sha = '0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39' },
    @{ vers = 'frontend\public\avatar\exemple.vrm'; url = 'https://raw.githubusercontent.com/pixiv/three-vrm/dev/packages/three-vrm/examples/models/VRM1_Constraint_Twist_Sample.vrm'; sha = '12c2b97e95e700783a6a550dc0eee2d7880aeedccef9ae67bc4c5a2f0f2631a2' }
)
foreach ($f in $fichiers) {
    $dest = Join-Path $racine $f.vers
    New-Item -ItemType Directory -Force (Split-Path $dest) | Out-Null
    if ((Test-Path $dest) -and (Get-FileHash $dest).Hash -eq $f.sha) { "Déjà présent : $($f.vers)"; continue }
    "Téléchargement : $($f.vers)"
    Invoke-WebRequest $f.url -OutFile "$dest.part" -UseBasicParsing
    if ((Get-FileHash "$dest.part").Hash -ne $f.sha) { Remove-Item "$dest.part"; throw "Fichier inattendu, installation arrêtée : $($f.vers)" }
    Move-Item -Force "$dest.part" $dest
}
if (-not (Get-ChildItem "$racine\outils\rhubarb" -Recurse -Filter rhubarb.exe -ErrorAction SilentlyContinue)) {
    Expand-Archive -Force "$racine\outils\rhubarb.zip" "$racine\outils\rhubarb"
}
if (-not (Test-Path "$racine\.env")) { Copy-Item "$racine\.env.example" "$racine\.env" }

Set-Location "$racine\backend"
if (-not (Test-Path .venv)) { python -m venv .venv; if ($LASTEXITCODE) { throw 'Python 3.12 est nécessaire.' } }
if (Get-Command uv -ErrorAction SilentlyContinue) { uv pip install -q --python .venv\Scripts\python.exe -r requirements.txt }
else { .venv\Scripts\python.exe -m pip install -q -r requirements.txt }
if ($LASTEXITCODE) { throw "L'installation Python a échoué." }
Set-Location "$racine\frontend"
npm ci --no-audit --no-fund
if ($LASTEXITCODE) { throw "L'installation du site a échoué." }
Set-Location $racine
'Installation terminée. Lancez scripts\lancer.ps1.'
