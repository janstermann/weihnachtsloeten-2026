Weihnachtslöten 2026 – Aufbauanleitung (statische Website)
=========================================================

Inhalt
  index.html   die komplette Anleitung (eine Seite)
  style.css    Gestaltung (hell/dunkel automatisch, druckfreundlich)
  img/         Bilder (Renderings, Bestückungspläne, Detailausschnitte)

Hochladen
  Den ganzen Ordner auf den Webserver kopieren, fertig. Kein PHP, keine Datenbank,
  keine externen Schriften oder Skripte (DSGVO-freundlich, funktioniert auch offline).

Comic-Header einbauen
  Bild als  img/header-comic.jpg  ablegen (Seitenverhältnis ca. 3:1, z. B. 1800 × 600 px).
  Es erscheint automatisch oben; solange die Datei fehlt, steht dort ein Platzhalter.
  Anderes Seitenverhältnis? In style.css bei .hero-comic die Zeile "aspect-ratio: 3 / 1" anpassen.

GitHub-Link
  In index.html nach  id="github-link"  suchen und  href="#"  durch die Repo-URL ersetzen,
  danach "(Link folgt)" löschen.

Abhaken-Funktion
  Die Häkchen bei den Schritten werden nur im Browser des Besuchers gespeichert (localStorage).
