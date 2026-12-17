# MoneyPrinterTurbo als Home-Assistant-App

Verpackt das offizielle Image von [MoneyPrinterTurbo](https://github.com/harry0703/MoneyPrinterTurbo) (MIT-Lizenz). Eigene Schriften, Musik und Schluessel sind nicht enthalten.

## Einrichten

1. Repository im App-Store hinzufuegen (siehe README) und die App installieren.
2. Optional: unter Einstellungen -> System -> Speicher einen Netzwerkspeicher (Verwendung "Share", Name `moneyprinter`) anlegen. Er erscheint unter `/share/moneyprinter`.
3. App starten und "Oberflaeche oeffnen". Dort Sprachmodell, Videoquelle usw. eintragen.

## Ablage und Sicherung

- Videos und Zwischendateien: `storage_path` (Vorgabe `/share/moneyprinter`).
- Einstellungen: `config.toml` im App-Konfigurationsordner, Teil der Home-Assistant-Sicherung.
- Zusaetzlich liegt eine Kopie als `config-backup.toml` in der Ablage (beim Start, beim Beenden und stuendlich). Bei einer Neuinstallation wird sie automatisch uebernommen. Sie enthaelt Schluessel.
- Eine vorhandene `config.toml` kann vor dem ersten Start als `config-import.toml` in die Ablage gelegt werden.
- Eigene Schriften: Unterordner `extra-fonts` in der Ablage.

## Zugriff

- Die Oberflaeche ist nur ueber Home Assistant erreichbar.
- Die API (Port 8080) ist abgeschaltet, bis unter "Netzwerk" ein Port eingetragen wird. Sie verlangt den Kopf `x-api-key`; fehlt ein Schluessel, wird beim Start einer erzeugt.
