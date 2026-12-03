$ErrorActionPreference = 'Stop'
if (!(Test-Path '.env')) { throw 'Exécuter python scripts/setup.py à la racine du projet.' }
$ancien = $env:API_KEY
$anciennePause = $env:CAPTURE_PAUSE
try {
    $ligne = Get-Content '.env' | Where-Object { $_ -like 'API_KEY=*' } | Select-Object -First 1
    $env:API_KEY = $ligne.Substring(8)
    $env:CAPTURE_PAUSE = '1'
    python scripts/validate-observability.py
    if ($LASTEXITCODE -ne 0) { throw 'La validation a échoué ; lire le message précédent.' }
} finally {
    $env:API_KEY = $ancien
    $env:CAPTURE_PAUSE = $anciennePause
}
