# Wohnradar

Private Wohnungssuche (Miete und Kauf) für Wien und Umgebung. Aufbau und Befehle: `README.md`. Stand: `.ai/STATE.md`.

- Nur Python-Standardbibliothek und Browser-Bordmittel, keine Pakete, kein Build-Schritt.
- Nur Seiten abrufen, die in der Sitemap von immmo.at stehen und laut robots.txt erlaubt sind. Kein willhaben.
- Inserate nie unverschlüsselt veröffentlichen oder einchecken. Passwort nur als GitHub-Secret `RADAR_PASSWORD`.
- Texte auf der Seite: einfaches Deutsch, per du. Inseratstexte nur mit `textContent` einsetzen.
- Vor jedem Commit beide Testbefehle ausführen. Oberfläche bei 390 px und 1280 px ansehen.
