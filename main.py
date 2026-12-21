import os
import plistlib
import shutil
import subprocess
import sys
import requests
from pathlib import Path
import logging
import time
import ctypes

    # Updates and _toDo:
# review the delete photos function
# GUI
# check in 10 seconds if wallpaper changed
# detect system once, not all ifs every time


def get_autostart_path(app_name):
    if sys.platform.startswith("linux"):
        config_home = os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")
        return Path(config_home) / "autostart" / f"{app_name}.desktop"

    elif os.name == "nt":
        appdata = os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming")
        return Path(appdata) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup" / f"{app_name}.bat"

    elif sys.platform == "darwin":
        return Path.home() / "Library" / "LaunchAgents" / f"com.{app_name.lower()}.plist"

    else:
        raise NotImplementedError(f"Autostart not supported on platform: {sys.platform}")


def set_autostart(enable, app_name):
    autostart_path = get_autostart_path(app_name)

    if enable:
        autostart_path.parent.mkdir(parents=True, exist_ok=True)
        python_exec = Path(sys.executable)
        script_path = Path(__file__).resolve()

        if sys.platform.startswith("linux"):
            desktop_content = f"""[Desktop Entry]
Type=Application
Name={app_name}
Exec="{python_exec}" "{script_path}"
Terminal=false
X-GNOME-Autostart-enabled=true
"""
            autostart_path.write_text(desktop_content, encoding="utf-8")

        elif os.name == "nt":
            # Use pythonw.exe so no console window stays open in the background
            pythonw = python_exec.with_name("pythonw.exe")
            runner = pythonw if pythonw.exists() else python_exec
            bat_content = f'@echo off\ncd /d "{script_path.parent}"\nstart "" "{runner}" "{script_path}"\n'
            autostart_path.write_text(bat_content, encoding="utf-8")

        elif sys.platform == "darwin":
            plist_data = {
                "Label": f"com.{app_name.lower()}",
                "ProgramArguments": [str(python_exec), str(script_path)],
                "RunAtLoad": True,
                "WorkingDirectory": str(script_path.parent),
            }
            with open(autostart_path, "wb") as f:
                plistlib.dump(plist_data, f)
            subprocess.run(["launchctl", "load", str(autostart_path)], check=False)

        logging.info(f"Autostart enabled: {autostart_path}")
    else:
        if autostart_path.exists():
            if sys.platform == "darwin":
                subprocess.run(["launchctl", "unload", str(autostart_path)], check=False)
            autostart_path.unlink()
            logging.info("Autostart disabled.")


def is_autostart_enabled(app_name: str) -> bool:
    try:
        return get_autostart_path(app_name).exists()
    except NotImplementedError:
        return False


def most_recent_file(download_path):
    most_recent = None
    most_recent_time = 0

    for entry in os.scandir(download_path):
        if entry.is_file():
            mod_time = entry.stat().st_mtime_ns
            if mod_time > most_recent_time:
                most_recent = entry.name
                most_recent_time = mod_time
    return most_recent


def download_image(download_path, always_download_file):
    os.makedirs(download_path, exist_ok=True)

    headers = {
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    }

    api_url = "https://bing.com" + "/HPImageArchive.aspx"
    params = {
        "format": "js",
        "idx": 0,
        "n": 1,
        "mkt": "en-US"
    }
    response = requests.get(api_url, params=params, headers=headers, timeout=10)

    response.raise_for_status()

    if not response.text.strip():
        logging.info(f"Bing API returned an empty response (status {response.status_code})")
        raise RuntimeError(f"Bing API returned an empty response (status {response.status_code})")

    data = response.json()
    image_info = data["images"][0]
    url_base = image_info["urlbase"]

    for resolution in ("_UHD.jpg", "_1920x1080.jpg"):
        filename = f"{url_base.split('id=')[1]}{resolution}"
        file_path = os.path.join(download_path, filename)

        newest_file = most_recent_file(download_path)  # checks if the file was already downloaded

        if always_download_file == 0:
            if newest_file == filename and os.path.isfile(file_path):  # button for more security-always download new file
                return None

        image_url = f"https://bing.com{url_base}{resolution}"
        img_response = requests.get(image_url, headers=headers, timeout=15)

        if img_response.status_code == 200:
            with open(file_path, "wb") as f:
                f.write(img_response.content)
            return file_path


def set_wallpaper(image_path):
    path = Path(image_path).resolve()
    if not path.is_file():
        logging.error(f"Wallpaper not found:{path}")
        raise FileNotFoundError(f"Wallpaper not found: {path}")

    abs_path = str(path)
    uri = path.as_uri()
    desktop = os.environ.get("XDG_CURRENT_DESKTOP", "").lower()


    if sys.platform == "darwin" or sys.platform == "Darwin":
        mac_path = os.path.abspath(image_path)
        script = f'tell application "Finder" to set desktop picture to POSIX file "{mac_path}"'
        try:
            subprocess.run(["osascript", "-e", script], check=True)
            logging.info(f"Successfully set wallpaper on macOS to: {mac_path}")
        except subprocess.CalledProcessError as e:
            logging.error(f"Error when trying to change wallpaper on macOS: {e}")
            raise RuntimeError("Error when trying to change wallpaper on macOS.") from e



    elif os.name == "nt":
        win_path = os.path.abspath(image_path)
        SPI_SETDESKWALLPAPER = 20
        SPIF_UPDATEINIFILE = 0x01
        SPIF_SENDWININICHANGE = 0x02

        result = ctypes.windll.user32.SystemParametersInfoW(
            SPI_SETDESKWALLPAPER, 0, win_path, SPIF_UPDATEINIFILE | SPIF_SENDWININICHANGE
        )

        if not result:
            err = ctypes.WinError()
            logging.error(f"Error when trying to change wallpaper on Windows: {err}")
            raise RuntimeError("Error when trying to change wallpaper on Windows.") from err

        logging.info(f"Successfully set wallpaper on Windows to: {win_path}")



    elif any(de in desktop for de in ("gnome", "ubuntu", "unity", "budgie")):
        subprocess.run(["gsettings", "set", "org.gnome.desktop.background", "picture-uri", uri], check=True)
        subprocess.run(["gsettings", "set", "org.gnome.desktop.background", "picture-uri-dark", uri], check=True)
        logging.info(f"Successfully set wallpaper on GNOME to: {uri}")


    elif "kde" in desktop or "plasma" in desktop:
        if shutil.which("plasma-apply-wallpaperimage"):
            result = subprocess.run(
                ["plasma-apply-wallpaperimage", abs_path],
                capture_output=True,
                text=True,
                check=True
            )
            logging.info(f"plasma-apply-wallpaperimage output: {result.stdout.strip()} {result.stderr.strip()}")

            if shutil.which("systemctl"):
                res = subprocess.run(["systemctl", "--user", "restart", "plasma-plasmashell.service"], check=False)
                if res.returncode != 0 and shutil.which("plasmashell"):
                    subprocess.run(["pkill", "-x", "plasmashell"], check=False)
                    subprocess.Popen(["plasmashell"], start_new_session=True)
            logging.info("Reloaded plasmashell to apply wallpaper.")


    elif "xfce" in desktop:
        props = subprocess.check_output(["xfconf-query", "-c", "xfce4-desktop", "-l"], text=True).splitlines()
        for prop in props:
            if prop.endswith("/last-image"):
                subprocess.run(["xfconf-query", "-c", "xfce4-desktop", "-p", prop, "-s", abs_path], check=True)
                logging.info(f"Successfully set wallpaper on xfce to: {abs_path}")


    elif "cinnamon" in desktop:
        subprocess.run(["gsettings", "set", "org.cinnamon.desktop.background", "picture-uri", uri], check=True)
        logging.info(f"Successfully set wallpaper on cinnamon to: {uri}")


    elif "mate" in desktop:
        subprocess.run(["gsettings", "set", "org.mate.background", "picture-filename", abs_path], check=True)
        logging.info(f"Successfully set wallpaper on mate to: {abs_path}")


    elif os.environ.get("WAYLAND_DISPLAY"):
        if shutil.which("swww"):
            subprocess.run(["swww", "img", abs_path], check=True)
            logging.info(f"Successfully set wallpaper on swww to: {abs_path}")

        elif shutil.which("swaybg"):
            subprocess.Popen(["swaybg", "-i", abs_path, "-m", "fill"])
            logging.info(f"Successfully set wallpaper on swaybg to: {abs_path}")

        else:
            logging.error("No supported Wayland wallpaper utility found (install swww or swaybg).")
            raise RuntimeError("No supported Wayland wallpaper utility found (install swww or swaybg).")


    else:
        if shutil.which("feh"):
            subprocess.run(["feh", "--bg-fill", abs_path], check=True)
            logging.info(f"Successfully set wallpaper on feh to: {abs_path}")

        elif shutil.which("nitrogen"):
            subprocess.run(["nitrogen", "--set-zoom-fill", abs_path, "--save"], check=True)
            logging.info(f"Successfully set wallpaper on nitrogen to: {abs_path}")

        else:
            logging.info("OS or desktop environment not supported.")
            raise RuntimeError("OS or desktop environment not supported.")



def main():
    log_path = Path.home() / "PycharmProjects" / "reepmage" / "reepmage_log.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        filename=log_path,
        level=logging.INFO,
        filemode="a",
        format="%(asctime)s | %(levelname)s | %(message)s"
    )
    always_download_file=1 # download image and set even if it is already set
                           # at startup always set file, after that no

    app_name = "reepmage"

    # download_path = Path.home() / "reepmage" / "Bing_images" #custom download path for general users
    download_path = Path.home() / "PycharmProjects" / "reepmage" / "Bing_images"  # my custom download path

    if not is_autostart_enabled(app_name):  # here automatically makes it start at startup (only when the computer starts)
        try:
            set_autostart(True, app_name)  # works on Linux, Windows, and macOS
        except Exception as e:
            logging.warning(f"Could not configure autostart: {e}")

    while True:
        try:
            time.sleep(5)
            saved_file = download_image(download_path,always_download_file)

            if saved_file is None:
                pass
            else:
                set_wallpaper(saved_file)

            always_download_file=0 #####
        except Exception as e:
            logging.exception(f"Failed to update wallpaper on startup: {e}")

        time.sleep(10 * 60)  # sleeps 10 minutes before checking for a new wallpaper


if __name__ == "__main__":
    main()
