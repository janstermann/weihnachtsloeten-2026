Weihnachtslöten 2026 – Aufbauanleitung (statische Website)
=========================================================

Inhalt
  index.html   die komplette Anleitung (eine Seite)
  style.css    Gestaltung (hell/dunkel automatisch, druckfreundlich)
  img/         Bilder (Renderings, Bestückungspläne, Detailausschnitte)

Hochladen
  Den ganzen Ordner auf den Webserver kopieren, fertig. Kein PHP, keine Datenbank,
  keine externen Schriften oder Skripte (DSGVO-freundlich, funktioniert auch offline).

Comic im Header
  img/soldering-santa.png (Illustration: Ceno, transparentes PNG) steht rechts neben der
  Überschrift, auf dem Handy darüber. Austauschen: Datei ersetzen und in index.html bei
  class="hero-comic" width/height an die neuen Pixelmaße anpassen.

GitHub-Link
  In index.html nach  id="github-link"  suchen und  href="#"  durch die Repo-URL ersetzen,
  danach "(Link folgt)" löschen.

Abhaken-Funktion
  Die Häkchen bei den Schritten werden nur im Browser des Besuchers gespeichert (localStorage).
