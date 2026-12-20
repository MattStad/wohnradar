# Fragt das Passwort ab, legt es als GitHub-Secret an, laedt den gesammelten Stand verschluesselt hoch, startet den Ablauf.
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot)
$secure = Read-Host 'Neues Passwort fuer den Wohnradar (mindestens 12 Zeichen, ohne Umlaute und Leerzeichen)' -AsSecureString
$again = Read-Host 'Noch einmal' -AsSecureString
$pw = (New-Object Net.NetworkCredential('', $secure)).Password
if ($pw -cne (New-Object Net.NetworkCredential('', $again)).Password) { throw 'Die beiden Eingaben sind verschieden.' }
if ($pw -cnotmatch '^[\x21-\x7E]{12,}$') { throw 'Das Passwort ist zu kurz oder enthaelt Umlaute oder Leerzeichen.' }
$bash = Join-Path (git --exec-path) '..\..\..\bin\bash.exe'
if (-not (Test-Path $bash)) { throw 'Git Bash wurde nicht gefunden.' }
$repo = (git remote get-url origin) -replace '^.*github\.com[:/]', '' -replace '\.git$', ''
try {
    $env:RADAR_PASSWORD = $pw
    if (Test-Path 'build\state.sqlite') {
        node tools/crypt.mjs encrypt build/state.sqlite build/state.enc
        if ($LASTEXITCODE) { throw 'Verschluesseln fehlgeschlagen.' }
        & $bash tools/push-state.sh
        if ($LASTEXITCODE) { throw 'Hochladen fehlgeschlagen.' }
    }
    $pw | gh secret set RADAR_PASSWORD --repo $repo
    if ($LASTEXITCODE) { throw 'Das Secret konnte nicht angelegt werden.' }
    gh workflow run radar.yml --repo $repo
    if ($LASTEXITCODE) { throw 'Der Ablauf konnte nicht gestartet werden.' }
} finally { Remove-Item Env:RADAR_PASSWORD -ErrorAction SilentlyContinue }
Write-Host "Fertig. In etwa 10 Minuten ist die Seite aktuell: https://github.com/$repo/actions"
