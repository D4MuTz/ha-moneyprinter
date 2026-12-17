"""Startet MoneyPrinterTurbo (API und Oberflaeche) als Home-Assistant-App."""
import asyncio
import filecmp
import json
import os
import re
import secrets
import shutil
import signal
import tomllib

APP = "/MoneyPrinterTurbo"
CONFIG = "/config/config.toml"          # liegt in der Home-Assistant-Sicherung
INGRESS_PEERS = {"172.30.32.2", "127.0.0.1"}
UI = ("127.0.0.1", 8501)


def log(text):
    print(f"[ha] {text}", flush=True)


def storage_path():
    try:
        with open("/data/options.json", encoding="utf-8") as f:
            return json.load(f).get("storage_path") or "/share/moneyprinter"
    except FileNotFoundError:
        return "/share/moneyprinter"


def prepare_storage(path):
    os.makedirs(path, exist_ok=True)
    link = f"{APP}/storage"
    if os.path.islink(link):
        os.unlink(link)
    elif os.path.isdir(link):
        shutil.rmtree(link)             # nur der leere Ordner aus dem Image
    os.symlink(path, link)
    log(f"Ablage: {path}")

    fonts = f"{path}/extra-fonts"       # eigene Schriften des Nutzers
    if os.path.isdir(fonts):
        for name in os.listdir(fonts):
            shutil.copy(f"{fonts}/{name}", f"{APP}/resource/fonts/{name}")


def prepare_config(path):
    os.makedirs("/config", exist_ok=True)
    if not os.path.exists(CONFIG):
        for source in (f"{path}/config-backup.toml", f"{path}/config-import.toml",
                       f"{APP}/config.example.toml"):
            if os.path.exists(source):
                shutil.copyfile(source, CONFIG)
                log(f"Einstellungen neu angelegt aus {source}")
                break

    with open(CONFIG, encoding="utf-8-sig") as f:
        text = f.read()
    if not tomllib.loads(text).get("app", {}).get("api_key"):
        line = f'api_key = "{secrets.token_urlsafe(32)}"'
        section = re.search(r"(?ms)^\[app\][ \t]*$.*?(?=^\[|\Z)", text)
        if not section:
            raise SystemExit("[ha] Abschnitt [app] fehlt in config.toml")
        block, found = re.subn(r'(?m)^api_key[ \t]*=.*$', line, section.group(0), count=1)
        if not found:
            block = block.replace("[app]", "[app]\n" + line, 1)
        text = text[:section.start()] + block + text[section.end():]
        with open(CONFIG, "w", encoding="utf-8") as f:
            f.write(text)
        log("Kein API-Schluessel vorhanden, neuen erzeugt (steht in config.toml).")

    target = f"{APP}/config.toml"
    if os.path.lexists(target):
        os.unlink(target)
    os.symlink(CONFIG, target)


def backup_config(path):
    """Kopie der Einstellungen in die Ablage, z. B. auf das NAS."""
    copy = f"{path}/config-backup.toml"
    try:
        if not os.path.exists(copy) or not filecmp.cmp(CONFIG, copy, shallow=False):
            shutil.copyfile(CONFIG, copy)
            log("Einstellungen in die Ablage gesichert.")
    except OSError as error:
        log(f"Sicherung nicht moeglich: {error}")


async def pipe(reader, writer):
    try:
        while data := await reader.read(65536):
            writer.write(data)
            await writer.drain()
    except OSError:
        pass
    finally:
        writer.close()


async def proxy(reader, writer):
    """Nur Home Assistant darf an die Oberflaeche (sie hat keine eigene Anmeldung)."""
    if writer.get_extra_info("peername")[0] not in INGRESS_PEERS:
        writer.close()
        return
    try:
        head = await reader.readuntil(b"\r\n\r\n")
        upstream_reader, upstream_writer = await asyncio.open_connection(*UI)
    except (asyncio.IncompleteReadError, asyncio.LimitOverrunError, OSError):
        writer.close()
        return
    local = f"{UI[0]}:{UI[1]}".encode()
    head = re.sub(rb"(?im)^Host:[^\r\n]*", b"Host: " + local, head)
    head = re.sub(rb"(?im)^Origin:[^\r\n]*", b"Origin: http://" + local, head)
    upstream_writer.write(head)
    await asyncio.gather(pipe(reader, upstream_writer), pipe(upstream_reader, writer))


async def main():
    path = storage_path()
    prepare_storage(path)
    prepare_config(path)
    backup_config(path)
    os.chdir(APP)

    api = await asyncio.create_subprocess_exec("python3", "main.py")
    ui = await asyncio.create_subprocess_exec(
        "streamlit", "run", "./webui/Main.py",
        f"--server.address={UI[0]}", f"--server.port={UI[1]}",
        "--server.headless=true", "--browser.gatherUsageStats=False")
    server = await asyncio.start_server(proxy, "0.0.0.0", 8099)

    stop = asyncio.Event()
    for sig in (signal.SIGTERM, signal.SIGINT):
        asyncio.get_running_loop().add_signal_handler(sig, stop.set)

    async def hourly():
        while True:
            await asyncio.sleep(3600)
            backup_config(path)

    waiting = [asyncio.create_task(x) for x in (api.wait(), ui.wait(), stop.wait())]
    timer = asyncio.create_task(hourly())
    await asyncio.wait(waiting, return_when=asyncio.FIRST_COMPLETED)
    crashed = not stop.is_set()

    timer.cancel()
    server.close()
    backup_config(path)
    for process in (api, ui):
        if process.returncode is None:
            process.terminate()
            await process.wait()
    if crashed:
        raise SystemExit("[ha] Ein Teilprogramm hat sich beendet.")


if __name__ == "__main__":
    asyncio.run(main())
