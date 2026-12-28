# Reconstruit la présentation : images, diapositives, puis animations dans PowerPoint.
# Il faut PowerPoint, Node avec pptxgenjs, et le dossier du skill « pptx » dans SKILL_PPTX.
$ici = $PSScriptRoot
$tmp = Join-Path $env:TEMP 'avatar-diapos.pptx'
& "$ici\..\backend\.venv\Scripts\python.exe" "$ici\images.py"
node "$ici\diapos.cjs" $tmp
& "$ici\animer.ps1" -Entree $tmp -Sortie "$ici\soutenance.pptx" -Images "$ici\images"
