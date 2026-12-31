import ctypes
import json
import logging
import os
import plistlib
import random
import shutil
import subprocess
import sys
import tempfile
import time
import tomllib
import urllib.parse
import urllib.request
from pathlib import Path

APP_NAME = "reepmage"
BASE_DIR = Path(__file__).resolve().parent
SUPPORTED_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
HEADERS = {"User-Agent": "Mozilla/5.0"}

DEFAULT_TOML = """mode = "bing_daily_image" # "bing_daily_image" or "custom_directory"
check_interval_minutes = 10
enable_autostart = true

# Bing settings
download_directory = "Bing_images"
market = "en-US"
max_saved_images = 5

# Custom directory settings
custom_path = ""
shuffle = false
"""


def get_autostart_path():
    if sys.platform.startswith("linux"):
        return Path.home() / f".config/autostart/{APP_NAME}.desktop"
    if os.name == "nt":
        return Path(
            os.environ["APPDATA"]
        ) / f"Microsoft/Windows/Start Menu/Programs/Startup/{APP_NAME}.bat"
    if sys.platform == "darwin":
        return Path.home() / f"Library/LaunchAgents/com.{APP_NAME}.plist"


def sync_autostart(enable):
    path = get_autostart_path()
    if not path:
        return

    if enable and not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        py, script = Path(sys.executable), Path(__file__).resolve()

        if sys.platform.startswith("linux"):
            desktop_py = str(py).replace("\\", "\\\\").replace('"', '\\"')
            desktop_script = str(script).replace("\\", "\\\\").replace('"', '\\"')
            path.write_text(
                f"[Desktop Entry]\nType=Application\nName={APP_NAME}\n"
                f"Exec=\"{desktop_py}\" \"{desktop_script}\"\n"
            )
        elif os.name == "nt":
            runner = (
                py.with_name("pythonw.exe") if py.with_name(
                    "pythonw.exe"
                ).exists() else py
            )
            runner = str(runner).replace('"', '""')
            script = str(script).replace('"', '""')
            path.write_text(f'@echo off\nstart "" "{runner}" "{script}"\n')
        elif sys.platform == "darwin":
            with open(path, "wb") as f:
                plistlib.dump(
                    {
                        "Label": f"com.{APP_NAME}",
                        "ProgramArguments": [str(py), str(script)],
                        "RunAtLoad": True
                    },
                    f
                )

    elif not enable and path.exists():
        path.unlink()


def get_sorted_files(folder, exts=None):
    if not folder.is_dir():
        return []
    files = [f for f in folder.iterdir() if
        f.is_file() and (not exts or f.suffix.lower() in exts)]
    return sorted(files, key=lambda f: f.stat().st_mtime_ns, reverse=True)


def download_bing_image(download_path, force, market):
    download_path.mkdir(parents=True, exist_ok=True)
    api_url =f"https://bing.com/HPImageArchive.aspx?format=js&idx=0&n=1&mkt={urllib.parse.quote(market)}"

    req = urllib.request.Request(api_url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=10) as resp:
        url_base = json.loads(resp.read())["images"][0]["urlbase"]

    parsed_url = urllib.parse.urlparse(url_base)
    query = urllib.parse.parse_qs(parsed_url.query)
    base_id = query.get("id", [None])[0]
    if not base_id:
        base_id = url_base.rstrip("/").rsplit("/", 1)[-1]
    file_path = download_path / f"{base_id}_UHD.jpg"
    existing = get_sorted_files(download_path)

    is_complete_image = False
    if file_path.is_file() and file_path.stat().st_size > 2:
        with file_path.open("rb") as image_file:
            is_complete_image = image_file.read(2) == b"\xff\xd8"
    if not force and existing and existing[0].name == file_path.name and is_complete_image:
        return existing[0]

    img_req = urllib.request.Request(
        f"https://bing.com{url_base}_UHD.jpg",
        headers=HEADERS
    )
    with urllib.request.urlopen(img_req, timeout=15) as resp:
        data = resp.read()

    fd, temp_name = tempfile.mkstemp(prefix=f".{file_path.name}.", dir=download_path)
    try:
        with os.fdopen(fd, "wb") as temp_file:
            temp_file.write(data)
            temp_file.flush()
            os.fsync(temp_file.fileno())
        os.replace(temp_name, file_path)
    except Exception:
        Path(temp_name).unlink(missing_ok=True)
        raise

    return file_path


def set_wallpaper(image_path):
    path = Path(image_path).resolve()
    abs_path, uri = str(path), path.as_uri()
    desktop = os.environ.get("XDG_CURRENT_DESKTOP", "").lower()

    if sys.platform == "darwin":
        applescript_path = abs_path.replace("\\", "\\\\").replace('"', '\\"')
        subprocess.run(
            [
                "osascript",
                "-e",
                f'tell application "Finder" to set desktop picture to POSIX file "{applescript_path}"'
            ],
            check=True
        )
    elif os.name == "nt":
        ctypes.windll.user32.SystemParametersInfoW.argtypes = (
            ctypes.c_uint,
            ctypes.c_uint,
            ctypes.c_wchar_p,
            ctypes.c_uint,
        )
        ctypes.windll.user32.SystemParametersInfoW.restype = ctypes.c_int
        if not ctypes.windll.user32.SystemParametersInfoW(20, 0, abs_path, 3):
            raise RuntimeError("Windows rejected the wallpaper change.")
    elif any(de in desktop for de in ("gnome", "ubuntu", "unity", "budgie")):
        for key in ("picture-uri", "picture-uri-dark"):
            subprocess.run(
                ["gsettings", "set", "org.gnome.desktop.background", key, uri],
                check=True
            )
    elif "kde" in desktop or "plasma" in desktop:
        subprocess.run(["plasma-apply-wallpaperimage", abs_path], check=True)
    elif "xfce" in desktop:
        props = subprocess.check_output(
            ["xfconf-query", "-c", "xfce4-desktop", "-l"],
            text=True
        ).splitlines()
        for prop in props:
            if prop.endswith("/last-image"):
                subprocess.run(
                    ["xfconf-query", "-c", "xfce4-desktop", "-p", prop, "-s", abs_path],
                    check=True
                )
    elif "cinnamon" in desktop:
        subprocess.run(
            ["gsettings", "set", "org.cinnamon.desktop.background", "picture-uri", uri],
            check=True
        )
    elif "mate" in desktop:
        subprocess.run(
            ["gsettings", "set", "org.mate.background", "picture-filename", abs_path],
            check=True
        )
    elif os.environ.get("WAYLAND_DISPLAY"):
        if shutil.which("swww"):
            subprocess.run(["swww", "img", abs_path], check=True)
        else:
            subprocess.run(["pkill", "-x", "swaybg"], check=False)
            subprocess.Popen(["swaybg", "-i", abs_path, "-m", "fill"])
    elif shutil.which("feh"):
        subprocess.run(["feh", "--bg-fill", abs_path], check=True)
    elif shutil.which("nitrogen"):
        subprocess.run(["nitrogen", "--set-zoom-fill", abs_path, "--save"], check=True)
    else:
        raise RuntimeError("Unsupported OS or desktop environment.")

    logging.info(f"Wallpaper set: {abs_path}")


def main():
    logging.basicConfig(
        filename=BASE_DIR / "reepmage.log",
        level=logging.INFO,
        format="%(asctime)s | %(message)s"
    )
    conf_path = BASE_DIR / "reepmage.toml"

    if not conf_path.exists():
        conf_path.write_text(DEFAULT_TOML, encoding="utf-8")

    defaults = tomllib.loads(DEFAULT_TOML)

    def load_config():
        cfg = defaults.copy()
        try:
            cfg.update(tomllib.loads(conf_path.read_text(encoding="utf-8")))
            if cfg["mode"] not in ("bing_daily_image", "custom_directory"):
                raise ValueError("Unsupported mode")
            if not isinstance(cfg["check_interval_minutes"], (int, float)):
                raise ValueError("check_interval_minutes must be a number")
            if cfg["check_interval_minutes"] < 1:
                raise ValueError("check_interval_minutes must be at least 1")
            if not isinstance(cfg["enable_autostart"], bool):
                raise ValueError("enable_autostart must be true or false")
            if not isinstance(cfg["shuffle"], bool):
                raise ValueError("shuffle must be true or false")
            if not isinstance(cfg["max_saved_images"], int):
                raise ValueError("max_saved_images must be an integer")
            if cfg["max_saved_images"] < 0:
                raise ValueError("max_saved_images cannot be negative")
            return cfg
        except Exception as e:
            logging.error(f"Configuration update failed; using defaults: {e}")
            return defaults

    cfg = load_config()
    sync_autostart(cfg["enable_autostart"])

    index, last_custom, first_run = 0, None, True

    while True:
        try:
            cfg = load_config()

            if cfg["mode"] == "bing_daily_image":
                dl_path = BASE_DIR / cfg["download_directory"]
                saved = download_bing_image(dl_path, first_run, cfg["market"])

                if saved:
                    set_wallpaper(saved)
                    if cfg["max_saved_images"] > 0:
                        for old in get_sorted_files(dl_path)[cfg["max_saved_images"]:]:
                            old.unlink()

            elif cfg["mode"] == "custom_directory":
                custom_path = Path(cfg["custom_path"]).expanduser()
                if not custom_path.is_absolute():
                    custom_path = BASE_DIR / custom_path
                files = sorted(
                    get_sorted_files(custom_path, SUPPORTED_EXTS)
                )
                if files:
                    if cfg["shuffle"]:
                        chosen = random.choice(
                            [f for f in files if f != last_custom] or files
                        )
                    else:
                        chosen = files[index % len(files)]
                        index += 1

                    set_wallpaper(chosen)
                    last_custom = chosen

            first_run = False
        except Exception as e:
            logging.error(f"Update failed: {e}")

        time.sleep(max(1, cfg["check_interval_minutes"]) * 60)


if __name__ == "__main__":
    main()
