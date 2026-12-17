FROM ghcr.io/harry0703/moneyprinterturbo:1.3.13
# MoneyPrinter ersetzt config.toml beim Speichern. Mit realpath trifft das die
# dauerhafte Datei hinter der Verknuepfung. Aendert sich die Zeile, bricht der Bau ab.
# Die temporaere Datei muss im selben Ordner liegen, sonst scheitert das Ersetzen.
RUN f=app/config/config.py \
 && grep -qx 'config_file = f"{root_dir}/config.toml"' $f \
 && sed -i 's|^config_file = f"{root_dir}/config.toml"$|config_file = os.path.realpath(f"{root_dir}/config.toml")|' $f \
 && [ "$(grep -c '^ *dir=root_dir,$' $f)" = 1 ] \
 && sed -i 's|^\( *\)dir=root_dir,$|\1dir=os.path.dirname(config_file),|' $f
COPY start.py /ha/start.py
CMD ["python3", "-u", "/ha/start.py"]
