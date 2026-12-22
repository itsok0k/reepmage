# reepmage

`reepmage` is a Python script that downloads Bing's daily image and applies it as your desktop wallpaper.

## Features

- Downloads Bing's current image, preferring UHD and falling back to 1920×1080.
- Checks for a new wallpaper every 10 minutes while the script is running.
- Avoids repeatedly downloading or changing the wallpaper when it is already the latest image.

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

- Python 3
- requirements.txt

## Download and setup

1. Clone the repository and enter its folder:

   ```bash
   git clone https://github.com/ReloadedUser/reepmage.git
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


### Does it start automatically at startup?

**Yes, on supported Linux desktop sessions.** Running `main.py` creates the autostart entry if it does not already exist. At the next login, reepmage starts automatically and remains active so it can check for a new Bing wallpaper every 10 minutes.


## Bugs and suggestions & contribuiting
If you experience a **bug** , please check the `reepmage_log.log` file. Copy its content and send me a email with it and how the bug happened.
For new **features** , you can also email me with them.
If you want to **contribute** to this repository , you can send a pull request with new features. Contact me for more details or suggestions.
