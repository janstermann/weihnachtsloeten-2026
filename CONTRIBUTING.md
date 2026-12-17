# Mitmachen

Du hast einen schönen Effekt gebaut, ein Beispiel geschrieben oder einen Fehler in der Anleitung gefunden?
Super, schick es uns! Du brauchst dafür nur ein kostenloses GitHub-Konto.

## So geht's (Pull Request)

1. Oben rechts auf dieser Seite auf **Fork** klicken. Damit bekommst du deine eigene Kopie des Repos.
2. In deiner Kopie die Änderung machen: direkt im Browser (Datei öffnen → Stift-Symbol) oder auf deinem Rechner mit `git`.
3. Auf GitHub erscheint dann **„Contribute“ → „Open pull request“**. Kurz beschreiben, was du gemacht hast,
   gern mit Foto oder Video vom Herz.
4. Wir schauen es uns an und übernehmen es. Manchmal gibt es vorher noch eine Rückfrage.

Bei jedem Pull Request prüft GitHub automatisch, ob sich alle Python-Dateien übersetzen lassen
(grüner Haken = alles gut). Ob es auf dem Herz richtig aussieht, kann nur ein echtes Herz zeigen –
bitte vorher selbst ausprobieren.

Nur eine Idee, aber noch kein Code? Dann leg einfach ein **Issue** an (Reiter „Issues“ → „New issue“).

## Wohin mit deinem Code?

| Was | Wohin |
|---|---|
| Eigenes Beispiel / eigenes Programm | `examples/` – ein Dateiname, der sagt, was es tut, z. B. `examples/schneeflocken.py`. Oben in der Datei ein paar Zeilen: was es macht, wie man es startet, von wem es ist. Und eine Zeile in `examples/README.md`. |
| Neuer Effekt für die Kit-Firmware | in `firmware/main.py` (Funktion `fx_...` und Eintrag in der Liste `EFFECTS`). Ein Effekt bekommt `t` und liefert 20 Farben `(r, g, b)`. |
| Fehler oder Verbesserung in der Aufbauanleitung | `docs/index.html` |
| Platine | Bitte erst ein Issue anlegen – die Kits sind gebaut, Änderungen an `hardware/` nur nach Absprache. |

## Ein paar Regeln

- **Keine Zugangsdaten hochladen.** WLAN- und MQTT-Passwörter gehören nur in `secrets.py` (steht in `.gitignore`).
  Im Repo liegt nur die Vorlage `examples/secrets_beispiel.py`.
- **USB-Strombegrenzung nicht ausbauen.** Über USB bleibt die Helligkeit auf `USB_LIMIT` begrenzt
  (`zeige()` aus `herz_basis.py` macht das automatisch). Viele USB-Anschlüsse liefern nur 500 mA.
- **Ohne Extras lauffähig bleiben.** Display, Mikrofon, Lautsprecher und WLAN sind optional –
  ein Beispiel darf sie nutzen, aber die Kit-Firmware muss auch ohne sie laufen.
- **Deutsch und freundlich.** Kommentare und Texte so schreiben, dass auch Einsteiger*innen sie verstehen.
- **Keine fremden Logos oder Marken** ohne Erlaubnis.

## Lizenz

Mit deinem Pull Request stellst du deinen Beitrag unter die Lizenzen dieses Repos:
Code unter MIT (`LICENSE`), Hardware und Dokumentation unter CC BY-SA 4.0 (`LICENSE-HARDWARE-DOCS.md`).

Danke fürs Mitmachen! ♥
