Gestalte die Oberfläche von "Wohnradar": findet jeden Tag die besten Miet- und Eigentumswohnungen in Wien und Umgebung.
Nutzer: eine Person auf Wohnungssuche, meist am Handy, öffnet die Seite täglich 2 Minuten. Sprache: Deutsch (Österreich), Du-Form. Wichtigste Frage: "Was ist heute neu und wirklich gut?"

Erstelle nur `web/index.html` und `web/style.css`. Kein Framework, keine externen Dateien oder Schriften, kein JavaScript außer <script type="module" src="app.js"></script> am Ende. Claude schreibt app.js.
Hell und dunkel über prefers-color-scheme. Handy ab 360 px ohne seitliches Scrollen, Schaltflächen mindestens 44 px, Fokus sichtbar, Kontrast AA.

Feste Haken (ids und Klassen genau so verwenden):
- #lock: Vollbild-Ansicht zum Entsperren mit <form id="lock-form">, #lock-password (type=password, autocomplete=current-password), #lock-remember (Checkbox "Auf diesem Gerät merken"), Knopf "Öffnen", #lock-error (role=alert). Startet mit hidden.
- #app: die eigentliche Seite, startet mit hidden. #loading: Ladezustand. #load-error: Fehlerhinweis mit Knopf #retry, startet mit hidden.
- Kopf: Name "Wohnradar", #updated ("Stand: heute, 06:30").
- Umschalter Mieten/Kaufen: zwei radio inputs name="deal" value="rent" (checked) und value="buy", als Segment gestaltet.
- #new-section mit Überschrift #new-title ("Heute neu und gut") und #new-list: waagrecht wischbare oder gestapelte Highlights, gleiche Karte wie unten.
- Filter <form id="filters">: #f-price (number, "Höchstpreis"), #f-size (number, "Mindestens m²"), #f-rooms (select: egal, 1, 2, 3, 4), #f-district (select, wird per JS gefüllt), Checkboxen #f-balcony "Balkon oder Garten", #f-nofee "Provisionsfrei", #f-special "Sonderfälle zeigen" (vermietet, Baurecht, Tausch), #f-sort (select: score "Beste zuerst", new "Neueste", price "Günstigste", ppsqm "Preis pro m²", size "Größte"), #f-reset. Am Handy einklappbar über <details id="filter-box">, am PC seitlich sichtbar.
- Ansichten: drei Knöpfe role=tab data-view="all|saved|market" ("Alle", "Gemerkt" mit <span id="saved-count">, "Markt").
- #count (aria-live=polite, "128 Wohnungen"), #list (Kartenliste), #more (Knopf "Mehr anzeigen"), #empty (leerer Zustand mit Knopf #empty-reset, startet mit hidden).
- #market: Bezirksvergleich, Tabelle mit <tbody id="market-rows">. Zeile aus <template id="market-row">: .m-name, .m-ppsqm, .m-bar (Breite per CSS-Variable --w von 0 bis 1), .m-count.
- <template id="card"> mit einem <article class="card">: .c-score (Zahl 0 bis 100), .c-score-label ("Top", "Gut", "Okay"), a.c-title, .c-place, .c-price, .c-size, .c-rooms, .c-ppsqm, .c-diff ("18 % unter dem Üblichen", Klassen is-good / is-bad / is-neutral), .c-tags (darin <span class="tag">, Varianten tag-new, tag-drop, tag-warn), <details class="c-why"> mit Überschrift "Warum dieser Wert?" und <ul class="c-reasons"> (li mit Klasse plus / minus), .c-source (Portal, zuletzt gesehen), Knöpfe .c-save (aria-pressed, "Merken") und .c-hide ("Ausblenden"), klarer Link a.c-open ("Inserat öffnen").
- Fußzeile: #method kurzer Text: "Der Wert vergleicht den Preis mit ähnlichen Wohnungen im selben Bezirk. Er ersetzt keine Besichtigung." und Platz für #links (Links zu weiteren Portalen).
Es gibt keine Fotos. Die Karte muss ohne Bilder gut aussehen: Preis, Größe, Lage und der Preisvergleich sind die Hauptdarsteller. Der Preisvergleich soll auf einen Blick verständlich sein.
Schreib zwei realistische Beispielkarten fest in #list und eine in #new-list, dazu drei Marktzeilen, damit man das Aussehen prüfen kann. JS ersetzt sie. Das hidden-Attribut muss immer wirken ([hidden]{display:none!important}).
