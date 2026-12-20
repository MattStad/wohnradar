# Stand (20.12.2026)

Ziel: günstige Miet- oder Eigentumswohnung in Wien und Umgebung finden. Seite öffentlich, schön, zuverlässig.

Fertig: Sammler, Bewertung, Seite, Passwortschutz, Beispielansicht, GitHub-Ablauf, Tests. Seite: https://mattstad.github.io/wohnradar/
Bewusst so: Passwort und Gemerktes liegen nur auf dem eigenen Gerät. Gleiche PLZ, Preis, Größe, Zimmer = eine Wohnung.

Offen: Passwort mit `tools/einrichten.ps1` setzen, dann ersten Lauf und Live-Seite prüfen.

`origin` ist dieses Projekt. `alt` ist der private Vorgänger: Dessen Zweige nie nach `origin` schieben.
Der gesammelte Stand liegt lokal in `build/state.sqlite` (nicht im Git) und wird von `einrichten.ps1` hochgeladen.
