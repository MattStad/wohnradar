# Wohnradar

Findet günstige Miet- und Eigentumswohnungen in Wien und Umgebung. Einmal am Tag sammelt ein Skript neue
Inserate, vergleicht jeden Preis mit ähnlichen Wohnungen und zeigt die besten auf einer Webseite.

- **Wert von 0 bis 100** mit Begründung zu jeder Wohnung
- **Ehrlicher Vergleich:** üblicher m²-Preis der Postleitzahl, angepasst an Größe und Zustand
- **Fallen erkannt:** vermietete Wohnungen, Baurecht, Tauschwohnungen, Kurzzeitmieten und auffällig billige Inserate
- Doppelte Inserate werden zusammengelegt, Preissenkungen markiert
- Beispielansicht mit erfundenen Wohnungen für Besucher ohne Passwort
- Filtern, merken, ausblenden, Bezirke vergleichen. Läuft am Handy, hell und dunkel

## Warum ein Passwort?

Die Inserate stammen von immmo.at. Deren Bedingungen erlauben es nicht, sie auf anderen Webseiten zu
veröffentlichen. Der Code ist offen, die gesammelten Inserate liegen nur verschlüsselt (AES-256-GCM) auf dem
Server und werden erst im Browser mit dem Passwort geöffnet. Der Sammler liest nur Seiten, die `robots.txt` erlaubt,
mit Pausen dazwischen. Portale, die automatisches Lesen verbieten (etwa willhaben), werden nicht abgefragt.

## Selbst betreiben

Voraussetzungen: Python 3.11+, Node 20+, keine weiteren Pakete.

```bash
python run.py                       # sammeln und bewerten (rund 8 Minuten)
python run.py --offline             # nur neu bewerten
python -m unittest tests.test_radar
node --test tests/web.test.mjs
```

Auf GitHub: Pages auf „GitHub Actions“ stellen, dann unter Windows `tools\einrichten.ps1` ausführen. Es legt das
Secret `RADAR_PASSWORD` an und startet den
Ablauf „Wohnradar“. Der gesammelte Stand liegt verschlüsselt im Zweig `data`, immer nur als ein Commit.

## Aufbau

| Teil | Aufgabe |
|---|---|
| `radar/immmo.py` | liest die Suchseiten |
| `radar/models.py` | Inserat, Merkmale und Sonderfälle aus dem Text |
| `radar/scoring.py` | Vergleichspreise, Wert, Doppelte |
| `radar/storage.py` | SQLite-Speicher |
| `radar/pipeline.py` | ein Lauf von Anfang bis Ende |
| `web/` | die Seite, ohne Framework |
| `tools/` | Verschlüsseln, Stand sichern |

Der Wert ist eine Rechenhilfe, keine Beratung.
