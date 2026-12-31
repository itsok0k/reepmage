# reepmage

`reepmage` is a Python script that downloads Bing's daily image and applies it as your desktop wallpaper.

## Features

- Downloads the Bing image of the day in UHD resolution.
- Supports a custom image directory as an alternative to Bing.
- Can cycle through custom images in order or select one randomly.
- Checks for updates at a configurable interval.
- Keeps only a configurable number of recently downloaded Bing images.
- Reads configuration changes while running.
- Retries failed wallpaper updates and logs errors.
- Creates an autostart entry on supported systems.
- Supports Linux, macOS, and Windows.

## Supported operating systems and desktops

The current versions supports:
- **Linux**
  - **Distros**: Any Linux distribution
  - **Desktop environments**:
    - GNOME, Ubuntu, Unity, and Budgie
    - KDE Plasma
    - XFCE
    - Cinnamon
    - MATE
    - Other Wayland desktops using `swww` or `swaybg`
    - Other X11 desktops using `feh` or `nitrogen`

- **macOS**
- **Windows**

## Requirements

- Python 3.11 or later (for the standard-library `tomllib` module)
- [requirements.txt](requirements.txt)

## Download and setup

1. Clone the repository and enter its folder:

   ```bash
   git clone https://github.com/itsok0k/reepmage.git
   cd reepmage
   ```

2. Install the Python dependency:

   ```bash
   python3 -m pip install -r requirements.txt
   ```

3. Run the script in the foreground:

   ```bash
   python3 main.py
   ```

   To run it in the background:

   - **Linux/macOS:**

     ```bash
     nohup python3 main.py &
     ```

   - **Windows Command Prompt:**

     ```cmd
     start /B python main.py
     ```

The first run creates `reepmage.toml` in the repository folder.

## Configuration

Edit `reepmage.toml` to customize reepmage:

```toml
mode = "bing_daily_image" # "bing_daily_image" or "custom_directory"
check_interval_minutes = 10
enable_autostart = true

# Bing settings
download_directory = "Bing_images"
market = "en-US"
max_saved_images = 5

# Custom directory settings
custom_path = ""
shuffle = false
```

- `mode` chooses daily Bing wallpapers or images from `custom_path`.
- `check_interval_minutes` controls how often reepmage checks or changes the wallpaper.
- `download_directory` is the folder used for downloaded Bing images.
- `market` selects the Bing market, such as `en-US`, `en-GB`, or `de-DE`.
- `max_saved_images` limits the downloaded Bing image history. Set it to `0` to keep every image.
- `custom_path` is the absolute or relative path to a folder of JPEG, PNG, BMP, or WebP images.
- `shuffle` randomizes custom-directory images. Set it to `false` to cycle through them in filename order.
- `enable_autostart` controls whether reepmage is launched automatically when you log in. Restart reepmage after changing this setting.

Configuration is reloaded each time the update interval runs.

### Does it start automatically at startup?

**Yes, on supported Linux desktop sessions.** Running `main.py` creates the autostart entry if it does not already exist. At the next login, reepmage starts automatically and remains active so it can check for a new Bing wallpaper every 10 minutes.


## Bugs and suggestions & contribuiting
If you experience a **bug**, check the `reepmage.log` file. Copy its contents and email them to me with the steps that caused the issue.
For new **features** , you can also email me with them.
If you want to **contribute** to this repository , you can send a pull request with new features. Contact me for more details or suggestions.
