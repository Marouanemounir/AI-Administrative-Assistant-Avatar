# Lance l'API et le site dans deux fenêtres, puis ouvre le navigateur.
$racine = Split-Path $PSScriptRoot -Parent
Start-Process powershell -WorkingDirectory "$racine\backend" -ArgumentList '-NoExit', '-Command', '.venv\Scripts\python.exe -m uvicorn app.main:app --port 8010'
Start-Process powershell -WorkingDirectory "$racine\frontend" -ArgumentList '-NoExit', '-Command', 'npm run dev'
Start-Sleep 4
Start-Process 'http://localhost:5173'
