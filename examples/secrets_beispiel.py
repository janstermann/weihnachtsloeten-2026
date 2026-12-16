# Vorlage fuer deine Zugangsdaten.
# 1. Diese Datei als "secrets.py" speichern und unten ausfuellen.
# 2. Auf den Pico kopieren:  mpremote cp secrets.py :
# secrets.py steht in .gitignore - bitte NIE ins Repo hochladen.

WLAN_SSID = "MeinWLAN"
WLAN_PASSWORT = "geheim"

# Passwort fuer das eigene WLAN des Herzens, falls es sich nicht verbinden kann (mind. 8 Zeichen)
AP_PASSWORT = "weihnachten"

# Nur fuer mqtt_homeassistant.py
MQTT_BROKER = "192.168.1.10"     # IP deines Home Assistant / Mosquitto
MQTT_PORT = 1883
MQTT_USER = ""
MQTT_PASSWORT = ""
