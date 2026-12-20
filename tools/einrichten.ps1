# Auch zum Aendern des Passworts. Fragt das Passwort ab, legt es als GitHub-Secret an, laedt den gesammelten Stand verschluesselt hoch, startet den Ablauf.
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
    git ls-remote --exit-code --heads origin data | Out-Null
    if ($LASTEXITCODE -notin 0, 2) { throw 'GitHub ist nicht erreichbar.' }
    if ($LASTEXITCODE -eq 0) {
        # Der Stand auf GitHub ist neuer als der am PC: mit dem alten Passwort holen und neu verschluesseln.
        $old = Read-Host 'Bisheriges Passwort (es gibt schon einen gesicherten Stand)' -AsSecureString
        $env:RADAR_PASSWORD = (New-Object Net.NetworkCredential('', $old)).Password
        git fetch -q --depth 1 origin data
        if ($LASTEXITCODE) { throw 'Der Stand konnte nicht geholt werden.' }
        New-Item -ItemType Directory -Force build | Out-Null
        & $bash -c 'git show FETCH_HEAD:state.enc > build/state.enc && node tools/crypt.mjs decrypt build/state.enc build/state.sqlite 2>/dev/null'
        if ($LASTEXITCODE) { throw 'Das bisherige Passwort stimmt nicht. Es wurde nichts geaendert.' }
    }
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
